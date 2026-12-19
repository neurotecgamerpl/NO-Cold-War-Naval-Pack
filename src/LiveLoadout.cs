using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
// Preview, mission host and remote replicas reach the native callbacks in different orders.
internal static class LiveLoadout {
    internal static bool IsAtlant(Unit unit){return unit && unit.definition && unit.definition.jsonKey==Catalog.Atlant;}
    internal static bool IsOrlan(Unit unit){return unit && unit.definition && unit.definition.jsonKey==Catalog.Orlan;}
    internal static bool IsCruiser(Unit unit){return IsAtlant(unit) || IsOrlan(unit);}
    internal static bool IsTico(Unit unit){return unit && unit.definition && unit.definition.jsonKey==Catalog.Tico;}
    internal static bool IsBunker(Unit unit){return unit && unit.definition && unit.definition.jsonKey==Catalog.Bunker;}
    internal static bool IsTicoClass(Unit unit){return IsTico(unit) || IsBunker(unit);}
    internal static bool IsSarych(Unit unit){return unit && unit.definition && unit.definition.jsonKey==Catalog.Sarych;}
    internal static bool IsKidd(Unit unit){return unit && unit.definition && unit.definition.jsonKey==Catalog.Kidd;}
    internal static bool UsesTicoController(Unit unit){return IsTicoClass(unit) || IsKidd(unit);}
    internal static bool IsPackShip(Unit unit){return IsCruiser(unit) || UsesTicoController(unit) || IsSarych(unit);}
    internal static void Ensure(Ship ship,bool force){
        if(IsSarych(ship)){
            var destroyer=ship.GetComponent<SarychController>();
            if(destroyer)destroyer.Ensure(force);
            return;
        }
        if(UsesTicoController(ship)){
            var tico=ship.GetComponent<Ticonderoga>();
            if(tico)tico.Ensure(force);
            return;
        }
        if(!IsCruiser(ship))return;
        var controller=ship.GetComponent<Cruiser>();
        if(!controller)controller=ship.gameObject.AddComponent<Cruiser>();
        if(!force && controller.ReadyForDisplay())return;
        // Old donor or replica entries may still refer to components removed from this hull.
        ship.weaponStations.RemoveAll(s=>s==null || s.Weapons==null || s.Weapons.Count==0 || s.Weapons.All(w=>!w));
        if(!controller.ship)controller.ship=ship;
        bool orlan=IsOrlan(ship);
        if(!controller.volna || !controller.dome || !controller.fore || !controller.aft ||
           (orlan && (!controller.dome2 || !controller.volna2))){
            var transforms=ship.GetComponentsInChildren<Transform>(true);
            controller.dome=transforms.FirstOrDefault(t=>t.name=="Top Dome");
            controller.fore=transforms.FirstOrDefault(t=>t.name==(orlan?"Fore aerial":"Fore scanner"));
            controller.aft=transforms.FirstOrDefault(t=>t.name==(orlan?"Aft aerial":"Aft scanner"));
            if(!controller.volna)controller.volna=(ship.radar as Radar) ?? ship.GetComponentInChildren<Radar>(true);
            if(orlan){
                controller.dome2=transforms.FirstOrDefault(t=>t.name=="Top Dome 2");
                var extra=transforms.FirstOrDefault(t=>t.name=="Orlan secondary");
                if(extra)controller.volna2=extra.GetComponent<Radar>();
            }
        }
        foreach(var turret in ship.GetComponentsInChildren<Turret>(true)){
            var mark=turret.GetComponent<NativeMount>();if(mark)mark.Repair(turret);
        }
        controller.Initialize();
        if(controller.bow && controller.stern){
            var mounts=controller.gunMounts;
            if(mounts==null || mounts.Length==0){
                mounts=ship.GetComponentsInChildren<Turret>(true).Where(t=>t.name.StartsWith("Gun mount ",StringComparison.Ordinal)).OrderBy(t=>t.name).ToArray();
                controller.gunMounts=mounts;
            }
            var ordered=new List<WeaponStation>(2+mounts.Length);
            if(controller.bow.station!=null)ordered.Add(controller.bow.station);
            if(controller.stern.station!=null)ordered.Add(controller.stern.station);
            foreach(var t in mounts){
                if(!t)continue;
                var slots=t.GetWeaponStations();
                if(slots==null || slots.Length==0 || slots[0]==null || slots[0].Weapons==null || slots[0].Weapons.Count==0)continue;
                var slot=slots[0];var gun=slot.Weapons[0];
                if(!gun)continue;
                NativeStation.Bind(ship,slot,gun,t);
                ordered.Add(slot);
            }
            if(controller.osaMounts!=null)foreach(var m in controller.osaMounts)if(m && m.station!=null)ordered.Add(m.station);
            Order(ship,ordered);
        }
    }
    internal static void Order(Ship ship,List<WeaponStation> ordered){
        // RPCs index this list. Keep the two banks and numbered guns at
        // identical indices on host and replica without touching third-party slots.
        for(int i=0;i<ordered.Count;i++){
            var slot=ordered[i];
            if(ship.weaponStations[i]==slot)continue;
            ship.weaponStations.Remove(slot);ship.weaponStations.Insert(i,slot);
        }
        for(int i=0;i<ship.weaponStations.Count;i++)ship.weaponStations[i].Number=(byte)i;
    }
}

