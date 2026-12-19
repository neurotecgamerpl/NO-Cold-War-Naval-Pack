using System;
using System.Collections.Generic;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
// Six inventory entries on two physical islands. The interface merges matching
// WeaponInfo references. The indices are also used by the multiplayer replicas.
internal static class BunkerRules {
    internal const int Cells=61,Groups=6,Slots=Groups+4;
    internal const float Mach=.75f,MapRange=460000f,SeaHeight=30f,Damage=450f;
    private static readonly int[] starts={0,45,51,Cells};
    internal static int Capacity(int slot){
        if(slot<0 || slot>=Groups)throw new ArgumentOutOfRangeException("slot");
        return starts[slot/2+1]-starts[slot/2];
    }
    internal static int Lid(int slot,int index){
        if(index<0 || index>=Capacity(slot))throw new ArgumentOutOfRangeException("index");
        return (slot%2)*Cells+starts[slot/2]+index;
    }
    internal static bool Tomahawk(string key){return key==Catalog.TomB || key==Catalog.TomC;}
    internal static bool Accepts(string key,Unit entity){
        if(!entity || entity.disabled)return false;
        if(key==Catalog.TomB || key==Catalog.Harpoon)return entity is Ship;
        if(key==Catalog.TomC)return entity is GroundVehicle || entity is Building;
        if(key==Catalog.Boosted)return entity is Aircraft || entity is Missile;
        return false;
    }
    internal static bool Restricted(string key){return Tomahawk(key) || key==Catalog.Harpoon;}
    internal static bool Eligible(string key,Unit owner,Unit target){
        return Accepts(key,target) && (!Restricted(key) ||
            NavalRanges.PastMinimum(key,(target.transform.position-owner.transform.position).sqrMagnitude));
    }
    internal static void Filter(string key,Unit owner,List<Unit> list){
        if(list==null)return;
        int n=0;
        for(int i=0;i<list.Count;i++)if(Eligible(key,owner,list[i]))list[n++]=list[i];
        if(n<list.Count)list.RemoveRange(n,list.Count-n);
    }
}

// Read only the ammunition values published by Nuclear Option. A late join
// has no previous frame and must not replay all the old animations.
internal sealed class BunkerCovers {
    private readonly int[] previous={-1,-1,-1,-1,-1,-1};
    private readonly float[] opened=new float[2*BunkerRules.Cells];
    private readonly List<int> moving=new List<int>(8);
    internal void Update(Transform[] lids,WeaponStation[] slots,float now){
        if(lids==null || lids.Length!=opened.Length || slots.Length<BunkerRules.Groups)return;
        for(int i=0;i<BunkerRules.Groups;i++){
            var slot=slots[i];
            if(slot==null)continue;
            int capacity=BunkerRules.Capacity(i);
            int count=Math.Max(0,Math.Min(capacity,slot.Ammo));
            for(int j=previous[i];j>count;j--){
                int cell=BunkerRules.Lid(i,capacity-j);
                if(!moving.Contains(cell))moving.Add(cell);
                opened[cell]=now;
            }
            previous[i]=count;
        }
        for(int j=moving.Count-1;j>=0;j--){
            int cell=moving[j];
            float age=now-opened[cell];
            var lid=lids[cell];
            if(lid)lid.localRotation=Quaternion.AngleAxis(-88f*Mathf.Clamp01((1.2f-age)/.40f),Vector3.right);
            if(age>=1.2f || !lid)moving.RemoveAt(j);
        }
    }
}

public sealed class BunkerBoosterDisplay:MonoBehaviour {
    public Transform tail;
    private Missile actor;
    private void OnEnable(){actor=GetComponent<Missile>();if(tail)tail.gameObject.SetActive(true);}
    private void LateUpdate(){
        if(actor && tail && tail.gameObject.activeSelf && actor.timeSinceSpawn>=GamePace.Intro)
            tail.gameObject.SetActive(false);
    }
}

// Preserve the game rule when a saved mission or command changes a unit reference.
[HarmonyPatch(typeof(Missile),"SetTarget",new[]{typeof(Unit)})]
internal static class BunkerUnitReference {
    internal static bool Prefix(Missile __instance,Unit __0){
        if(!__0 || !__instance.definition)return true;
        string key=__instance.definition.jsonKey;
        return !BunkerRules.Restricted(key) || BunkerRules.Accepts(key,__0);
    }
}
}
