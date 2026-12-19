using System;
using System.Collections.Generic;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
// Each stock station keeps its own serializable/networked ammo counter. Two
// stations share one physical Mk 26, so only its current type is allowed to fire.
public sealed partial class Ticonderoga {
    internal const int KiddSlots=9;
    internal const float KiddFarRange=100000f;
    public Transform[] harpoonDisplays;
    private KiddMagazineState kiddMagazine;
    private KiddVisual[] kiddVisuals;
    private KiddChannels kiddChannels;
    private List<TrackingInfo> kiddTracks;
    private float nextKiddScan,nextKiddSnapshot;
    private bool surfaceContact,farContact;

    private static int HarpoonSlot(int rail){return 7+rail;}
    private static int RailFor(int slot){return slot<2?slot:slot>=7 && slot<=8?slot-7:-1;}
    private int KiddStock(int slot){return slots[slot].Weapons[0].ammo;}
    private bool IsKiddHost(){return ship && !ship.disabled && ship.IsServer && ship.LocalSim && ship.NetworkHQ;}

    private void InitKidd(){
        if(kiddMagazine!=null)return;
        kiddMagazine=new KiddMagazineState(Time.time,Mark26Animation.Duration);
        kiddVisuals=new[]{new KiddVisual(KiddRound.Harpoon),new KiddVisual(KiddRound.Rim)};
        kiddChannels=new KiddChannels();
        kiddTracks=new List<TrackingInfo>();
    }
    private bool KiddHostile(Unit item){
        return item && !item.disabled && item.NetworkHQ && item.NetworkHQ!=ship.NetworkHQ && item.gameObject.activeInHierarchy;
    }
    private bool SurfaceEligible(Unit item,out float distanceSquared){
        distanceSquared=0f;
        if(!(item is Ship) || !KiddHostile(item) || !slots[2].WeaponInfo)return false;
        var req=slots[2].WeaponInfo.targetRequirements;
        distanceSquared=(item.transform.position-ship.transform.position).sqrMagnitude;
        return NavalRanges.InBand(Catalog.Harpoon,distanceSquared,req.maxRange) &&
            (FortContact.Published(sensor,item) || ship.NetworkHQ.IsTargetPositionAccurate(item,100f));
    }
    private void NoteKiddSurface(Unit item){
        float distance;
        if(!SurfaceEligible(item,out distance))return;
        surfaceContact=true;
        if(distance>KiddFarRange*KiddFarRange)farContact=true;
    }
    private void CheckKiddSurface(){
        surfaceContact=false;farContact=false;
        if(sensor && sensor.activated && sensor.IsOperational() && !sensor.IsJammed() && sensor.detectedTargets!=null){
            foreach(var item in sensor.detectedTargets){
                NoteKiddSurface(item);
                if(farContact)return;
            }
        }
        kiddTracks.Clear();
        ship.NetworkHQ.GetTargetsWithinRange(kiddTracks,ship.transform,slots[2].WeaponInfo.targetRequirements.maxRange,false);
        for(int i=0;i<kiddTracks.Count && !farContact;i++){
            Unit item;
            if(kiddTracks[i].TryGetUnit(out item))NoteKiddSurface(item);
        }
    }
    private bool UpdateKiddRules(){
        if(!IsKiddHost() || slots.Length!=KiddSlots || slots[8]==null || slots[2]==null)return false;
        InitKidd();
        float now=Time.time;
        if(now>=nextKiddScan){
            nextKiddScan=now+.25f;
            CheckKiddSurface();
        }
        kiddMagazine.Update(now,surfaceContact,farContact,KiddStock(0),KiddStock(1),KiddStock(7),KiddStock(8));
        return true;
    }
    private void TickKidd(){
        if(!UpdateKiddRules())return;
        float now=Time.time;
        bool periodic=now>=nextKiddSnapshot;
        if(periodic)nextKiddSnapshot=now+3f;
        for(int i=0;i<2;i++){
            var view=kiddVisuals[i];
            bool changed=view.Set(kiddMagazine.Loaded(i),kiddMagazine.Requested(i),kiddMagazine.SwitchRemaining(i,now),now);
            if((changed || periodic || view.dirty) && ship.persistentID.IsValid){
                ship.SingleRemoteFire(slots[i].Number,view.Snapshot(now));
                view.dirty=false;
            }
        }
    }

