using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
public sealed class LaunchBank:MonoBehaviour {
    public Turret director;
    public bool surface;
    public MissileLauncher launcher;
    public Transform[] ports,front,back,loaded;
    public ShipPart[] sections;
    [NonSerialized] internal WeaponStation station;
    [NonSerialized] internal int[] left;
    [NonSerialized] internal int selected=-1,cursor;
    [NonSerialized] internal Unit pending;
    [NonSerialized] internal float readyAt,nextDecision;
    private Quaternion[] baseFront,baseBack;
    private bool sideDoors,moskit;
    internal bool committing;
    private float[] opened;
    private bool reportedFirstShot;
    private readonly List<int> sequence=new List<int>(8);
    private readonly float[] openedAt=new float[8];
    private int openingIndex,firingIndex;
    private float nextOpening;
    private const float salvoSpacing=.65f;
    internal float Duration {get{return surface?NavalAudio.Hatch.Duration:1.05f;}}
    private static bool Intact(Transform[] items,int count){
        return items!=null && items.Length==count && Array.TrueForAll(items,t=>t);
    }
    internal static int Count(bool orlan,bool surface){
        return orlan?(surface?20:12):(surface?16:8);
    }
    private void RestoreGeometry(Ship owner){
        bool orlan=LiveLoadout.IsOrlan(owner);
        sideDoors=orlan && surface;
        moskit=surface && LiveLoadout.IsSarych(owner);
        int count=moskit?SarychController.Tubes:Count(orlan,surface);
        int rears=surface && !orlan && !moskit?count:0;
        if(rears==0)back=new Transform[0];
        if(Intact(ports,count) && Intact(front,count) && (!surface || (Intact(back,rears) && Intact(loaded,count)))
            && sections!=null && sections.Length==count && Array.TrueForAll(sections,p=>p))return;
        var art=owner.GetComponentsInChildren<Transform>(true).ToLookup(t=>t.name);
        Func<string,Transform[]> find=prefix=>Enumerable.Range(0,count).Select(i=>art[prefix+i].FirstOrDefault()).ToArray();
        ports=find(moskit?"Moskit port ":surface?(orlan?"Granit port ":"Bazalt port "):"Fort port ");
        front=find(moskit?"M hatch ":surface?(orlan?"G hatch ":"B hatch "):"F hatch ");
        back=rears>0?find("B rear "):new Transform[0];loaded=surface?find(moskit?"Moskit display ":"Load "):new Transform[0];
        if(!Intact(ports,count) || !Intact(front,count) || (surface && (!Intact(back,rears) || !Intact(loaded,count))))
            throw new InvalidOperationException(name+" has incomplete port or hatch geometry");
        sections=front.Select(t=>t.GetComponentInParent<ShipPart>()).ToArray();
        Fields.Set(launcher,"launchTransforms",ports);
    }
    internal void Initialize(Ship owner){
        if(!director)director=GetComponent<Turret>();
        if(!launcher)launcher=GetComponent<MissileLauncher>();
        var slots=director?director.GetWeaponStations():null;
        if(!launcher || slots==null || slots.Length==0 || slots[0]==null)
            throw new InvalidOperationException(name+" has no native launcher station");
        station=slots[0];
        NativeStation.Bind(owner,station,launcher,director);
        if(left==null){
            RestoreGeometry(owner);
            left=Enumerable.Repeat(surface?1:8,ports.Length).ToArray();
            selected=-1;
            opened=Enumerable.Repeat(float.NegativeInfinity,ports.Length).ToArray();
            baseFront=front.Select(t=>t.localRotation).ToArray();
            baseBack=back.Select(t=>t.localRotation).ToArray();
            int capacity=ports.Length*(surface?1:8);
            int used=capacity-Math.Max(0,Math.Min(launcher.ammo,capacity));
            for(int j=0;j<used;j++){
                left[cursor]--;EmptyTube(cursor);cursor=(cursor+1)%left.Length;
            }
        }
    }
    internal bool PortLive(int i){
        return ports[i] && front[i] && front[i].gameObject.activeInHierarchy && sections[i] && !sections[i].IsDetached()
            && (partsOwner(i)==launcher.attachedUnit);
    }
    private Unit partsOwner(int i){
        var owner=sections[i].parentUnit;
        return owner?owner:ports[i].GetComponentInParent<Ship>();
    }
    internal bool Begin(Unit target,float now,int quantity=1){
        if(!target || launcher.ammo<=0 || selected>=0 || now<readyAt || quantity<=0)return false;
        sequence.Clear();openingIndex=firingIndex=0;
        int limit=Math.Min(Math.Min(quantity,launcher.ammo),surface?8:1);
        for(int j=0;j<left.Length && sequence.Count<limit;j++){
            int i=(cursor+j)%left.Length;
            if(left[i]>0 && PortLive(i))sequence.Add(i);
        }
        if(sequence.Count==0)return false;
        selected=sequence[0];pending=target;OpenNext(now);
        return true;
    }
    private void OpenNext(float now){
        int i=sequence[openingIndex];openedAt[openingIndex++]=now;
        nextOpening=now+salvoSpacing;Cue(i,now);
        launcher.attachedUnit.SingleRemoteFire(station.Number,-100-i);
    }
    internal void Advance(Ship owner,bool valid,float now){
        if(selected<0)return;
        if(!valid && openingIndex<sequence.Count)sequence.RemoveRange(openingIndex,sequence.Count-openingIndex);
        if(valid && openingIndex<sequence.Count && now>=nextOpening)OpenNext(now);
        Finish(owner,valid,now);
    }
    internal void Cue(int i,float now){if(opened==null || i<0 || i>=opened.Length)return;
        opened[i]=now;if(surface)NavalAudio.Hatch.Play(front[i]);}
    internal void EmptyTube(int i){
        if(surface && loaded!=null && i>=0 && i<loaded.Length && loaded[i])loaded[i].gameObject.SetActive(false);
    }
    private Quaternion FrontPose(int i,float progress){
        if(!surface)return Quaternion.AngleAxis(102f*progress,Vector3.forward);
        if(moskit)return Quaternion.AngleAxis((i%4<2?-105f:105f)*progress,Vector3.right);
        if(sideDoors)return Quaternion.AngleAxis((i%4<2?90f:-90f)*progress,Vector3.forward);
        return Quaternion.AngleAxis(-108f*progress,Vector3.right);
    }
    // Hold just this lid open while its moving mesh still overlaps the liner.
    // The animation clock is independent of the existing sequence and ammo.
    internal void ShowOpen(int i,float now){
        if(!surface || opened==null || i<0 || i>=opened.Length)return;
        opened[i]=now-Duration;
        if(front[i])front[i].localRotation=baseFront[i]*FrontPose(i,1f);
        if(i<back.Length && back[i])back[i].localRotation=baseBack[i]*Quaternion.AngleAxis(108f,Vector3.right);
        EmptyTube(i);
    }
    internal void Animate(float now){
        if(opened==null)return;
        for(int i=0;i<opened.Length;i++){
            float age=now-opened[i];if(float.IsPositiveInfinity(age))continue;
            float hold=Duration+.42f;
            if(selected>=0 && age>Duration)
                for(int j=firingIndex;j<openingIndex;j++)if(sequence[j]==i){age=Duration;break;}
            float f=age<Duration?Mathf.Clamp01(age/Duration):1f-Mathf.Clamp01((age-hold)/.85f);
            f=f*f*(3f-2f*f);
            if(front[i])front[i].localRotation=baseFront[i]*FrontPose(i,f);
            if(surface && i<back.Length && back[i])back[i].localRotation=baseBack[i]*Quaternion.AngleAxis(108f*f,Vector3.right);
            if(age>=hold+.85f)opened[i]=float.NegativeInfinity;
        }
    }
    internal void Finish(Ship owner,bool valid,float now){
        int i=selected;
        if(i<0 || firingIndex>=openingIndex || now<openedAt[firingIndex]+Duration)return;
        opened[i]=now-Duration;
        if(valid && PortLive(i) && launcher.ammo>0){
            int before=launcher.ammo;
            Fields.Set(launcher,"currentCell",i);
            committing=true;
            try{launcher.Fire(owner,pending,owner.rb?owner.rb.linearVelocity:Vector3.zero,station,default(GlobalPosition));}
            finally{committing=false;}
            if(launcher.ammo<before){
                if(!reportedFirstShot){
                    reportedFirstShot=true;
                    Plugin.Log.LogInfo((moskit?"Sarych":LiveLoadout.IsOrlan(owner)?"Orlan":"Atlant")+" fired | "+launcher.info.shortName+" | port="+(i+1)+" | ammo="+launcher.ammo);
                }
                left[i]--;cursor=(i+1)%left.Length;
                if(surface)EmptyTube(i);else NavalAudio.Fort.Play(front[i]);
                owner.SingleRemoteFire(station.Number,-200-i);
            }
        }
        firingIndex++;
        if(firingIndex<sequence.Count){selected=sequence[firingIndex];return;}
        selected=-1;pending=null;readyAt=now+(surface?.3f:.28f);
    }
}
public sealed class Cruiser:MonoBehaviour {
    public Ship ship;
    public Radar volna,volna2;
    public Transform dome,dome2,fore,aft;
    public Transform[] screws;
    private float screwAngle;
    internal string Title{get{return LiveLoadout.IsOrlan(ship)?"Orlan":"Atlant";}}
    public LaunchBank bow,stern;
    public Turret[] gunMounts;
    public OsaMount[] osaMounts;
    internal void RequestOsa(OsaMount mount,Unit t){
        if(osaMounts==null || !t || osaMounts.Any(m=>m && m!=mount && m.Pending==t))return;
        mount.Request(t);
    }
    private bool initialized;
    private int lastReportedCount=-1;
    internal bool hostSetup,loggedFortContact;
    internal bool ReadyForDisplay(){
        if(!initialized || !ship || !bow || !stern || bow.station==null || stern.station==null || gunMounts==null ||
            ship.weaponStations.Count<2+gunMounts.Length || ship.weaponStations[0]!=bow.station || ship.weaponStations[1]!=stern.station)return false;
        for(int i=0;i<gunMounts.Length;i++){
            var slots=gunMounts[i]?gunMounts[i].GetWeaponStations():null;
            if(slots==null || slots.Length==0 || ship.weaponStations[i+2]!=slots[0])return false;
        }
        if(osaMounts==null || ship.weaponStations.Count<2+gunMounts.Length+osaMounts.Length)return false;
        for(int j=0;j<osaMounts.Length;j++)
            if(!osaMounts[j] || osaMounts[j].station!=ship.weaponStations[2+gunMounts.Length+j])return false;
        int ownStations=2+gunMounts.Length+osaMounts.Length;
        for(int i=0;i<ship.weaponStations.Count;i++){
            var entry=ship.weaponStations[i];
            if(entry==null || entry.WeaponInfo==null || entry.Weapons==null || entry.Weapons.Count==0 || !entry.Weapons[0])return false;
            if(i<ownStations && entry.OwnerUnit!=ship)return false;
        }
        return true;
    }
    internal void LogLoadout(){
        int n=ship.weaponStations.Count;
        if(n==lastReportedCount)return;lastReportedCount=n;
        Plugin.Log.LogInfo(Title+" live loadout | stations="+n+" | host="+ship.IsServer+" | localSim="+ship.LocalSim+
            " | HQ="+(ship.NetworkHQ?ship.NetworkHQ.name:"none")+" | "+string.Join(", ",ship.weaponStations
                .Where(s=>s!=null && s.WeaponInfo!=null).Select(s=>s.WeaponInfo.shortName+"="+s.Ammo).ToArray()));
    }
    private readonly List<TrackingInfo> sharedTracks=new List<TrackingInfo>();
    private readonly Dictionary<Unit,Missile> air=new Dictionary<Unit,Missile>();
    private readonly Dictionary<Unit,Missile> secondary=new Dictionary<Unit,Missile>();
    private readonly SurfaceSalvos surface=new SurfaceSalvos();
    private readonly Dictionary<Unit,float> seen=new Dictionary<Unit,float>();
    private readonly List<Unit> dead=new List<Unit>();
    private Quaternion restDome,restDome2,restFore,restAft;
    private float nextScan;
    private List<Missile> guided,guided2;
    public float modelWaterline;
    private bool subscribed,subscribed2;
    private void Awake(){
        if(!ship)ship=GetComponent<Ship>();
        if(!ship)return;
        ship.onInitialize+=Initialize;
        Initialize();
    }
    private void Start(){Initialize();}
    internal void Initialize(){
        if(!ship)return;
        if(!bow || !stern){
            foreach(var bank in ship.GetComponentsInChildren<LaunchBank>(true)){
                if(bank.surface)bow=bank;else stern=bank;
            }
        }
        if(!bow || !stern)return;
        // A station must be available to UnitDebug even if the ship was
        // activated after the native onInitialize notification.
        try{
            if(!initialized){
                if(dome)restDome=dome.localRotation;
                if(dome2)restDome2=dome2.localRotation;
                if(fore)restFore=fore.localRotation;
                if(aft)restAft=aft.localRotation;
            }
            bow.Initialize(ship);stern.Initialize(ship);
            if(osaMounts==null || osaMounts.Length==0)osaMounts=ship.GetComponentsInChildren<OsaMount>(true).OrderBy(m=>m.name).ToArray();
            foreach(var mount in osaMounts)mount.Bind(ship);
            if(volna && !subscribed){
                ship.radar=volna;
                volna.onDetectTarget+=Detected;
                subscribed=true;
            }
            if(volna2 && !subscribed2){
                volna2.onDetectTarget+=Detected;
                subscribed2=true;
            }
            // A child Radar allocates its list in Awake. Refresh on Start even
            // when the parent initialized first and the callbacks are bound.
            if(volna)guided=Fields.Get<List<Missile>>(volna,"guidedMissiles");
            if(volna2)guided2=Fields.Get<List<Missile>>(volna2,"guidedMissiles");
            initialized=true;
        }catch(Exception ex){Plugin.Log.LogError(Title+" station initialization: "+ex);}
    }
    private void OnDestroy(){
        if(ship)ship.onInitialize-=Initialize;
        if(volna && subscribed)volna.onDetectTarget-=Detected;
        if(volna2 && subscribed2)volna2.onDetectTarget-=Detected;
    }
    private void Detected(Unit t){
        if(t && ship && ship.IsServer && (t is Aircraft || t is Missile || t is Ship))seen[t]=Time.time;
    }
    internal void Received(byte number,int cell,bool empty){
        if(!initialized || ship.LocalSim)return;
        var bank=number==bow.station.Number?bow:number==stern.station.Number?stern:null;
        if(bank!=null){if(cell<0 || cell>=bank.ports.Length)return;if(!empty)bank.Cue(cell,Time.time);else if(bank.surface)bank.EmptyTube(cell);else NavalAudio.Fort.Play(bank.front[cell]);}
    }
    internal void Spawned(Missile round,Unit target){
        if(!round)return;
        var pose=round.GetComponent<BazaltDisplay>();
        if(pose)pose.Attach(bow);
        if(!target)return;
        if(round.definition.jsonKey==Catalog.Fort){
            if(air.ContainsKey(target) || secondary.ContainsKey(target))return;
            Radar source=ChooseSource(target);
            if(source)(source==volna2?secondary:air)[target]=round;
        }else if(round.definition.jsonKey==Catalog.Bazalt || round.definition.jsonKey==Catalog.Granit)surface.Add(target,round);
        else if(round.definition.jsonKey==Catalog.Osa && osaMounts!=null){
            foreach(var mount in osaMounts)if(mount && mount.Pending==target){mount.Track(round,target);break;}
        }
    }
    private void Prune(Dictionary<Unit,Missile> book){
        dead.Clear();
        foreach(var p in book){
            if(!Hostile(p.Key) || !p.Value || p.Value.disabled || !p.Value.gameObject.activeInHierarchy ||
                (p.Value.timeSinceSpawn>2f && p.Value.targetID.IsValid && p.Value.targetID!=p.Key.persistentID))dead.Add(p.Key);
        }
        foreach(var t in dead)book.Remove(t);
    }
    private bool Hostile(Unit t){return t && !t.disabled && t.NetworkHQ && ship.NetworkHQ && t.NetworkHQ!=ship.NetworkHQ;}
    private bool Online(Radar radar,Transform display){
        if(!radar || !radar.activated || !radar.IsOperational() || radar.IsJammed() || !display || !display.gameObject.activeInHierarchy)return false;
        var section=display.GetComponentInParent<ShipPart>();
        return section && section.parentUnit ? section.parentUnit==ship && !section.IsDetached() : display.GetComponentInParent<Ship>()==ship;
    }
    private const int PerDome=6;
    private Radar ChooseSource(Unit item){
        bool first=air.Count<PerDome && Online(volna,dome);
        bool second=volna2 && secondary.Count<PerDome && Online(volna2,dome2);
        if(item is Missile){
            first=first && FortContact.Published(volna,item);
            second=second && FortContact.Published(volna2,item);
        }
        if(second && (!first || secondary.Count<air.Count))return volna2;
        return first?volna:null;
    }
    // Native initialization can run before or after Spawner's postfix. The two
    // calls for the same object must both see its assigned game component.
    internal Radar SourceFor(Missile round){
        if(!volna2)return volna;
        if(secondary.ContainsValue(round))return volna2;
        if(air.ContainsValue(round))return volna;
        if(stern && stern.pending)return ChooseSource(stern.pending) ?? volna;
        return volna;
    }
    private bool Allowed(LaunchBank bank,Unit t){
        if(!Hostile(t))return false;
        float range=(t.transform.position-ship.transform.position).sqrMagnitude;
        float timestamp;
        bool localContact=seen.TryGetValue(t,out timestamp) && Time.time-timestamp<=contactMemory;
        if(bank.surface)return t is Ship && surface.Available(t) &&
            NavalRanges.InBand(LiveLoadout.IsOrlan(ship)?Catalog.Granit:Catalog.Bazalt,range,Catalog.Range) &&
            (localContact || ship.NetworkHQ.IsTargetPositionAccurate(t,100f));
        if((!(t is Aircraft) && !(t is Missile)) || air.ContainsKey(t) || secondary.ContainsKey(t) || !ChooseSource(t))return false;
        var req=bank.launcher.info.targetRequirements;
        var alt=t.transform.position.y-Datum.LocalSeaY;
        return (localContact || ship.NetworkHQ.IsTargetPositionAccurate(t,100f)) && range>=req.minRange*req.minRange && range<=req.maxRange*req.maxRange &&
            alt>=req.minAltitude && (req.maxAltitude<=0f || alt<=req.maxAltitude);
    }
    private const float contactMemory=6f;
    private void Update(){
        if(!initialized)return;
        float now=Time.time;
        bow.Animate(now);stern.Animate(now);
        if(ship.disabled)return;
        if(!GameManager.IsHeadless){
            if(screws!=null && ship.rb){
                screwAngle=Mathf.Repeat(screwAngle+Vector3.Dot(ship.rb.linearVelocity,ship.transform.forward)*Time.deltaTime*32f,360f);
                for(int i=0;i<screws.Length;i++)if(screws[i] && screws[i].IsChildOf(ship.transform))
                    screws[i].localRotation=Quaternion.AngleAxis(i==0?screwAngle:-screwAngle,Vector3.forward);
            }
            if(fore)fore.localRotation=restFore*Quaternion.AngleAxis(now*32f,Vector3.up);
            if(aft)aft.localRotation=restAft*Quaternion.AngleAxis(now*18f,Vector3.up);
        }
        if(!ship.IsServer || !ship.LocalSim || !ship.NetworkHQ)return;
        if(now>=nextScan){
            nextScan=now+.25f;Prune(air);Prune(secondary);surface.Prune(now,Hostile);
            if(Online(volna,dome) && volna.detectedTargets!=null)
                foreach(var t in volna.detectedTargets)Detected(t);
            if(Online(volna2,dome2) && volna2.detectedTargets!=null)
                foreach(var t in volna2.detectedTargets)Detected(t);
            dead.Clear();foreach(var p in seen)if(!Hostile(p.Key) || now-p.Value>contactMemory)dead.Add(p.Key);
            foreach(var t in dead)seen.Remove(t);
            ship.NetworkHQ.GetTargetsWithinRange(sharedTracks,transform,Catalog.Range,false);
            foreach(var mount in osaMounts){
                if(mount.Busy || mount.launcher.ammo<=0)continue;
                foreach(var track in sharedTracks){
                    Unit t;if(!track.TryGetUnit(out t))continue;
                    RequestOsa(mount,t);if(mount.Busy)break;
                }
            }
            if(stern.selected<0 && stern.launcher.ammo>0 && now>=stern.readyAt && (air.Count<PerDome || (volna2 && secondary.Count<PerDome))){
                Unit best=null;float bestRange=float.PositiveInfinity;
                foreach(var t in seen.Keys){if(!Allowed(stern,t))continue;float r=(t.transform.position-transform.position).sqrMagnitude;if(r<bestRange){best=t;bestRange=r;}}
                foreach(var track in sharedTracks){
                    Unit t;if(!track.TryGetUnit(out t) || !Allowed(stern,t))continue;
                    float r=(t.transform.position-transform.position).sqrMagnitude;if(r<bestRange){best=t;bestRange=r;}
                }
                stern.Begin(best,now);
            }
            if(bow.selected<0 && bow.launcher.ammo>0 && now>=bow.readyAt && now>=bow.nextDecision){
                bow.nextDecision=now+1;
                Unit best=null;float bestRange=float.PositiveInfinity;
                foreach(var t in seen.Keys){if(!Allowed(bow,t))continue;float r=(t.transform.position-transform.position).sqrMagnitude;if(r<bestRange){best=t;bestRange=r;}}
                foreach(var track in sharedTracks){
                    Unit t;if(!track.TryGetUnit(out t) || !Allowed(bow,t))continue;
                    float r=(t.transform.position-transform.position).sqrMagnitude;if(r<bestRange){best=t;bestRange=r;}
                }
                if(best)bow.Begin(best,now,surface.Remaining(best));
            }
        }
        CompleteIfDue(bow,now);CompleteIfDue(stern,now);
    }
    internal void NativeRequest(LaunchBank bank,Unit target){
        if(!initialized || !ship.IsServer || !ship.LocalSim || ship.disabled)return;
        if(Allowed(bank,target))bank.Begin(target,Time.time,bank.surface?surface.Remaining(target):1);
    }
    private void CompleteIfDue(LaunchBank bank,float now){
        if(bank.selected>=0)bank.Advance(ship,Allowed(bank,bank.pending),now);
    }
    private void LateUpdate(){
        if(!initialized || GameManager.IsHeadless || ship.disabled)return;
        var pending=stern.pending?ChooseSource(stern.pending):null;
        AnimateDome(volna,dome,restDome,guided,pending==volna?stern.pending:null);
        if(volna2)AnimateDome(volna2,dome2,restDome2,guided2,pending==volna2?stern.pending:null);
    }
    private void AnimateDome(Radar radar,Transform display,Quaternion rest,List<Missile> guided,Unit focus){
        if(!focus && guided!=null){
            foreach(var m in guided)
                if(m && !m.disabled && m.targetID.IsValid && UnitRegistry.TryGetUnit(m.targetID,out focus) && focus)break;
        }
        if(focus && Online(radar,display)){
            Vector3 local=ship.transform.InverseTransformDirection(focus.transform.position-display.position);
            float yaw=Mathf.Atan2(local.x,local.z)*Mathf.Rad2Deg;
            display.localRotation=Quaternion.RotateTowards(display.localRotation,rest*Quaternion.AngleAxis(yaw+180f,Vector3.up),55*Time.deltaTime);
        }
    }
}
[HarmonyPatch(typeof(Spawner),"SpawnMissile",new[]{typeof(MissileDefinition),typeof(Vector3),typeof(Quaternion),typeof(Vector3),typeof(Unit),typeof(Unit)})]
internal static class MissileCreated {
    static void Postfix(Missile __result,Unit __4,Unit __5){
        if(LiveLoadout.IsSarych(__5)){
            var destroyer=__5.GetComponent<SarychController>();
            if(destroyer)destroyer.Created(__result,__4);
            return;
        }
        if(LiveLoadout.UsesTicoController(__5)){
            var tico=__5.GetComponent<Ticonderoga>();
            if(tico)tico.Created(__result,__4);
            return;
        }
        if(!LiveLoadout.IsCruiser(__5))return;
        var cruiser=__5.GetComponent<Cruiser>();if(cruiser)cruiser.Spawned(__result,__4);
    }
}
[HarmonyPatch]
internal static class RemoteDoorCue {
    static MethodBase TargetMethod(){return AccessTools.GetDeclaredMethods(typeof(Unit)).Single(m=>m.Name.StartsWith("UserCode_RpcSingleRemoteFire_",StringComparison.Ordinal));}
    static bool Prefix(Unit __instance,byte __0,int __1){
        if(LiveLoadout.IsKidd(__instance) && KiddVisual.IsCue(__1)){
            var kidd=__instance.GetComponent<Ticonderoga>();
            if(kidd && !__instance.LocalSim)kidd.ReceiveKidd(__0,__1);
            return false;
        }
        if(LiveLoadout.IsSarych(__instance) && SarychController.IsCue(__1)){
            if(!__instance.LocalSim){
                var destroyer=__instance.GetComponent<SarychController>();
                if(destroyer)destroyer.Remote(__0,__1);
            }
            return false;
        }
        if(!LiveLoadout.IsCruiser(__instance))return true;
        int n=LaunchBank.Count(LiveLoadout.IsOrlan(__instance),true);
        bool opening=__1<=-100 && __1> -100-n,empty=__1<=-200 && __1> -200-n;
        bool osa=OsaMount.IsCue(__1);
        if(osa){
            if(!__instance.LocalSim){
                var ship=__instance as Ship;
                if(ship){LiveLoadout.Ensure(ship,false);var controller=ship.GetComponent<Cruiser>();
                    if(controller && controller.osaMounts!=null)foreach(var m in controller.osaMounts)if(m && m.station!=null && m.station.Number==__0)m.Receive(__1);}
            }
            return false;
        }
        if(!opening && !empty)return true;
        var vessel=__instance as Ship;if(vessel && !vessel.LocalSim)LiveLoadout.Ensure(vessel,false);
        var c=__instance.GetComponent<Cruiser>();if(c)c.Received(__0,(empty?-200:-100)-__1,empty);return false;
    }
}
}