[HarmonyPatch(typeof(Unit),"RegisterWeaponStation")]
internal static class UniqueAtlantStation {
    private static bool Prefix(Unit __instance,WeaponStation __0){
        if(!LiveLoadout.IsPackShip(__instance) || __0==null)return true;
        int index=__instance.weaponStations.IndexOf(__0);
        if(index<0)return true;
        // A duplicate registration still restores the nonserialized owner in Nuclear Option 0.35.
        __0.OwnerUnit=__instance;
        __0.Number=(byte)index;
        var turrets=__0.Turrets;
        if(turrets!=null)for(int i=turrets.Count-1;i>0;i--)
            if(turrets.IndexOf(turrets[i])<i)turrets.RemoveAt(i);
        return false;
    }
}

[HarmonyPatch(typeof(WeaponStation),"Fire",new[]{typeof(Unit),typeof(Unit)})]
internal static class NativeLaunchRequest {
    private static bool Prefix(WeaponStation __instance,Unit __0,Unit __1){
        if(LiveLoadout.IsSarych(__0) && __instance.Weapons.Count>0){
            var stationWeapon=__instance.Weapons[0] as MissileLauncher;
            if(stationWeapon)return SarychController.Intercept(__0,stationWeapon,__1);
        }
        if(LiveLoadout.UsesTicoController(__0) && __0.IsServer && __0.LocalSim && __instance.Weapons.Count>0){
            var station=__instance.Weapons[0] as MissileLauncher;
            if(station && station.missile && BunkerRules.Restricted(station.missile.jsonKey))
                return BunkerRules.Eligible(station.missile.jsonKey,__0,__1);
        }
        if(!LiveLoadout.IsCruiser(__0) || __instance.Weapons.Count==0)return true;
        var launcher=__instance.Weapons[0] as MissileLauncher;
        if(!launcher)return true;
        var bank=launcher.GetComponent<LaunchBank>();
        if(!bank){
            var mount=launcher.GetComponent<OsaMount>();
            if(!mount)return true;
            var cruiser=__0.GetComponent<Cruiser>();if(cruiser)cruiser.RequestOsa(mount,__1);
            return false;
        }
        var controller=__0.GetComponent<Cruiser>();
        if(controller)controller.NativeRequest(bank,__1);
        // Only these two game stations wait for animated lids. Finish() commits
        // via MissileLauncher.Fire exactly once without entering this hook again.
        return false;
    }
}

[HarmonyPatch(typeof(MissileLauncher),"Fire")]
internal static class DirectOsaLaunch {
    static bool Prefix(MissileLauncher __instance,Unit __0,Unit __1){
        if((LiveLoadout.IsCruiser(__0) || LiveLoadout.IsSarych(__0)) && __0.IsServer && __0.LocalSim && __instance.missile){
            string key=__instance.missile.jsonKey;
            if((key==Catalog.Granit || key==Catalog.Bazalt || key==Catalog.Moskit) &&
               (!(__1 is Ship) || __1.disabled || !NavalRanges.PastMinimum(key,(__1.transform.position-__0.transform.position).sqrMagnitude)))return false;
        }
        if(LiveLoadout.IsSarych(__0))return SarychController.Intercept(__0,__instance,__1);
        if(!LiveLoadout.IsCruiser(__0))return true;
        var mount=__instance.GetComponent<OsaMount>();
        if(!mount || mount.committing)return true;
        var controller=__0.GetComponent<Cruiser>();if(controller)controller.RequestOsa(mount,__1);
        return false;
    }
}

[HarmonyPatch(typeof(Spawner),"SpawnShip")]
internal static class AtlantMissionSpawn {
    private static void Postfix(Ship __result){
        if(LiveLoadout.IsPackShip(__result))LiveLoadout.Ensure(__result,true);
    }
}
}
