using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
[HarmonyPatch(typeof(Ship),"OnStartClient")]
internal static class AtlantSpawn {
    private static void Postfix(Ship __instance){
        var ship=__instance;
        if(!LiveLoadout.IsPackShip(ship))return;
        LiveLoadout.Ensure(ship,true);
        if(LiveLoadout.UsesTicoController(ship) || LiveLoadout.IsSarych(ship))return;
        var controller=ship.GetComponent<Cruiser>();
        if(!controller || !controller.bow || !controller.stern)return;
        var body=ship.rb;
        var ai=ship.GetComponentInChildren<ShipAI>(true);
        var drive=ship.GetComponentsInChildren<ShipPropulsion>(true);
        Plugin.Log.LogInfo(controller.Title+" spawned | stations="+ship.weaponStations.Count+
            " | "+controller.bow.launcher.info.shortName+"="+controller.bow.launcher.ammo+" | Fort="+controller.stern.launcher.ammo+
            " | localSim="+ship.LocalSim+" | kinematic="+(body && body.isKinematic)+
            " | AI="+(ai && ai.isActiveAndEnabled)+" | holdPosition="+Fields.Get<bool>(ship,"holdPosition")+
            " | propulsion="+drive.Length+" | compartments="+ship.GetComponentsInChildren<ShipPart>(true).Length+
            " | hull panels="+ship.GetComponentsInChildren<HullPlate>(true).Length+
            " | model waterline="+controller.modelWaterline.ToString("F2"));
    }
    internal static void EnsureHost(Cruiser controller){
        var ship=controller.ship;
        if(controller.hostSetup || !ship || !ship.IsServer || !ship.LocalSim || !ship.NetworkHQ ||
            !ship.persistentID.IsValid || !controller.ReadyForDisplay())return;
        if(!PrepareDrive(ship))return;
        AtlantTurretInitialization.Recover(controller.bow.director);
        AtlantTurretInitialization.Recover(controller.stern.director);
        foreach(var turret in controller.gunMounts)AtlantTurretInitialization.Recover(turret);
        foreach(var mount in controller.osaMounts)AtlantTurretInitialization.Recover(mount.director);
        controller.hostSetup=true;
    }
    internal static bool PrepareDrive(Ship ship){
        var body=ship.rb;
        if(body && body.isKinematic){body.isKinematic=false;body.WakeUp();}
        var ai=ship.GetComponentInChildren<ShipAI>(true);
        if(ai && ai.gameObject.activeInHierarchy && Fields.Get<object>(ai,"pathfinder")==null){
            ai.enabled=true;
            AccessTools.Method(typeof(ShipAI),"Awake").Invoke(ai,null);
            if(Fields.Get<object>(ai,"pathfinder")==null)return false;
            AccessTools.Method(typeof(ShipAI),"Initialize").Invoke(ai,null);
        }
        return true;
    }
}

[HarmonyPatch(typeof(UnitDebug),"UpdateWeaponDisplay")]
internal static class AtlantWeaponDisplay {
    private static void Prefix(Unit __0){
        if(!LiveLoadout.IsPackShip(__0))return;
        var ship=__0 as Ship;
        if(ship)LiveLoadout.Ensure(ship,false);
    }
}
}
