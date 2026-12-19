using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace ColdWarNaval {
// Visual timeline in mission seconds. The stock game launcher owns projectile creation and ammo.
public sealed class OsaMount:MonoBehaviour {
    public Ship owner;
    public MissileLauncher launcher;
    public Turret director;
    public Transform rim,coverA,coverB,lift,cradle;
    public Transform[] rounds,ports;
    public MeshFilter[] obstacles;
    public int side;
    public ShipPart compartment;
    internal WeaponStation station;
    public OsaDirector tracker;
    enum Position { Stowed, Rising, OnDeck, Lowering, Reloading }
    Position phase;
    Unit pending;
    Unit assigned,lastInPair;
    Missile inFlight;
    float awaitingSpawnUntil;
    Vector3 initialA,initialB,initialLift;
    Quaternion initialCradle;
    bool bound,needsReload;
    internal bool committing;
    float phaseStart,shotAt,lastActivity,heading,pitch,radarHeading,radarPitch,nextBearing;
    bool hasBearing;
    float nextSnapshot;
    int mask,previousBearing=-1;
    internal const float Doors=1.1f,Raised=3f,Aimed=4.2f,Idle=30f,Reload=10f;
    internal static OsaMount Fit(int side,Ship ship,Transform root,Dictionary<string,Transform> art,MissileDefinition round,Turret template,Radar radar){
        var host=new GameObject("Osa-M "+side);host.transform.SetParent(root,false);
        var m=host.AddComponent<OsaMount>();m.owner=ship;
        m.rim=art["Osa rim "+side];m.coverA=art["Osa lid A "+side];m.coverB=art["Osa lid B "+side];
        m.lift=art["Osa lift "+side];m.cradle=art["Osa cradle "+side];
        m.compartment=m.rim.GetComponentInParent<ShipPart>(true);
        m.coverA.SetParent(m.rim,true);m.coverB.SetParent(m.rim,true);m.lift.SetParent(m.rim,true);m.cradle.SetParent(m.lift,true);
        m.side=side==0?-1:1;
        m.obstacles=art.Where(p=>DeckGunClearance.Solid(p.Key) || p.Key=="Stern fittings" || p.Key=="Top Dome foundation" || p.Key=="After deck")
            .Select(p=>p.Value.GetComponent<MeshFilter>()).ToArray();
        m.rounds=new Transform[2];var ports=m.ports=new Transform[2];
        for(int i=0;i<2;i++){
            var point=Artwork.PointAt(m.cradle,"Osa rail "+side+"-"+i,new Vector3(i==0?-.71f:.71f,0,.32f),Quaternion.Euler(-90,0,0));
            // MissileLauncher.OnEnable disables its port objects. Keep the display on a sibling.
            var display=Artwork.PointAt(m.cradle,"Osa loaded "+side+"-"+i,point.localPosition,point.localRotation);
            ports[i]=point;m.rounds[i]=display;
            Artwork.DisplayRound(display,round);
        }
        m.launcher=host.AddComponent<MissileLauncher>();var w=m.launcher;
        w.attachedUnit=ship;w.missile=round;w.info=round.unitPrefab.GetComponent<Missile>().GetWeaponInfo();
        w.ammo=20;w.Rearmable=false;
        Fields.Set(w,"maxAmmo",w.ammo);Fields.Set(w,"launchTransforms",ports);Fields.Set(w,"currentCell",0);
        Fields.Set(w,"fireInterval",.2f);Fields.Set(w,"ejectionVelocity",new Vector3(0,0,24f));
        var elevation=Artwork.PointAt(host.transform,"Osa director elevation",Vector3.zero,Quaternion.identity);
        m.tracker=OsaDirector.Install(side,ship,art,radar);
        m.director=ShipWeapons.FitTurret(host,ship,w,elevation,template,m.tracker.sensor,false,w.ammo,m.compartment);
        return m;
    }
    internal void Bind(Ship ship){
        owner=ship;station=director.GetWeaponStations()[0];NativeStation.Bind(ship,station,launcher,director);
        if(bound)return;
        initialA=coverA.localPosition;initialB=coverB.localPosition;initialLift=lift.localPosition;initialCradle=cradle.localRotation;
        bound=true;SetLoad(launcher.ammo==0?0:launcher.ammo%2==0?3:2);
    }
    void SetLoad(int value){
        mask=value;
        for(int i=0;i<2;i++)rounds[i].gameObject.SetActive((mask&(1<<i))!=0);
    }
    bool Operable(){return bound && !owner.disabled && compartment && !compartment.IsDetached() && rim && rim.gameObject.activeInHierarchy && tracker && tracker.Online();}
    bool CanTrack(Unit t){
        if(!Operable() || !(t is Aircraft || t is Missile) || !t || t.disabled || !t.NetworkHQ || t.NetworkHQ==owner.NetworkHQ || !owner.NetworkHQ)return false;
        var dest=t.transform.position-rim.position;
        var req=launcher.info.targetRequirements;float range=dest.sqrMagnitude;
        if(range>req.maxRange*req.maxRange || range<req.minRange*req.minRange ||
           side*owner.transform.InverseTransformDirection(dest).x<0 || !owner.NetworkHQ.IsTargetPositionAccurate(t,100f))return false;
        return true;
    }
    internal bool Accepts(Unit t){
        if(!CanTrack(t))return false;
        var start=rim.position+rim.up*2.25f;
        return DeckGunClearance.PathClear(owner.transform,obstacles,start,start+Vector3.ClampMagnitude(t.transform.position-start,200f));
    }
    internal bool Busy {get{return pending || GuidedTarget() || phase==Position.Rising || phase==Position.Lowering || phase==Position.Reloading || mask==0;}}
    Unit GuidedTarget(){
        if(assigned && !assigned.disabled && assigned.gameObject.activeInHierarchy &&
           ((inFlight && !inFlight.disabled && inFlight.gameObject.activeInHierarchy) || (!inFlight && Time.time<awaitingSpawnUntil)))return assigned;
        assigned=null;inFlight=null;return null;
    }
    internal Unit Pending {get{return pending?pending:GuidedTarget();}}
    internal void Track(Missile m,Unit t){
        if(!m || !t || (t!=pending && t!=assigned))return;
        assigned=t;inFlight=m;awaitingSpawnUntil=0;
    }
    bool RailClear(int rail,Unit t){
        var port=ports[rail];var dir=port.forward;
        if(side*owner.transform.InverseTransformDirection(dir).x<-.001f)return false;
        var toward=Vector3.ClampMagnitude(t.transform.position-port.position,200f);
        var end=port.position+dir*toward.magnitude;
        // Test the launch axis and both edges before handing the shot to the game.
        for(int i=-1;i<=1;i++){
            var offset=port.right*(i*.24f);
            if(!DeckGunClearance.PathClear(owner.transform,obstacles,port.position+offset,end+offset))return false;
        }
        return DeckGunClearance.PathClear(owner.transform,obstacles,port.position,port.position+toward);
    }
    void Send(int cue){Receive(cue);owner.SingleRemoteFire(station.Number,cue);}
    static int Angles(Transform frame,Unit t){
        var v=frame.InverseTransformDirection(t.transform.position-frame.position);
        int h=Mathf.RoundToInt(Mathf.Repeat(Mathf.Atan2(v.x,v.z)*Mathf.Rad2Deg,360f))%360;
        int e=Mathf.RoundToInt(Mathf.Clamp(Mathf.Atan2(v.y,new Vector2(v.x,v.z).magnitude)*Mathf.Rad2Deg,-90,90));
        return h*181+e+90;
    }
    void Bearing(Unit target,bool force){
        int packed=Angles(tracker.head.parent,target);
        // Use the fixed pedestal frame for bearing; its origin is just below the antenna.
        if(force || (Time.time>=nextBearing && packed!=previousBearing)){
            Send(-10000-packed);previousBearing=packed;nextBearing=Time.time+.15f;
        }
        int aim=Angles(rim,target);
        if(force || aim!=lastAim && Time.time>=nextAim){
            Send(-100000-aim);lastAim=aim;nextAim=Time.time+.15f;
        }
    }
    int lastAim=-1;float nextAim;
    internal bool Request(Unit t){
        if(Busy || !owner || !owner.LocalSim || !owner.IsServer || launcher.ammo<=0 || !Accepts(t))return false;
        if(mask!=3 && lastInPair==t)return false;
        lastActivity=Time.time;pending=t;shotAt=Time.time+(phase==Position.Stowed?Aimed:.30f);
        if(phase==Position.Stowed)Send(-320-mask);
        Bearing(t,true);return true;
    }
    internal static bool IsCue(int cue){
        return (cue<=-200000 && cue> -200000-20*2048) || cue==-300 || cue==-301 || (cue>=-323 && cue<=-321) || cue==-330 || cue==-331 ||
            (cue<=-340 && cue>=-343) || (cue<=-10000 && cue> -10000-360*181) || (cue<=-100000 && cue> -100000-360*181);
    }
    internal void Receive(int cue){
        if(!bound)return;
        if(cue<=-200000){
            int packed=-200000-cue;if(packed>=20*2048)return;
            var position=(Position)(packed/2048/4);int load=packed/2048%4;
            if(phase!=position || position==Position.Rising || position==Position.Lowering)
                phaseStart=Time.time-(packed%2048)*.1f;
            phase=position;SetLoad(load);needsReload=load==0;
            Pose(position==Position.OnDeck?Aimed:position==Position.Rising?Time.time-phaseStart:
                 position==Position.Lowering?Aimed-(Time.time-phaseStart):0);
            return;
        }
        if(cue<=-10000){
            bool aim=cue<=-100000;int v=(aim?-100000:-10000)-cue;if(v<0 || v>=360*181)return;
            if(aim){heading=Mathf.DeltaAngle(0,v/181);pitch=Mathf.Clamp(v%181-90,5,85);}
            else{radarHeading=v/181;radarPitch=v%181-90;hasBearing=true;}
        }else if(cue==-300 || cue==-301){
            SetLoad(mask & ~(1<<(-300-cue)));
        }else if(cue>=-323 && cue<=-321){
            SetLoad(-320-cue);phase=Position.Rising;phaseStart=Time.time;
        }else if(cue==-330 || cue==-331){
            needsReload=cue==-331;phase=Position.Lowering;phaseStart=Time.time;
        }else if(cue>=-343 && cue<=-340){
            SetLoad(-340-cue);phase=Position.Stowed;needsReload=false;
        }
    }
    static float Fraction(float t,float lo,float hi){return Mathf.SmoothStep(0,1,Mathf.InverseLerp(lo,hi,t));}
    void Pose(float t){
        float open=Fraction(t,0,Doors),high=Fraction(t,Doors,Raised),aim=Fraction(t,Raised,Aimed);
        coverA.localPosition=initialA+Vector3.back*(1.71f*open);coverB.localPosition=initialB+Vector3.forward*(1.71f*open);
        lift.localPosition=initialLift+Vector3.up*(3.92f*high);
        cradle.localRotation=initialCradle*Quaternion.AngleAxis(heading*aim,Vector3.up)*Quaternion.AngleAxis((90-pitch)*aim,Vector3.right);
    }
    void Update(){
        if(!bound)return;
        float now=Time.time;bool host=owner.IsServer && owner.LocalSim;
        if(host){
            // A joining replica can miss the original door/shot cues. Refresh the small presentation snapshot.
            if(now>=nextSnapshot && station!=null){
                nextSnapshot=now+3f;
                int ageTicks=Mathf.RoundToInt(Mathf.Clamp((now-phaseStart)*10,0,2047));
                owner.SingleRemoteFire(station.Number,-200000-((int)phase*4+mask)*2048-ageTicks);
                if(hasBearing && (phase!=Position.Stowed || assigned)){
                    if(previousBearing>=0)owner.SingleRemoteFire(station.Number,-10000-previousBearing);
                    if(lastAim>=0)owner.SingleRemoteFire(station.Number,-100000-lastAim);
                }
            }
            if(pending && !CanTrack(pending))pending=null;
            Unit focus=pending?pending:GuidedTarget();
            if(focus && Operable()){lastActivity=now;Bearing(focus,false);}
        }
        if(hasBearing && tracker && tracker.Online())tracker.Point(radarHeading,radarPitch);
        float age=now-phaseStart;
        switch(phase){
            case Position.Rising:
                Pose(age);if(age<Aimed)return;phase=Position.OnDeck;break;
            case Position.Lowering:
                Pose(Aimed-age);if(age<Aimed)return;
                phase=needsReload?Position.Reloading:Position.Stowed;phaseStart+=Aimed;
                if(phase!=Position.Reloading)return;
                goto case Position.Reloading;
            case Position.Reloading:
                if(host && now-phaseStart>=Reload)Send(-340-(launcher.ammo>=2?3:launcher.ammo==1?1:0));
                return;
            case Position.OnDeck:Pose(Aimed);break;
            default:return;
        }
        if(!host)return;
        if(pending && now>=shotAt && mask!=0 && launcher.ammo>0){
            int rail=(mask&1)!=0?0:1;int before=launcher.ammo;
            if(!RailClear(rail,pending)){pending=null;return;}
            Unit target=pending;
            Fields.Set(launcher,"currentCell",rail);
            committing=true;
            try{launcher.Fire(owner,pending,owner.rb?owner.rb.linearVelocity:Vector3.zero,station,default(GlobalPosition));}
            finally{committing=false;}
            pending=null;
            if(launcher.ammo<before){
                assigned=target;if(!inFlight)awaitingSpawnUntil=now+2f;
                lastInPair=target;Send(-300-rail);lastActivity=now;
            }
        }
        if(mask==0)Send(-331);
        else if(!pending && now-lastActivity>=Idle)Send(-330);
    }
}
}
