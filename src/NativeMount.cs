using System.Reflection;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
// An instantiated native Turret subscribes to Unit.onInitialize in Awake.
// A mission object activated after that notification still needs the native
// detector subscriptions, aim assessment and faction target search.
public sealed class NativeMount:MonoBehaviour {
    public Weapon weapon;
    public Ship owner;
    public int capacity;
    public int displayOrder=-1;
    internal bool initialized,hostInitialized;
    internal void Repair(Turret turret){
        if(!weapon || !owner)return;
        var slots=turret.GetWeaponStations();
        var slot=slots!=null && slots.Length==1?slots[0]:null;
        if(slot==null){
            slot=new WeaponStation(owner,false,false,false,false);
            Fields.Set(turret,"weaponStations",new[]{slot});
        }
        if(slot.Weapons==null)slot.Weapons=new System.Collections.Generic.List<Weapon>();
        bool missing=slot.Weapons.Count!=1 || slot.Weapons[0]!=weapon;
        if(missing){
            slot.Weapons.Clear();slot.Weapons.Add(weapon);
        }
        if(slot.Turrets==null)slot.Turrets=new System.Collections.Generic.List<Turret>();
        slot.WeaponInfo=weapon.info;
        if(missing || slot.FullAmmo<=0){slot.FullAmmo=capacity;slot.Ammo=weapon.ammo;}
    }
}
[HarmonyPatch(typeof(Turret),"Awake")]
internal static class AtlantTurretAwake {
    private static void Prefix(Turret __instance){
        var mount=__instance.GetComponent<NativeMount>();if(mount)mount.Repair(__instance);
    }
}
[HarmonyPatch(typeof(Turret),"Turret_OnInitialize")]
internal static class AtlantTurretInitialization {
    private static readonly MethodInfo initialize=AccessTools.Method(typeof(Turret),"Turret_OnInitialize");
    private static bool Prefix(Turret __instance,out NativeMount __state){
        __state=__instance.GetComponent<NativeMount>();
        if(!__state)return true;
        __state.Repair(__instance);
        var unit=__instance.GetAttachedUnit();
        if(!unit)return false;
        if(unit.IsServer)return unit.NetworkHQ && !__state.hostInitialized;
        return !__state.initialized;
    }
    private static void Postfix(Turret __instance,NativeMount __state,bool __runOriginal){
        if(!__state || !__runOriginal)return;
        __state.initialized=true;
        __state.hostInitialized=__instance.GetAttachedUnit().IsServer;
    }
    internal static void Recover(Turret turret){
        if(!turret)return;
        var marker=turret.GetComponent<NativeMount>();
        if(marker && !marker.hostInitialized)initialize.Invoke(turret,null);
    }
}
}
