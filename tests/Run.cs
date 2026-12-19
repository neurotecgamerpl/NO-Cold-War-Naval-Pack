using System;
using System.Linq;
using System.Reflection;
using ColdWarNaval;
using UnityEngine;
partial class Run {
 static void Check(bool ok,string s){if(!ok)throw new Exception(s);}
 static void Call(Cruiser c,string m){typeof(Cruiser).GetMethod(m,BindingFlags.Instance|BindingFlags.NonPublic).Invoke(c,null);}
 static Transform Tr(Ship s){return new Transform{owner=s};}
 static Turret Mount(Ship s,Weapon w,string name){
  var native=new WeaponStation(s,false,false,false,false){Ammo=w.ammo,FullAmmo=w.ammo,WeaponInfo=w.info};
  native.Weapons.Add(w);
  var turret=new Turret{name=name,owner=s,slots=new[]{native}};var marker=turret.gameObject.AddComponent<NativeMount>();marker.weapon=w;marker.owner=s;marker.capacity=w.ammo;
  s.gameObject.children.Add(turret);
  return turret;
 }
 static LaunchBank Bank(Ship s,bool surface){
 bool orlan=LiveLoadout.IsOrlan(s);
 int n=LaunchBank.Count(orlan,surface);
 var b=new LaunchBank{surface=surface,launcher=new MissileLauncher{ammo=n*(surface?1:8),key=surface?(orlan?Catalog.Granit:Catalog.Bazalt):Catalog.Fort,info=new Info{targetRequirements=new Req{minRange=1,maxRange=50000,maxAltitude=10000}}},loaded=surface?Enumerable.Range(0,n).Select(i=>Tr(s)).ToArray():new Transform[0],ports=Enumerable.Range(0,n).Select(i=>Tr(s)).ToArray(),front=Enumerable.Range(0,n).Select(i=>Tr(s)).ToArray(),back=Enumerable.Range(0,surface && !orlan?n:0).Select(i=>Tr(s)).ToArray(),sections=Enumerable.Range(0,n).Select(i=>new ShipPart{parentUnit=s}).ToArray()};
 b.director=Mount(s,b.launcher,surface?"P-500 canisters":"S-300F Fort");b.name=b.director.name;
 b.launcher.gameObject.children.Add(b);b.launcher.info.shortName=surface?(orlan?"P-700":"P-500"):"5V55R";
 s.gameObject.children.Add(b);return b;
 }
 static void Step(Cruiser c,float t){Time.time=t;Call(c,"Update");}
 static OsaMount Osa(Ship s,int i){
  var m=new OsaMount{owner=s,tracker=new OsaDirector(),rim=Tr(s),lift=Tr(s),coverA=Tr(s),coverB=Tr(s),cradle=Tr(s),rounds=new[]{Tr(s),Tr(s)},compartment=new ShipPart{parentUnit=s}};
  m.side=i==0?-1:1;m.ports=new[]{Tr(s),Tr(s)};m.obstacles=new MeshFilter[0];
  m.launcher=new MissileLauncher{key=Catalog.Osa,ammo=20,info=new Info{shortName="9M33M",targetRequirements=new Req{maxRange=10000}}};
  m.director=Mount(s,m.launcher,"Osa-M "+i);m.name=m.director.name;m.launcher.gameObject.children.Add(m);s.gameObject.children.Add(m);return m;
 }
 static void TickOsa(OsaMount m,float t){
  Time.time=t;typeof(OsaMount).GetMethod("Update",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(m,null);
 }
 static void CheckSalvo(Ship s,FactionHQ enemy,ShipType type,int expected){
  var t=new Ship{NetworkHQ=enemy,definition=new ShipDefinition{shipType=type}};
  var waves=new SurfaceSalvos();var bank=Bank(s,true);bank.Initialize(s);
  bank.launcher.record=(round,target)=>waves.Add(target,round);
  float duration=bank.Duration;int starts=s.cues.Count;
  Check(waves.Remaining(t)==expected && bank.Begin(t,0,waves.Remaining(t)),"class size");
  for(int j=0;j<=1150;j++){Time.time=j*.01f;bank.Animate(Time.time);bank.Advance(s,true,Time.time);
    if(Time.time<duration)Check(bank.launcher.ammo==16,"salvo before audio finishes");}
  Check(s.cues.Skip(starts).Count(n=>n<=-100 && n>=-115)==expected,"one opening per salvo port");
  Check(bank.launcher.ammo==16-expected && !waves.Available(t),"exact ship class salvo");
  foreach(var missile in bank.launcher.rounds)missile.disabled=true;
  waves.Prune(12f,u=>true);Check(!waves.Available(t),"no instant repeat");
  waves.Prune(100f,u=>true);Check(waves.Available(t),"re-engagement");
 }
 static void Main(){
 ReleaseTests.Run();
 Test956();
 DisplayTests.Run();
 TicoTests.Run();
 KiddMagazineTests.Main();
 KiddIntegrationTests.Run();
 BunkerTests.Run();
 TomahawkTests.Run();
 Mk45Tests.Run();
 Cg52BalanceTests.Run();
 ContactTests.Run();
 var s=new Ship{NetworkHQ=new FactionHQ()};var enemy=new FactionHQ();
 var c=new Cruiser{ship=s,transform=s.transform,volna=new Radar(),dome=Tr(s),fore=Tr(s),aft=Tr(s),bow=Bank(s,true),stern=Bank(s,false)};
 c.bow.launcher.record=c.Spawned;c.stern.launcher.record=c.Spawned;
 var osa0=Osa(s,0);var osa1=Osa(s,1);osa1.launcher.info=osa0.launcher.info;
 Call(c,"Awake");
 s.definition.jsonKey=Catalog.Atlant;
 s.gameObject.children.Add(c);
 var heavy=new Info{shortName="AK-130"};var light=new Info{shortName="AK-630"};
 for(int i=0;i<7;i++)Mount(s,new Weapon{ammo=200,info=i==0?heavy:light},"Gun mount "+i);
 // Simulate inline data deserialized as a distinct copy from the native Turret station.
 c.bow.launcher.SetWeaponStation(new WeaponStation(s,false,false,false,false));
 c.bow.director.slots[0].Weapons.Clear();
 LiveLoadout.Ensure(s,true);
 Check(c.ReadyForDisplay() && c.bow.launcher.assignedSlot==c.bow.director.slots[0],"native slot, including seven real gun mounts");
 Check(s.weaponStations.Count==11 && s.weaponStations[0].Ammo==16 && s.weaponStations[1].Ammo==64,"freecam before network notification");
 Check(s.weaponStations.All(w=>w.WeaponInfo!=null && w.Weapons.Count==1),"native UI entries");
 foreach(var station in s.weaponStations)station.OwnerUnit=null;
 Check(!c.ReadyForDisplay(),"missing 0.35 station owners detected");
 LiveLoadout.Ensure(s,false);
 Check(s.weaponStations.Count==11 && s.weaponStations.All(w=>w.OwnerUnit==s),"all station owners rebound on live ship");
 s.Initialize();Call(c,"Start");s.Initialize();Check(s.weaponStations.Count==11,"duplicate stations");
 var foreign=Mount(s,new Weapon{ammo=4},"third-party station").slots[0];s.weaponStations.Add(foreign);
 var stale=new WeaponStation(s,false,false,false,false);stale.Weapons.Add(null);s.weaponStations.Add(stale);
 LiveLoadout.Ensure(s,false);Check(s.weaponStations.Count==12 && s.weaponStations[11]==foreign,"stale donor removed, third-party station preserved");
 s.weaponStations.Remove(foreign);
 var hq=s.NetworkHQ;s.NetworkHQ=null;
 var nativeInit=typeof(Turret).GetMethod("Turret_OnInitialize",BindingFlags.NonPublic|BindingFlags.Instance);
 nativeInit.Invoke(c.bow.director,null);Check(c.bow.director.nativeStarts==0,"server waits for faction");
 s.NetworkHQ=hq;
 // One turret gets the normal callback and the rest miss it before the mission audit.
 nativeInit.Invoke(c.bow.director,null);
 foreach(var turret in s.GetComponentsInChildren<Turret>(true)){
  AtlantTurretInitialization.Recover(turret);AtlantTurretInitialization.Recover(turret);
  nativeInit.Invoke(turret,null);Check(turret.nativeStarts==1,"one native AI initialization per mount");
 }
 var nativeRegistration=typeof(UniqueAtlantStation).GetMethod("Prefix",BindingFlags.NonPublic|BindingFlags.Static);
 foreach(var station in s.weaponStations){
  var turret=station.Turrets[0];
  station.OwnerUnit=null;station.AssignTurret(turret);station.Number=(byte)s.weaponStations.Count;
  Check(!(bool)nativeRegistration.Invoke(null,new object[]{s,station}) && station.OwnerUnit==s && station.Turrets.Count==1 && station.Number==s.weaponStations.IndexOf(station),"late native registration");
 }
 var fire=typeof(NativeLaunchRequest).GetMethod("Prefix",BindingFlags.NonPublic|BindingFlags.Static);
 Check((bool)fire.Invoke(null,new object[]{s.weaponStations[2],s,null}),"stock gun firing passes through");
 Check(s.weaponStations.Select(w=>w.WeaponInfo).Distinct().Count()==5,"four types for native freecam");
 var surf=new Ship{NetworkHQ=enemy,persistentID=new PersistentID{id=30}};
 surf.transform.position=new Vector3{z=499999f};s.NetworkHQ.known.Add(new TrackingInfo{unit=surf});
 var inbound=new Missile{NetworkHQ=enemy,persistentID=new PersistentID{id=450}};
 inbound.transform.position=new Vector3{y=45,z=12000};
 s.NetworkHQ.known.Add(new TrackingInfo{unit=inbound});
 c.NativeRequest(c.stern,inbound);
 Check(c.stern.selected<0,"Fort waits for a ship radar return on missile targets");
 c.volna.detectedTargets.Add(inbound);
 c.NativeRequest(c.stern,inbound);
 Check(c.stern.selected>=0,"Fort accepts the same missile after a local radar return");
 c.volna.detectedTargets.Remove(inbound);
 c.stern.Advance(s,false,Time.time+c.stern.Duration);
 Check(c.stern.launcher.ammo==64,"cancelled Fort request preserves its round");
 c.stern.readyAt=0;
 s.NetworkHQ.known.RemoveAll(k=>object.ReferenceEquals(k.unit,inbound));
 for(int j=0;j<7;j++){var ac=new Aircraft{NetworkHQ=enemy,persistentID=new PersistentID{id=j+1}};ac.transform.position=new Vector3{y=300,z=12000+j};c.volna.detectedTargets.Add(ac);}
 Check(!(bool)fire.Invoke(null,new object[]{s.weaponStations[0],s,surf}) && c.bow.selected==0,"native missile request schedules its hatch");
 Step(c,0);Check(c.bow.selected==0 && c.stern.selected==0,"initial selection");Step(c,1);Check(c.bow.launcher.ammo==16 && c.stern.launcher.ammo==64,"early shot");
 Step(c,1.05f);Check(c.stern.launcher.ammo==63 && Math.Abs(c.stern.front[0].localRotation.angle-102)<.01,"open Fort on shot");
 float hatch=c.bow.Duration;Check(Math.Abs(hatch-237406f/44100f)<.000001f,"clip duration");
 Step(c,hatch-.001f);Check(c.bow.launcher.ammo==16,"early P500");Step(c,hatch);Check(c.bow.launcher.ammo==15 && Math.Abs(c.bow.front[0].localRotation.angle+108)<.01,"open P500 on shot");
 for(int i=(int)(hatch/.02f)+1;i<1300;i++)Step(c,i*.02f);
 Check(c.stern.launcher.ammo==58,"six simultaneous unique targets");Check(c.stern.launcher.rounds.Select(m=>m.targetID.id).Distinct().Count()==6,"duplicate target");
 s.weaponStations.RemoveAt(0);LiveLoadout.Ensure(s,false);
 Check(s.weaponStations[0]==c.bow.station && s.weaponStations[1]==c.stern.station && c.stern.station.Number==1,"partial removal preserves station indices");
 s.weaponStations.Clear();LiveLoadout.Ensure(s,false);LiveLoadout.Ensure(s,false);
 Check(s.weaponStations.Count==11 && s.weaponStations[0].Ammo==15 && s.weaponStations[0].FullAmmo==16 && c.bow.left.Sum()==15,"station recovery without resetting ammo");
 Check(c.bow.launcher.ammo==15,"duplicate ship");Check(c.bow.front[0].localRotation.angle==0,"close hatch");Check(!c.bow.loaded[0].gameObject.activeInHierarchy && c.bow.loaded[1].gameObject.activeInHierarchy,"spent tube visual");
 c.stern.launcher.rounds[0].disabled=true;c.volna.detectedTargets[0].disabled=true;
 for(int i=1300;i<1450;i++)Step(c,i*.02f);Check(c.stern.launcher.ammo==57,"free seventh contact");
 var late=Bank(s,true);late.launcher.ammo=13;late.Initialize(s);
 Check(late.left.Sum()==13 && late.cursor==3 && !late.loaded[2].gameObject.activeInHierarchy && late.loaded[3].gameObject.activeInHierarchy,"partially spent snapshot");
 var bank=Bank(s,false);bank.Initialize(s);
 for(int i=0;i<64;i++){float t=i*4;Check(bank.Begin(surf,t),"reserve");bank.Finish(s,true,t+bank.Duration);}
 Check(bank.left.All(x=>x==0) && bank.launcher.ammo==0 && !bank.Begin(surf,400),"capacity");
 Check(bank.launcher.fired.GroupBy(x=>x).All(g=>g.Count()==8) && bank.launcher.fired.Distinct().Count()==8,"eight fixed ports");
 var side=Bank(s,true);side.Initialize(s);side.Begin(surf,0);side.Finish(s,false,side.Duration);Check(side.launcher.ammo==16 && side.left.Sum()==16,"cancel");
 side.sections[0].detached=true;side.Begin(surf,10);Check(side.selected==1,"damaged tube");side.Finish(s,true,10+side.Duration);
 var far=new Ship{NetworkHQ=enemy};far.transform.position=new Vector3{z=500001};s.NetworkHQ.known.Add(new TrackingInfo{unit=far});
 for(int i=1450;i<1650;i++)Step(c,i*.02f);Check(c.bow.launcher.ammo==15,"range");
 var client=new Ship{LocalSim=false,IsServer=false,NetworkHQ=s.NetworkHQ};
 var remote=new Cruiser{ship=client,transform=client.transform,volna=new Radar(),dome=Tr(client),fore=Tr(client),aft=Tr(client),bow=Bank(client,true),stern=Bank(client,false)};
 Call(remote,"Awake");client.Initialize();Time.time=50;remote.Received(remote.bow.station.Number,4,false);
 Step(remote,50+remote.bow.Duration+.01f);Check(remote.bow.front[4].localRotation.angle==-108 && remote.bow.launcher.ammo==16,"remote door only");
 remote.Received(remote.bow.station.Number,4,true);Check(!remote.bow.loaded[4].gameObject.activeInHierarchy,"remote empty tube");
 Check(AudioSource.plays.Contains("fort-launch.wav") && AudioSource.plays.Contains("p500-hatch.wav"),"audio assets played");
 int plays=AudioSource.plays.Count;remote.Received(remote.stern.station.Number,2,true);
 Check(AudioSource.plays.Count==plays+1 && AudioSource.plays[plays]=="fort-launch.wav","replica Fort audio");
 foreach(var spec in new[]{Tuple.Create(ShipType.PB,1),Tuple.Create(ShipType.LC,1),Tuple.Create(ShipType.FFL,2),Tuple.Create(ShipType.FFG,4),Tuple.Create(ShipType.DDG,6),Tuple.Create(ShipType.LFD,6),Tuple.Create(ShipType.LHA,8),Tuple.Create(ShipType.CV,8)})CheckSalvo(s,enemy,spec.Item1,spec.Item2);
 var ac2=new Aircraft{NetworkHQ=enemy};ac2.transform.position=new Vector3(0,100,2000);s.NetworkHQ.known.Add(new TrackingInfo{unit=ac2});
 osa0.launcher.record=c.Spawned;osa1.launcher.record=c.Spawned;
 Time.time=100;c.RequestOsa(osa0,ac2);c.RequestOsa(osa1,ac2);
 Check(osa0.Busy && !osa1.Busy,"one mount reserved");TickOsa(osa0,101.12f);
 Check(osa0.coverA.localPosition.z< -1.70f && osa0.lift.localPosition.y<.03f,"slide before lift");TickOsa(osa0,103.01f);
 Check(osa0.lift.localPosition.y>3.9f && osa0.launcher.ammo==20,"lift first");
 TickOsa(osa0,104.25f);Check(osa0.launcher.ammo==19 && !osa0.rounds[0].gameObject.activeInHierarchy,"first rail fires");
 TickOsa(osa0,109f);c.RequestOsa(osa0,ac2);c.RequestOsa(osa1,ac2);
 Check(osa0.Busy && !osa1.Busy && osa0.launcher.ammo==19,"both mounts reserve the active target");
 var next=new Aircraft{NetworkHQ=enemy};next.transform.position=new Vector3(-1500,100,0);
 s.NetworkHQ.known.Add(new TrackingInfo{unit=next});c.RequestOsa(osa0,next);
 Check(osa0.Pending==ac2,"first engagement finishes before second begins");
 osa0.launcher.rounds[0].disabled=true;
 c.RequestOsa(osa0,ac2);Check(!osa0.Busy,"spared rail cannot repeat first target after a miss");
 ac2.disabled=true;TickOsa(osa0,110f);
 Check(osa0.lift.localPosition.y>3.9f && osa0.rounds[1].gameObject.activeInHierarchy,"second round stays on deck");
 c.RequestOsa(osa1,next);Check(!osa1.Busy,"opposite side cannot launch through the ship");
 c.RequestOsa(osa0,next);TickOsa(osa0,110.32f);
 Check(osa0.launcher.ammo==18 && osa0.launcher.fired.SequenceEqual(new[]{0,1}),"fire second without another rise");
 Check(Math.Abs(osa0.tracker.bearing-270)<.01,"radar follows new bearing");
 next.disabled=true;ac2.disabled=false;
 TickOsa(osa0,114.53f);Check(Math.Abs(osa0.coverA.localPosition.z)<.001f && osa0.Busy,"below deck for reload");
 TickOsa(osa0,124.51f);Check(!osa0.rounds[0].gameObject.activeInHierarchy && !osa0.rounds[1].gameObject.activeInHierarchy && osa0.Busy,"no early reload");
 TickOsa(osa0,124.54f);Check(!osa0.Busy && osa0.rounds.All(r=>r.gameObject.activeInHierarchy) && osa0.launcher.ammo==18,"ten seconds below deck");
 c.RequestOsa(osa0,ac2);TickOsa(osa0,128.76f);Check(osa0.launcher.ammo==17,"next pair");
 osa0.launcher.rounds.Last().disabled=true;TickOsa(osa0,158.74f);Check(osa0.lift.localPosition.y>3.9f && !osa0.Busy,"open until inactivity limit");
 TickOsa(osa0,158.78f);TickOsa(osa0,163.01f);
 Check(osa0.lift.localPosition.y==0 && !osa0.Busy && !osa0.rounds[0].gameObject.activeInHierarchy && osa0.rounds[1].gameObject.activeInHierarchy,"idle retains second round");
 osa0.tracker.live=false;c.RequestOsa(osa0,ac2);Check(!osa0.Busy,"broken Osa radar prevents engagement");
 osa0.tracker.live=true;next.disabled=false;c.RequestOsa(osa0,next);TickOsa(osa0,167.3f);Check(osa0.launcher.fired.Last()==1,"resumes from partly spent pair");
 var replica=Osa(client,1);replica.Bind(client);Time.time=190;replica.Receive(-323);
 replica.Receive(-10000-(120*181+110));TickOsa(replica,194.3f);replica.Receive(-300);
 TickOsa(replica,207);Check(replica.launcher.ammo==20 && !replica.rounds[0].gameObject.activeInHierarchy && replica.lift.localPosition.y>3.9f && replica.tracker.bearing==120,"replica only animates approved events");
 replica.Receive(-330);TickOsa(replica,211.3f);Check(replica.coverA.localPosition.z==0,"replica idle stow");
 var ob=new MeshFilter{transform=new Transform{parent=s.transform},sharedMesh=new Mesh{
    vertices=new[]{new Vector3(-2,-2,4),new Vector3(3,-2,4),new Vector3(0,3,4)},triangles=new[]{0,1,2}}};
 var muzzle=new Transform{forward=Vector3.forward};
 var guard=new DeckGunClearance{ship=s,barrel=muzzle,muzzles=new[]{muzzle},hull=new[]{ob}};
 var aimed=new Unit();aimed.transform.position=new Vector3(0,0,20);
 Check(!guard.Clear(aimed),"visible superstructure in front of muzzle");
 aimed.transform.position=new Vector3(0,0,2);Check(guard.Clear(aimed),"obstruction behind target");
 ob.gameObject.SetActive(false);guard.side=-1;muzzle.forward=new Vector3(-1,0,0);
 aimed.transform.position=new Vector3(10,0,0);Check(!guard.Clear(aimed),"port cannot fire across ship to starboard");
 aimed.transform.position=new Vector3(-10,0,0);Check(guard.Clear(aimed),"clear outward port shot");
 guard.side=1;Check(!guard.Clear(aimed),"starboard cannot fire to port");
 muzzle.forward=new Vector3(1,0,0);aimed.transform.position=new Vector3(10,0,0);Check(guard.Clear(aimed),"outward starboard shot");
 // The port rail becomes obstructed during the opening animation. The opposite rail must not be used as a fallback.
 var blocked=Osa(s,0);blocked.Bind(s);Time.time=221;blocked.Request(ac2);
 blocked.obstacles=new[]{ob};ob.gameObject.SetActive(true);TickOsa(blocked,225.3f);
 Check(blocked.launcher.ammo==20 && blocked.launcher.fired.Count==0,"actual launch cancelled before ammo is spent");
 ob.gameObject.SetActive(false);Time.time=226;blocked.Request(ac2);
 blocked.ports[0].forward=new Vector3(1,0,0);TickOsa(blocked,226.4f);
 Check(blocked.launcher.ammo==20,"inward rail axis blocks even if target is in allowed sector");
 Check(AudioSource.distances["p500-hatch.wav"]==750 && AudioSource.distances["fort-launch.wav"]==1000,"range of hatch and Fort sources");
 var cannon=new NavalCannon{barrels=new[]{Tr(s),Tr(s)},flashes=new[]{new ParticleSystem(),new ParticleSystem()}};
 Transform[] muzzles=null;ParticleSystem[] flash=null;int left=0,right=0;
 for(int k=0;k<70;k++){
  cannon.Select(ref muzzles,ref flash);Check(muzzles.Length==1 && muzzles[0]==cannon.barrels[k%2] && flash.Length==1 && flash[0]==cannon.flashes[k%2],"one matching muzzle and flash per shot");
  if(k%2==0)left++;else right++;
 }
 Check(NavalCannon.Rpm==70 && left==35 && right==35,"combined rate and alternation");
 var life=typeof(NavalShellRange).GetMethod("Prefix",BindingFlags.Static|BindingFlags.NonPublic);
 object[] rangeArgs={new WeaponInfo{name="cwnp_AK-130"},new Vector3(800,100,0),3f};
 life.Invoke(null,rangeArgs);Check(Math.Abs((float)rangeArgs[2]*800-23000f)<1f,"native projectile life covers 23 km horizontally");
 rangeArgs[0]=new WeaponInfo{name="stock"};rangeArgs[2]=3f;life.Invoke(null,rangeArgs);Check((float)rangeArgs[2]==3f,"unrelated gun keeps original shell lifetime");
 // Integrate the native fixed-step update with the stock game's low-arc aim setting.
 foreach(double speed in new[]{650d,850d,1200d}){
  const double distance=23000,dt=.02;
  double angle=.5*Math.Asin(distance*9.81/(speed*speed));
  double vx=speed*Math.Cos(angle),vy=speed*Math.Sin(angle),height=12.47,x=0;
  object[] shot={new WeaponInfo{name="cwnp_AK-130"},new Vector3((float)vx,(float)vy,0),3f};
  life.Invoke(null,shot);double remaining=(float)shot[2];
  while(height>0 && remaining>0){vy-=9.81*dt;height+=vy*dt;x+=vx*dt;remaining-=dt;}
  Check(x>=distance-1 && x<=distance+speed*dt,"23 km before expiry or contact with the sea");
 }
 Console.WriteLine("PASS: Osa occlusion, distinct contacts, 750/1000 m audio, alternating 35+35 RPM and 23 km shell integration.");
 replica.Receive(-200000-(2*4+2)*2048);Check(replica.lift.localPosition.y>3.9f && !replica.rounds[0].gameObject.activeInHierarchy && replica.rounds[1].gameObject.activeInHierarchy,"late join on-deck snapshot");
 Console.WriteLine("PASS: gun broadside, barrel clearance, 30 s idle, 10 s magazine, idle with one rail and replica poses.");
 var donorMotor=new MockMotor{fuelMass=125f,burnTime=22f,activated=true,burnRate=5f};
 var testRound=new Missile{motors=new[]{donorMotor},boosterIsAttached=true};var donorBooster=testRound.gameObject.AddComponent<VLSBooster>();
 donorBooster.particleSystems=new object[]{"ship booster"};
 GameMotors.Configure(testRound,680);
 Check(testRound.motors.Length==2 && testRound.motors[0].burnTime==6f && testRound.motors[1].burnTime>=950f,"six-second booster followed by cruise");
 Check(testRound.motors.Sum(m=>m.fuelMass)==125f && donorMotor.burnTime==22f && donorMotor.activated && !testRound.motors[0].activated,"copy without mutating donor");
 Check(donorBooster.destroyed && !testRound.boosterIsAttached && testRound.motors[0].particleSystems==donorBooster.particleSystems,"no stacked donor booster");
 var silent=Bank(s,false);silent.Initialize(s);silent.Begin(surf,200);
 int beforeCancel=AudioSource.plays.Count;silent.Finish(s,false,202);
 Check(beforeCancel==AudioSource.plays.Count && silent.launcher.ammo==64,"cancelled Fort has no launch audio");
 Console.WriteLine("PASS: game motor profiles, isolated donor data and cancellation audio.");
 Console.WriteLine("PASS: 11 game stations, five display groups, two audio clips, replica cues, all target tiers and salvo budgets.");
 OrlanTests();
 OrlanGunTests.Run();
 Console.WriteLine("PASS: full opening before each shot, cancelled shot, damage, Fort capacity, Osa animation, alternation and ammunition.");
 }
}