    private bool CanKiddRim(Unit item){
        if(!Online() || !sensor.IsOperational() || sensor.IsJammed() ||
           !(item is Aircraft || item is Missile) || !KiddHostile(item))return false;
        float range=TicoRoster.MapRange(item.transform.position.y-Datum.LocalSeaY);
        return (item.transform.position-ship.transform.position).sqrMagnitude<=range*range &&
            (FortContact.Published(sensor,item) || ship.NetworkHQ.IsTargetPositionAccurate(item,100f)) &&
            kiddChannels.Free(ship,item);
    }
    private bool KiddStationReady(int rail,KiddRound kind){
        return kiddMagazine.CanFire(rail,kind,Time.time) && Time.time>=kiddVisuals[rail].reloadUntil;
    }
    internal void FilterKidd(int slot,List<Unit> list){
        if(list==null || (slot!=2 && RailFor(slot)<0))return;
        if(!UpdateKiddRules()){list.Clear();return;}
        int rail=RailFor(slot);
        bool rim=slot<2;
        if(rail>=0 && !KiddStationReady(rail,rim?KiddRound.Rim:KiddRound.Harpoon)){list.Clear();return;}
        int write=0;
        for(int j=0;j<list.Count;j++){
            float distance;
            if(rim?CanKiddRim(list[j]):SurfaceEligible(list[j],out distance))list[write++]=list[j];
        }
        if(write<list.Count)list.RemoveRange(write,list.Count-write);
    }
    internal bool KiddCanFire(int slot,Unit target){
        if(!UpdateKiddRules())return false;
        float distance;
        if(slot==2)return SurfaceEligible(target,out distance);
        int rail=RailFor(slot);
        if(rail<0)return false;
        bool rim=slot<2;
        return KiddStationReady(rail,rim?KiddRound.Rim:KiddRound.Harpoon) &&
            (rim?CanKiddRim(target):SurfaceEligible(target,out distance));
    }
    internal void KiddBeginRim(){kiddChannels.pending++;}
    internal void KiddEndRim(){kiddChannels.pending--;}
    internal void KiddAfterShot(int slot,int remaining){
        int rail=RailFor(slot);
        if(rail<0)return;
        if(remaining>0 && (remaining&1)==0)
            kiddVisuals[rail].PairReload(Time.time);
        TickKidd();
    }
    private void KiddCreated(Missile round,Unit target){
        if(!IsKiddHost())return;
        InitKidd();
        kiddChannels.Record(round);
    }
    internal void ReceiveKidd(byte station,int cue){
        if(station>=2 || !KiddVisual.IsCue(cue))return;
        InitKidd();
        kiddVisuals[station].Receive(cue,Time.time);
    }
    private static void DrawKiddRounds(Transform[] nodes,int rail,bool type,int mask,float lift){
        if(nodes==null || nodes.Length!=4)return;
        for(int j=0;j<2;j++){
            var node=nodes[rail*2+j];
            if(!node)continue;
            bool visible=type && lift>.001f && (mask&(1<<j))!=0;
            if(node.gameObject.activeSelf!=visible)node.gameObject.SetActive(visible);
            if(visible)node.localPosition=Vector3.forward*((lift-1f)*Mark26Animation.LiftDistance);
        }
    }
    private void DrawKidd(){
        if(slots.Length!=KiddSlots || slots[8]==null || axles==null || axles.Length!=4 ||
           railFrames==null || railFrames.Length!=2)return;
        InitKidd();
        for(int rail=0;rail<2;rail++){
            var frame=railFrames[rail];
            if(!frame || !frame.parent || !frame.IsChildOf(ship.transform))continue;
            KiddRound kind;float lift;
            var view=kiddVisuals[rail];
            bool servicing=view.Pose(Time.time,out kind,out lift);
            bool rim=kind==KiddRound.Rim;
            int slot=rim?rail:HarpoonSlot(rail);
            if(servicing){
                frame.parent.localRotation=Quaternion.RotateTowards(frame.parent.localRotation,Quaternion.identity,90f*Time.deltaTime);
                frame.localRotation=Quaternion.RotateTowards(frame.localRotation,Quaternion.AngleAxis(-90f,Vector3.right),50f*Time.deltaTime);
            }else{
                var axis=axles[rim?rail:2+rail];
                if(mounts[slot] && axis){
                    frame.parent.localRotation=mounts[slot].transform.localRotation;
                    frame.localRotation=axis.localRotation;
                }
            }
            int mask=VisibleMask(KiddStock(slot));
            DrawKiddRounds(displays,rail,rim,mask,lift);
            DrawKiddRounds(harpoonDisplays,rail,!rim,mask,lift);
            if(doors!=null && doors.Length==4){
                float opening=view.Door(Time.time)*Mark26Animation.DoorTravel;
                for(int j=0;j<2;j++){
                    var door=doors[2*rail+j];
                    if(door)door.localPosition=Vector3.right*(j==0?-opening:opening);
                }
            }
            if(dishes!=null && dishes.Length>rail && dishes[rail] && dishes[rail].IsChildOf(ship.transform))
                dishes[rail].localRotation=mounts[rail].transform.localRotation;
        }
    }
}

