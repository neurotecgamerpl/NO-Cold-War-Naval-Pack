using System.Collections;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
// This component is added only by the saved-mission spawner. A launcher never creates it.
public sealed class MissionCruiseTarget:MonoBehaviour {
    private Missile round;
    private string targetName;
    private bool initialized,applied;
    private OpticalSeekerCruiseMissile seeker;

    internal void Bind(Missile item,string selected){
        round=item;targetName=selected;
        seeker=item.GetComponentInChildren<OpticalSeekerCruiseMissile>(true);
        if(!seeker)return;
        // The server can finish LocalStart synchronously inside SpawnSavedMissile.
        // Unity 0.35 sets this nonserialized vector to forward * 1000 in Initialize.
        initialized=Fields.Get<Vector3>(seeker,"terrainClearVector").sqrMagnitude>0f;
        if(!Apply())StartCoroutine(WaitForMissionUnits());
    }
    internal void OnSeekerReady(){initialized=true;Apply();}
    private IEnumerator WaitForMissionUnits(){
        float deadline=Time.time+8f;
        while(!applied && round && !round.disabled && Time.time<deadline){
            yield return new WaitForSeconds(.10f);
            Apply();
        }
    }
    private bool Apply(){
        if(applied || !initialized || !round || round.disabled || !round.IsServer || !round.LocalSim || !round.NetworkHQ || !seeker)return applied;
        Unit target;
        if(round.targetID.IsValid){
            if(!UnitRegistry.TryGetUnit(round.targetID,out target))return false;
        }else if(!UnitRegistry.TryGetUnit(targetName,out target,false))return false;
        if(!target || target.disabled || !target.NetworkHQ || target.NetworkHQ==round.NetworkHQ)return false;
        string key=round.definition.jsonKey;
        if(BunkerRules.Tomahawk(key)?!BunkerRules.Accepts(key,target):!(target is Ship))return false;
        if(!round.targetID.IsValid)round.SetTarget(target);
        GlobalPosition position;
        if(!round.NetworkHQ.TryGetKnownPosition(target,out position))position=target.GlobalPosition();
        Fields.Set(seeker,"targetUnit",target);
        Fields.Set(seeker,"targetHQAtLaunch",target.NetworkHQ);
        Fields.Set(seeker,"knownPos",position);
        Fields.Set(seeker,"aimPos",position);
        round.SetAimpoint(position,Vector3.zero);
        applied=true;
        return true;
    }
}
[HarmonyPatch(typeof(Spawner),"SpawnSavedMissile")]
internal static class SavedCruiseTarget {
    internal static bool Supported(Missile round){
        if(!round || !round.definition)return false;
        string key=round.definition.jsonKey;
        return BunkerRules.Tomahawk(key) || key==Catalog.Moskit || key==Catalog.Bazalt || key==Catalog.Granit || key==Catalog.Harpoon || key=="AShM1";
    }
    static void Postfix(Missile __result,string __4,string __5){
        if(__result && __result.IsServer && __result.definition && __result.definition.jsonKey==Catalog.Standard){
            // NO loads saved missiles independently of MissileLauncher.Fire. Its
            // guiding-unit argument is already resolved when the ship exists.
            Unit owner=__result.owner;
            if(!owner && !string.IsNullOrEmpty(__5))UnitRegistry.TryGetUnit(__5,out owner,false);
            if(LiveLoadout.IsKidd(owner)){
                var kidd=owner.GetComponent<Ticonderoga>();
                if(kidd)kidd.Created(__result,null);
            }
            return;
        }
        if(!Supported(__result) || !__result.IsServer || string.IsNullOrEmpty(__4))return;
        __result.gameObject.AddComponent<MissionCruiseTarget>().Bind(__result,__4);
    }
}
[HarmonyPatch(typeof(OpticalSeekerCruiseMissile),"Initialize")]
internal static class MissionSeekerReady {
    internal static void Prefix(Missile ___missile,ref Unit __0){
        if(!___missile || !___missile.definition || !__0)return;
        var key=___missile.definition.jsonKey;
        if(BunkerRules.Restricted(key) && !BunkerRules.Accepts(key,__0))__0=null;
    }
    static void Postfix(Missile ___missile,bool __runOriginal){
        if(!__runOriginal || !SavedCruiseTarget.Supported(___missile))return;
        var mission=___missile.GetComponent<MissionCruiseTarget>();
        if(mission)mission.OnSeekerReady();
    }
}
}
