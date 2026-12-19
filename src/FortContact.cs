using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
internal static class FortContact {
    internal static bool Published(Radar source,Unit target){
        return source && source.detectedTargets!=null && source.detectedTargets.Contains(target);
    }
    internal static bool FromCruiser(Missile round){
        return round && round.LocalSim && round.definition && round.definition.jsonKey==Catalog.Fort &&
               LiveLoadout.IsCruiser(round.owner as Ship);
    }
}
[HarmonyPatch(typeof(SARHSeeker),"Initialize")]
internal static class StartFortContact {
    [HarmonyBefore("no.ground.s75battery")]
    static void Prefix(Missile ___missile){
        if(!FortContact.FromCruiser(___missile))return;
        var controller=___missile.owner.GetComponent<Cruiser>();
        if(controller && controller.volna)___missile.owner.radar=controller.volna;
    }
    static void Postfix(Missile ___missile,Unit __0,Radar ___radarSource,ref float ___lastTrackingCheck,bool __runOriginal){
        if(!__runOriginal || !(__0 is Missile) || !FortContact.FromCruiser(___missile))return;
        // Initialize timestamps an empty signal cache. Let the first native read sample this contact.
        bool published=FortContact.Published(___radarSource,__0);
        if(published)___lastTrackingCheck=float.NegativeInfinity;
        var controller=___missile.owner.GetComponent<Cruiser>();
        if(!controller || controller.loggedFortContact)return;
        controller.loggedFortContact=true;
        Plugin.Log.LogInfo(controller.Title+" Fort init | round="+___missile.persistentID+" | requested="+__0.persistentID+
            " | assigned="+___missile.targetID+" | radarContact="+published+" | detector="+(___radarSource?___radarSource.name:"none"));
    }
}
[HarmonyPatch(typeof(SARHSeeker),"Seek")]
internal static class RestoreFortContact {
    static void Prefix(Missile ___missile,Unit ___targetUnit,Radar ___radarSource,ref Transform ___targetTransform,float ___lastTrackingCheck){
        // SearchMode clears the Transform after loss. Seek otherwise skips the native
        // signal check even if the ship publishes the same target again.
        if(___targetTransform || !(___targetUnit is Missile) || !___targetUnit || ___targetUnit.disabled ||
           !FortContact.FromCruiser(___missile))return;
        if(Time.timeSinceLevelLoad-___lastTrackingCheck<.2f)return;
        var owner=___missile.owner;
        if(owner.disabled || !owner.NetworkHQ || !___targetUnit.NetworkHQ || owner.NetworkHQ==___targetUnit.NetworkHQ ||
           (___missile.targetID.IsValid && ___missile.targetID!=___targetUnit.persistentID))return;
        if(!FortContact.Published(___radarSource,___targetUnit) || ___radarSource.GetAttachedUnit()!=owner ||
           !___radarSource.activated || !___radarSource.IsOperational() || ___radarSource.IsJammed())return;
        ___targetTransform=___targetUnit.transform;
    }
}
}