// Count live game actors, including two distinct shots at the same target.
// Native MissileLauncher.Fire spawns synchronously; its prefix reserves the
// channel through the spawn callback, and its finalizer releases dry attempts.
internal sealed class KiddChannels {
    private readonly List<Missile> active=new List<Missile>(2);
    internal int pending;
    private bool restored;
    internal void Record(Missile actor){
        if(actor && !active.Contains(actor))active.Add(actor);
    }
    internal bool Free(Ship ship,Unit target){
        if(!restored){
            restored=true;
            for(int i=0;i<UnitRegistry.allUnits.Count;i++){
                var m=UnitRegistry.allUnits[i] as Missile;
                if(m && m.owner==ship && m.definition && m.definition.jsonKey==Catalog.Standard)Record(m);
            }
        }
        bool assigned=false;
        for(int i=active.Count-1;i>=0;i--){
            var m=active[i];
            if(!m || m.disabled || !m.gameObject.activeInHierarchy || (m.owner && m.owner!=ship)){active.RemoveAt(i);continue;}
            if(m.targetID.IsValid && m.targetID==target.persistentID)assigned=true;
        }
        return !assigned && active.Count+pending<2;
    }
}
internal sealed class KiddVisual {
    // One RPC carries both types and the remaining switch or ordinary reload.
    private const int Base=810000,Block=256,SwitchTenths=160;
    private KiddRound from,to;
    private float switchUntil;
    internal float reloadUntil;
    internal bool dirty;
    internal KiddVisual(KiddRound type){from=to=type;}
    internal static bool IsCue(int cue){return cue<=-Base && cue> -Base-4*Block;}
    internal bool Set(KiddRound loaded,KiddRound requested,float remaining,float now){
        bool changed=from!=loaded || to!=requested;
        from=loaded;to=requested;switchUntil=now+remaining;
        return changed;
    }
    internal void PairReload(float now){reloadUntil=now+Mark26Animation.Duration;dirty=true;}
    internal int Snapshot(float now){
        int types=(from==KiddRound.Harpoon?2:0)+(to==KiddRound.Harpoon?1:0);
        float remaining=from!=to?switchUntil-now:reloadUntil-now;
        return -Base-types*Block-Mathf.RoundToInt(Mathf.Clamp(remaining*10f,0f,SwitchTenths));
    }
    internal void Receive(int cue,float now){
        int packet=-Base-cue,types=packet/Block;
        from=(types&2)==0?KiddRound.Rim:KiddRound.Harpoon;
        to=(types&1)==0?KiddRound.Rim:KiddRound.Harpoon;
        float remain=(packet%Block)*.1f;
        switchUntil=from!=to?now+remain:now;
        reloadUntil=from==to?now+remain:now;
    }
    private static float Ease(float fromTime,float toTime,float time){
        return Mathf.SmoothStep(0f,1f,Mathf.InverseLerp(fromTime,toTime,time));
    }
    internal float Door(float now){
        float reload=Mark26Animation.Duration;
        if(from!=to && switchUntil>now){
            float elapsed=2f*reload-(switchUntil-now);
            return Ease(2.2f,3.0f,elapsed)*(1f-Ease(2f*reload-1.6f,2f*reload-.1f,elapsed));
        }
        if(reloadUntil<=now)return 0f;
        float age=reload-(reloadUntil-now);
        return Ease(3.1f,3.85f,age)*(1f-Ease(7.15f,7.95f,age));
    }
    internal bool Pose(float now,out KiddRound kind,out float lift){
        float reload=Mark26Animation.Duration;
        float remaining=switchUntil-now;
        if(from!=to && remaining>0){
            bool lowering=remaining>reload;
            kind=lowering?from:to;
            float phase=(lowering?2f*reload:reload)-remaining;
            lift=lowering?1f-Ease(3.0f,reload,phase):Ease(0f,reload-1.65f,phase);
            return true;
        }
        kind=to;
        float left=reloadUntil-now;
        lift=left>0f?Ease(3.90f,7.10f,reload-left):1f;
        return left>0f;
    }
}
[HarmonyPatch(typeof(Turret),"ChooseTarget")]
internal static class KiddChooseTarget {
    internal static void Prefix(Turret __instance,List<Unit> ___potentialTargets){
        var owner=__instance.GetAttachedUnit();
        if(!LiveLoadout.IsKidd(owner) || !owner.IsServer || !owner.LocalSim)return;
        if(Mk45Card.FilterKidd(__instance,___potentialTargets))return;
        var mark=__instance.GetComponent<NativeMount>();
        var c=owner.GetComponent<Ticonderoga>();
        if(mark && c && mark.displayOrder>=0)c.FilterKidd(mark.displayOrder,___potentialTargets);
    }
}
[HarmonyPatch(typeof(MissileLauncher),"Fire")]
internal static class KiddFire {
    internal struct State {
        internal Ticonderoga controller;
        internal int before,slot;
        internal bool reserved;
    }
    internal static bool Prefix(MissileLauncher __instance,Unit __0,Unit __1,out State __state){
        __state=default(State);
        if(!LiveLoadout.IsKidd(__0) || !__0.IsServer || !__0.LocalSim)return true;
        var marker=__instance.GetComponent<NativeMount>();
        if(!marker)return true;
        int slot=marker.displayOrder;
        var c=__0.GetComponent<Ticonderoga>();
        if(!c || !c.KiddCanFire(slot,__1))return false;
        __state.controller=c;__state.slot=slot;__state.before=__instance.ammo;
        if(slot<2){c.KiddBeginRim();__state.reserved=true;}
        return true;
    }
    internal static void Finalizer(MissileLauncher __instance,State __state){
        if(!__state.controller)return;
        if(__state.reserved)__state.controller.KiddEndRim();
        if(__instance.ammo<__state.before)__state.controller.KiddAfterShot(__state.slot,__instance.ammo);
    }
}
}
