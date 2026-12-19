using System;
using UnityEngine;

namespace ColdWarNaval {
// Each reservation is shared by the two game stations on one ship. A confirmed
// spawn replaces the reservation without consuming a second entry.
internal sealed class SarychRoster {
    internal const int PerSide=3;
    private struct Entry {
        internal Unit target;
        internal Missile actor;
        internal SarychRail pending;
        internal float expires;
        internal int side;
    }
    private readonly Entry[] entries=new Entry[2*PerSide];
    internal static int Side(Ship ship,Unit target){
        return ship.transform.InverseTransformPoint(target.transform.position).x<0?-1:1;
    }
    internal void Prune(Ship ship,float now){
        for(int i=0;i<entries.Length;i++){
            var e=entries[i];var target=e.target;
            if(ReferenceEquals(target,null))continue;
            bool lost=!target || target.disabled || !target.gameObject.activeInHierarchy ||
                      !target.NetworkHQ || target.NetworkHQ==ship.NetworkHQ;
            if(!lost && e.pending)lost=e.pending.pending!=target;
            else if(!lost && !ReferenceEquals(e.actor,null)){
                var m=e.actor;
                lost=!m || m.disabled || !m.gameObject.activeInHierarchy ||
                    (m.owner && m.owner!=ship) || (m.targetID.IsValid && m.targetID!=target.persistentID);
            }else if(!lost)lost=now>=e.expires;
            if(lost)entries[i]=default(Entry);
        }
    }
    // Read-only view for the six animated faces. A queued request has no
    // visible contact until the game has actually created its 9M38 actor.
    internal Unit DisplayContact(int index,out int side){
        var e=entries[index];side=e.side;
        if(!e.target || e.target.disabled || !e.target.gameObject.activeInHierarchy ||
           !e.actor || e.actor.disabled || !e.actor.gameObject.activeInHierarchy ||
           (e.actor.targetID.IsValid && e.actor.targetID!=e.target.persistentID))return null;
        return e.target;
    }
    internal int Count(int side){
        int n=0;
        for(int i=0;i<entries.Length;i++)if(entries[i].target && entries[i].side==side)n++;
        return n;
    }
    internal bool Available(Ship ship,Unit t,SarychRail current=null){
        if(!t)return false;
        int side=Side(ship,t),used=0;
        for(int i=0;i<entries.Length;i++){
            var e=entries[i];if(!e.target)continue;
            if(current && e.pending==current && e.target==t)continue;
            if(e.target==t)return false;
            if(e.side==side)used++;
        }
        return used<PerSide;
    }
    internal bool Reserve(Ship ship,Unit t,SarychRail rail){
        if(!rail || rail.pending || !Available(ship,t))return false;
        for(int i=0;i<entries.Length;i++)if(!entries[i].target){
            entries[i]=new Entry{target=t,pending=rail,side=Side(ship,t)};
            rail.pending=t;return true;
        }
        return false;
    }
    internal void Confirm(Ship ship,Unit t,Missile m){
        if(!t || !m)return;
        for(int i=0;i<entries.Length;i++)if(entries[i].target==t){
            if(!entries[i].actor){
                entries[i].actor=m;entries[i].pending=null;entries[i].side=Side(ship,t);
            }
            return;
        }
        if(!Available(ship,t))return;
        for(int i=0;i<entries.Length;i++)if(!entries[i].target){
            entries[i]=new Entry{target=t,actor=m,side=Side(ship,t)};return;
        }
    }
    internal void Finish(Ship ship,SarychRail rail,bool fired,float now){
        for(int i=0;i<entries.Length;i++){
            if(entries[i].pending!=rail)continue;
            if(fired){
                // SpawnMissile may be deferred by one or more Unity frames.
                entries[i].side=Side(ship,entries[i].target);
                entries[i].pending=null;entries[i].expires=now+2f;
            }else entries[i]=default(Entry);
        }
        rail.pending=null;
    }
}
public sealed class SarychRail:MonoBehaviour {
    internal const int Capacity=24;
    internal const float Reload=12f;
    internal const float PoseTime=.55f;
    public int index;
    public Transform yaw,pitch,display;
    public Transform[] doors;
    public ShipPart part;
    public MissileLauncher launcher;
    public Turret director;
    internal WeaponStation station;
    internal Unit pending;
    internal bool committing;
    internal float readyAt,showAt;
    private float tilt;
    private readonly SarychYaw turn=new SarychYaw();
    private bool bound,visible;
    private Quaternion restYaw,restPitch;
    private readonly SarychReload refill=new SarychReload();
    private int visualCount;
    internal bool Usable(Ship ship){
        return bound && part && !part.IsDetached() && (!part.parentUnit || part.parentUnit==ship) &&
            yaw && yaw.gameObject.activeInHierarchy && pitch && launcher && launcher.ammo>0;
    }
    internal void Bind(WeaponStation slot){
        station=slot;
        if(bound)return;
        restYaw=yaw.localRotation;restPitch=pitch.localRotation;
        refill.Bind(doors,display);
        visualCount=launcher.ammo;visible=visualCount>0;display.gameObject.SetActive(visible);bound=true;
    }
    internal bool Free(float now){return !pending && now>=readyAt-PoseTime;}
    // Only visual state is replicated. Use a reserved negative range independent
    // of native shot numbers and the existing cruiser door events.
    internal const int PoseCode=300000,ReloadCode=400000;
    internal static bool IsPose(int n){return n<=-PoseCode && n> -PoseCode-360*91;}
    internal static bool IsReload(int n){return n<=-ReloadCode && n> -ReloadCode-(Capacity+1)*128;}
    internal int Snapshot(float now){
        int tenths=Mathf.RoundToInt(Mathf.Clamp(readyAt-now,0,Reload)*10);
        return -ReloadCode-Math.Max(0,Math.Min(Capacity,launcher.ammo))*128-tenths;
    }
    internal void Apply(int cue,float now){
        if(IsPose(cue)){
            int q=-PoseCode-cue;turn.Move(q/91,now);tilt=q%91;
        }else if(IsReload(cue)){
            int q=-ReloadCode-cue;
            visualCount=q/128;
            float remaining=Math.Min(120,q%128)*.1f;
            float stamp=now+remaining;
            // Keep the original poses across periodic updates. A client
            // joining part-way through gets the right animation phase.
            // Do not replay the final pose over an already turning arm.
            if(visualCount>0 && (remaining>Reload-SarychReload.End || (remaining>0 && refill.active))){
                if(!refill.active || Mathf.Abs(stamp-readyAt)>.16f){
                    refill.Begin(pitch);
                    readyAt=stamp;
                }
            }else{
                readyAt=stamp;refill.active=false;
            }
            if(readyAt>now+.6f){turn.Move(0f,now);tilt=0;}
        }
    }
    internal void Pose(Ship ship,float now){
        var v=ship.transform.InverseTransformDirection(pending.transform.position-yaw.position);
        int h=Mathf.RoundToInt(Mathf.Repeat(Mathf.Atan2(v.x,v.z)*Mathf.Rad2Deg-180f*index,360))%360;
        int e=Mathf.RoundToInt(Mathf.Clamp(Mathf.Atan2(v.y,new Vector2(v.x,v.z).magnitude)*Mathf.Rad2Deg,12f,85f));
        int cue=-PoseCode-h*91-e;
        Apply(cue,now);ship.SingleRemoteFire(station.Number,cue);
        showAt=Mathf.Max(readyAt,Mathf.Max(now+PoseTime,turn.End));
    }
    internal void Animate(float now){
        if(!bound || !yaw || !pitch || !display)return;
        yaw.localRotation=restYaw*Quaternion.AngleAxis(turn.Angle(now),Vector3.up);
        bool show=visualCount>0;
        if(refill.active && show){
            float age=Reload-(readyAt-now);
            show=refill.Sample(age,restPitch,pitch,display);
        }else refill.Rest(display);
        if(visualCount<=0)show=false;
        if(show!=visible){visible=show;display.gameObject.SetActive(show);}
        if(refill.active)return;
        pitch.localRotation=Quaternion.RotateTowards(pitch.localRotation,restPitch*Quaternion.AngleAxis(-tilt,Vector3.right),180f*Time.deltaTime);
    }
    internal void Complete(Ship ship,SarychRoster roster,bool valid,float now){
        if(!pending || now<showAt || now<readyAt)return;
        int before=launcher.ammo;
        try{
            if(valid && Usable(ship) && roster.Available(ship,pending,this)){
                Fields.Set(launcher,"currentCell",0);
                committing=true;
                launcher.Fire(ship,pending,ship.rb?ship.rb.linearVelocity:Vector3.zero,station,default(GlobalPosition));
            }
        }finally{
            committing=false;
            bool fired=launcher.ammo<before;
            roster.Finish(ship,this,fired,now);
            turn.Move(0f,now);tilt=0;
            if(fired){
                readyAt=now+Reload;visualCount=launcher.ammo;
                if(visualCount>0)refill.Begin(pitch);
                else refill.active=false;
                ship.SingleRemoteFire(station.Number,Snapshot(now));
            }else ship.SingleRemoteFire(station.Number,-PoseCode);
            Animate(now);
        }
    }
}
}
