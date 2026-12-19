using System;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
// Game-only balance. Each cloned definition owns its own armor object. The
// native Missile component resets HP on every enable, including pooled reuse.
internal static class Cg52Balance {
    internal const float Health=40f;
    internal const float FortPoints=20f;
    internal static ArmorProperties Profile(ArmorProperties stock){
        if(stock==null)stock=new ArmorProperties{pierceTolerance=1f,blastTolerance=1f,fireTolerance=1f};
        return new ArmorProperties{
            pierceArmor=stock.pierceArmor*.6f,blastArmor=stock.blastArmor*.6f,
            fireArmor=stock.fireArmor*.6f,overpressureLimit=stock.overpressureLimit,
            pierceTolerance=Mathf.Max(.1f,stock.pierceTolerance*.8f),
            blastTolerance=Mathf.Max(.1f,stock.blastTolerance*.8f),
            fireTolerance=Mathf.Max(.1f,stock.fireTolerance*.8f)
        };
    }
}

[HarmonyPatch(typeof(Missile),"OnEnable")]
internal static class Cg52PoolHealth {
    internal static void Postfix(Missile __instance,ref float ___hitpoints){
        // The game can enable a clone before it assigns its network definition.
        // Our playback component exists only on the two CG-52 prefabs.
        var marker=__instance.GetComponent<TomahawkPlayback>();
        if(!marker)return;
        marker.lastFortEvent=default(PersistentID);
        ___hitpoints=Cg52Balance.Health;
    }
}

// In NO 0.35 the synchronous damage callback contains the dealer ID, which
// belongs to a unit that can have multiple weapons. Keep the *item* ID from
// the enclosing game event, also restoring it after nested events or exceptions.
[HarmonyPatch(typeof(DamageEffects),"BlastFrag")]
internal static class Cg52DamageEvent {
    [ThreadStatic] internal static PersistentID current;
    internal static void Prefix(PersistentID __3,out PersistentID __state){
        __state=current;
        current=default(PersistentID);
        PersistentUnit origin;
        if(__3.IsValid && UnitRegistry.TryGetPersistentUnit(__3,out origin) &&
           origin!=null && origin.definition && origin.definition.jsonKey==Catalog.Fort)
            current=__3;
    }
    internal static void Finalizer(PersistentID __state){current=__state;}
}

[HarmonyPatch(typeof(Missile),"TakeDamage")]
internal static class Cg52FortPoints {
    // Normalize one nonempty CWSP event to a single HP debit on each CG-52
    // object. NO still owns attribution, depletion and the network lifecycle.
    // Other game items keep the normal damage rules against the new profile.
    internal static bool Prefix(Missile __instance,ArmorProperties ___armorProperties,
                                ref float __0,ref float __1,ref float __2,ref float __3,
                                float __4,PersistentID __5){
        var id=Cg52DamageEvent.current;
        if(!id.IsValid || !__instance || __instance.disabled || !__instance.definition ||
           !BunkerRules.Tomahawk(__instance.definition.jsonKey) || ___armorProperties==null ||
           !__5.IsValid || __5==__instance.ownerID || __5==__instance.persistentID ||
           __4>0f || !(__0>0f || (__1>0f && __2>0f) || __3>0f))return true;
        var marker=__instance.GetComponent<TomahawkPlayback>();
        if(!marker)return true;
        if(marker.lastFortEvent==id)return false;
        marker.lastFortEvent=id;
        __0=__3=0f;
        __2=1f;
        // A small rounding allowance keeps two floating point debits from
        // leaving a fraction of a point on a fresh instance.
        __1=___armorProperties.blastArmor+(Cg52Balance.FortPoints+.001f)*Mathf.Max(.1f,___armorProperties.blastTolerance);
        return true;
    }
}

// NO calls this method once with the actual collider's damageable on an armed
// direct contact. No map searches, inferred target, or nearby-object queries.
[HarmonyPatch(typeof(Missile),"PenetrateObject")]
internal static class Cg52ShelterContact {
    private static UnitPart FindPart(Unit unit,IDamageable direct){
        var hangar=unit.GetComponentInChildren<Hangar>(true);
        if(hangar && hangar.attachedUnit==unit){
            var linked=Fields.Get<UnitPart>(hangar,"criticalPart");
            if(linked && linked.parentUnit==unit && linked.hitPoints>0)return linked;
        }
        if(unit.partLookup!=null){
            foreach(var part in unit.partLookup)
                if(part && part.parentUnit==unit && part.hitPoints>0 && Fields.Get<bool>(part,"criticalPart"))
                    return part;
        }
        var same=direct as UnitPart;
        return same && same.parentUnit==unit?same:null;
    }
    internal static void Postfix(Missile __instance,IDamageable __0){
        if(__0==null || !__instance || !__instance.definition ||
           __instance.definition.jsonKey!=Catalog.TomC || !__instance.IsServer)return;
        var unit=__0.GetUnit();
        if(!unit || !unit.IsServer || unit.disabled || !unit.definition || unit.definition.code!="HGR-H")return;
        var part=FindPart(unit,__0);
        if(!part || !(part.hitPoints>0f))return;
        // Only consume the remaining HP on the contacted hangar. This goes
        // through NO's own indestructible-scenery check, score and RPC.
        part.TakeDamage(0f,0f,0f,0f,part.hitPoints,__instance.ownerID);
    }
}
}
