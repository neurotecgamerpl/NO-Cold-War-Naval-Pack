using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using ColdWarNaval;

partial class Run {
    static SarychController New956(bool host=true,int rounds=8){
        var s=new Ship{NetworkHQ=new FactionHQ(),IsServer=host,LocalSim=host,persistentID=new PersistentID{id=100}};
        s.definition.jsonKey=Catalog.Sarych;
        var c=new SarychController{ship=s,transform=s.transform,sensor=new Radar{attached=s},rails=new SarychRail[2]};
        c.faces=Enumerable.Range(0,6).Select(i=>Tr(s)).ToArray();
        foreach(var face in c.faces)face.parent=s.transform;
        s.gameObject.children.Add(c);
        var b=c.bank=new LaunchBank{surface=true,launcher=new MissileLauncher{ammo=rounds,key=Catalog.Moskit,info=new Info{shortName="P-270"}},
            loaded=Enumerable.Range(0,8).Select(i=>Tr(s)).ToArray(),ports=Enumerable.Range(0,8).Select(i=>Tr(s)).ToArray(),
            front=Enumerable.Range(0,8).Select(i=>Tr(s)).ToArray(),back=new Transform[0],
            sections=Enumerable.Range(0,8).Select(i=>new ShipPart{parentUnit=s}).ToArray()};
        b.director=Mount(s,b.launcher,"P-270 canisters");b.launcher.gameObject.children.Add(b);b.launcher.record=c.Created;
        s.gameObject.children.Add(b);
        var sam=new Info{shortName="9M38",targetRequirements=new Req{minRange=20,maxRange=35000,maxAltitude=25000}};
        for(int i=0;i<2;i++){
            var rail=c.rails[i]=new SarychRail{index=i,part=new ShipPart{parentUnit=s},yaw=Tr(s),pitch=Tr(s),display=Tr(s),doors=new[]{Tr(s),Tr(s)},
                launcher=new MissileLauncher{ammo=24,key=Catalog.BukRound,info=sam}};
            rail.director=Mount(s,rail.launcher,"9M38 magazine "+i);
            rail.launcher.gameObject.children.Add(rail);s.gameObject.children.Add(rail);
            rail.launcher.record=c.Created;
        }
        var twin=new Info{shortName="AK-130"};var small=new Info{shortName="AK-630"};
        for(int i=0;i<6;i++)Mount(s,new Weapon{ammo=80,info=i<2?twin:small},"Gun mount "+i);
        c.mounts=s.GetComponentsInChildren<Turret>(true);
        for(int i=0;i<9;i++)c.mounts[i].GetComponent<NativeMount>().displayOrder=i;
        LiveLoadout.Ensure(s,true);LiveLoadout.Ensure(s,true);
        Check(c.Ready() && s.weaponStations.Count==9,"956 station count");
        Check(s.weaponStations.Select(w=>w.WeaponInfo.shortName).SequenceEqual(new[]{"P-270","9M38","9M38","AK-130","AK-130","AK-630","AK-630","AK-630","AK-630"}),"956 display");
        Check(s.weaponStations.GroupBy(w=>w.WeaponInfo).Count()==4,"956 display groups");
        Check(s.weaponStations[0].Ammo==rounds && s.weaponStations[1].Ammo==24 && s.weaponStations[2].Ammo==24,"956 ammo");
        return c;
    }
    static Aircraft Sample956(int id,int side,FactionHQ enemy){
        var t=new Aircraft{NetworkHQ=enemy,persistentID=new PersistentID{id=id}};
        t.transform.position=new Vector3(side*3000,500,7000);return t;
    }
    static void SampleStep(SarychController c,float now){Time.time=now;c.Update();}
    static void Test956(){
        Time.time=0;var enemy=new FactionHQ();
        int fortClips=AudioSource.plays.Count(n=>n=="fort-launch.wav");
        var c=New956();var s=c.ship;
        c.EnsureHost();c.EnsureHost();
        Check(c.mounts.All(t=>t.nativeStarts==1),"956 repeated host initialization");
        s.weaponStations[0].OwnerUnit=null;LiveLoadout.Ensure(s,false);Check(c.Ready(),"956 rebound");
        var other=new WeaponStation(s,false,false,false,false);other.Weapons.Add(new Weapon());
        s.weaponStations.Add(other);s.weaponStations.Add(new WeaponStation(s,false,false,false,false){Weapons={c.rails[0].launcher}});
        LiveLoadout.Ensure(s,true);Check(s.weaponStations.Count==10 && s.weaponStations[9]==other,"956 foreign slot kept");
        for(int i=0;i<20;i++)c.sensor.detectedTargets.Add(Sample956(i+1,i<10?-1:1,enemy));
        for(int i=0;i<=1200;i++)SampleStep(c,i*.05f);
        var all=c.rails.SelectMany(r=>r.launcher.rounds).ToList();
        Check(all.Count==6 && all.Select(m=>m.targetID.id).Distinct().Count()==6,"956 duplicate or quota");
        Check(all.Count(m=>m.targetID.id<=10)==3 && c.roster.Count(-1)==3 && c.roster.Count(1)==3,"956 3+3");
        all[0].disabled=true;
        for(int i=1201;i<=1280;i++)SampleStep(c,i*.05f);
        Check(c.rails.Sum(r=>r.launcher.rounds.Count)==7 && c.roster.Count(-1)==3 && c.roster.Count(1)==3,"956 release and refill");
        var only=New956();
        for(int i=0;i<8;i++)only.sensor.detectedTargets.Add(Sample956(i+1,1,enemy));
        for(int i=0;i<1000;i++)SampleStep(only,i*.05f);
        Check(only.rails.Sum(r=>r.launcher.rounds.Count)==3,"956 no borrowing from empty side");
        var cancel=New956();var tv=Sample956(90,1,enemy);
        cancel.sensor.detectedTargets.Add(tv);
        SampleStep(cancel,0);Check(cancel.rails[0].pending==tv && !cancel.rails[1].pending,"956 disjoint pending");
        cancel.rails[0].part.detached=true;SampleStep(cancel,cancel.rails[0].showAt);
        Check(cancel.rails[0].launcher.ammo==24 && !cancel.rails[0].pending,"956 cancelled damaged mount");
        var r0=c.rails[0];var r1=c.rails[1];var stray=new MissileLauncher();
        Check(SarychController.Intercept(s,stray,tv),"unrelated weapon");
        var late=New956(false);
        late.sensor.detectedTargets.Add(tv);late.Remote(1,-400000-23*128-120);
        float start=Time.time;SampleStep(late,start+.1f);
        Check(!late.rails[0].display.gameObject.activeSelf && late.rails[1].display.gameObject.activeSelf,"956 replica left reload");
        SampleStep(late,start+12);Check(late.rails[0].display.gameObject.activeSelf && late.rails[0].launcher.ammo==24 && late.ship.cues.Count==0,"956 passive replica");
        late.Remote(0,-207);Check(!late.bank.loaded[7].gameObject.activeSelf && late.bank.loaded[6].gameObject.activeSelf,"956 last tube replica");
        Check(!SarychController.IsCue(-208) && !SarychController.IsCue(0),"956 cue bounds");
        Console.WriteLine("PASS: 956 nine native stations, 4 UI groups, 3 + 3 slots, no borrowing or duplicate contacts, independent restoration and passive replica.");
        var schedule=New956();r0=schedule.rails[0];r1=schedule.rails[1];
        for(int j=0;j<24;j++){
            for(int i=0;i<2;i++){
                var rail=schedule.rails[i];var target=Sample956(51+j*2+i,i==0?-1:1,enemy);
                schedule.sensor.detectedTargets.Add(target);
                float now=j==0?i*2f:lastShot956[i]+SarychRail.Reload-SarychRail.PoseTime;
                Time.time=now;schedule.roster.Prune(schedule.ship,now);
                Check(!SarychController.Intercept(schedule.ship,rail.launcher,target) && rail.pending==target,"956 direct request "+j);
                float due=rail.showAt;
                if(j>0){
                    Check(due-lastShot956[i]>=12f-.0002f,"956 mechanical reload spacing");
                    Check(Math.Abs((due-now)-(i==0?.841f:2.781f))<.003f,"956 wait for the displayed angle");
                }
                rail.Complete(schedule.ship,schedule.roster,true,due-.01f);
                Check(rail.launcher.ammo==24-j,"956 no early spend");
                Time.time=due;rail.Complete(schedule.ship,schedule.roster,true,due);lastShot956[i]=due;
                Check(rail.launcher.ammo==23-j && !rail.display.gameObject.activeSelf,"956 after fire");
                rail.Animate(due+11.99f);
                Check(rail.display.gameObject.activeSelf==(j<23) && rail.readyAt>due+11.99f,"956 display independent of timer");
                rail.Animate(due+12);Check(rail.display.gameObject.activeSelf==(j<23),"956 no phantom round");
                rail.launcher.rounds.Last().disabled=true;
            }
        }
        Check(r0.launcher.rounds.Count==24 && r1.launcher.rounds.Count==24,"956 magazines");
        Check(AudioSource.plays.Count(n=>n=="fort-launch.wav")==fortClips,"956 no Fort sound over game audio");
        var sea=New956();var boat=new Ship{NetworkHQ=enemy,definition=new ShipDefinition{shipType=ShipType.CV}};
        boat.transform.position=Vector3.forward*10000f;
        sea.ship.NetworkHQ.known.Add(new TrackingInfo{unit=boat});
        for(int i=0;i<350;i++)SampleStep(sea,i*.05f);
        Check(sea.bank.launcher.ammo==0 && sea.bank.launcher.fired.SequenceEqual(Enumerable.Range(0,8)) && sea.bank.loaded.All(t=>!t.gameObject.activeSelf),"956 8 Moskit");
        var saved=New956(true,3);Check(saved.bank.cursor==5 && saved.bank.loaded.Take(5).All(t=>!t.gameObject.activeSelf),"956 saved bank");
        Console.WriteLine("PASS: 956 all 48 independent magazine events, 12 s boundaries, empty rail poses, all 8 P-270 cells and saved load.");
        TestSarychVisuals();
        TestMoskit956();
        Time.time=0;
    }
    static readonly float[] lastShot956=new float[2];
    static void TestMoskit956(){
        var actor=new Missile{timeSinceSpawn=8f,targetID=new PersistentID{id=77}};
        actor.definition.jsonKey=Catalog.Moskit;actor.gameObject.children.Add(actor);
        var target=new Ship{persistentID=actor.targetID};UnitRegistry.named["test956"]=target;
        var mp=actor.gameObject.AddComponent<MoskitPlayback>();mp.seeker=new OpticalSeekerCruiseMissile();
        mp.OnEnable();Check(SavedCruiseTarget.Supported(actor),"956 saved support");
        float oldHeight=11;
        for(int i=0;i<=800;i++){
            Datum.LocalSeaY=25f*(i%13-6);
            target.transform.position=new Vector3(0,Datum.LocalSeaY,4000f-i*5);
            actor.rb.position=new Vector3(0,Datum.LocalSeaY+2,0);
            actor.rb.linearVelocity=new Vector3(0,-6,350);
            mp.Step();
            float h=actor.rb.position.y-Datum.LocalSeaY;
            Check(h<=oldHeight+.0001 && h>=6.9999f && h<=10.0001f,"956 changing datum");
            if(i<=200)Check(h==10,"956 high animation");
            if(i>=700)Check(h==7,"956 near animation");
            Check(Math.Abs(h-mp.seeker.altitudeTarget)<.0001,"956 published height");
            Check(Math.Abs(actor.speed/340f-2.35f)<.00001 && Math.Abs(actor.rb.linearVelocity.magnitude-799f)<.001f,"956 speed");
            oldHeight=h;
        }
        actor.LocalSim=false;actor.rb.position=Vector3.zero;actor.rb.linearVelocity=Vector3.forward;mp.Step();
        Check(actor.rb.position.y==0 && actor.rb.linearVelocity.z==1,"956 passive network copy");
        actor.LocalSim=true;actor.rb.isKinematic=true;mp.Step();Check(actor.rb.linearVelocity.z==1,"956 kinematic");
        mp.OnDisable();Check(mp.seeker.altitudeTarget==10 && MoskitPlayback.Effect==200,"956 reset");
        UnitRegistry.named.Remove("test956");Datum.LocalSeaY=0;
        Console.WriteLine("PASS: Moskit 801 mock map frames, 2.35 Mach, 10 to 7 offset, 200 effect, origin shifts, saved mission, kinematic and remote exclusion, pooling.");
    }
}
