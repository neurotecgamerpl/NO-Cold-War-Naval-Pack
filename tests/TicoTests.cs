using System;
using System.Linq;
using System.Reflection;
using UnityEngine;
using ColdWarNaval;

internal static class TicoTests {
    private static void Assert(bool valid,string reason){
        if(!valid)throw new Exception("CG-47: "+reason);
    }
    private static Turret CreateMount(Ship ship,int index,Info info,int count){
        var turret=new Turret{owner=ship,transform=new Transform()};
        var marker=turret.gameObject.AddComponent<NativeMount>();
        marker.owner=ship;
        marker.displayOrder=index;
        marker.capacity=count;
        marker.weapon=index<3?(Weapon)new MissileLauncher():new Weapon();
        marker.weapon.ammo=count;
        marker.weapon.info=info;
        turret.gameObject.children.Add(turret);
        ship.gameObject.children.Add(marker);
        return turret;
    }
    internal static void Run(){
        var ship=new Ship{NetworkHQ=new FactionHQ(),persistentID=new PersistentID{id=1}};
        ship.definition.jsonKey=Catalog.Tico;
        var tico=ship.gameObject.AddComponent<Ticonderoga>();
        tico.ship=ship;
        tico.displays=Enumerable.Range(0,4).Select(n=>new Transform()).ToArray();
        tico.axles=new[]{new Transform(),new Transform()};
        tico.doors=Enumerable.Range(0,4).Select(n=>new Transform()).ToArray();
        tico.sensor=new Radar();
        var shared=new[]{new Info(),new Info(),new Info(),new Info()};
        var kinds=new[]{0,0,1,2,2,3,3};
        int[] counts={44,44,8,200,200,1000,1000};
        var mounts=kinds.Select((kind,i)=>CreateMount(ship,i,shared[kind],counts[i])).ToArray();
        foreach(var turret in mounts)turret.slots=new[]{new WeaponStation(ship,false,false,false,false)};
        tico.mounts=mounts;
        LiveLoadout.Ensure(ship,true);
        Assert(ship.GetComponent<Cruiser>()==null,"independent controller");
        Assert(ship.weaponStations.Select(s=>s.Ammo).SequenceEqual(counts),"magazines and slot order");
        Assert(ship.weaponStations.Select(s=>s.WeaponInfo).Distinct().Count()==4,"freecam grouping");
        ship.weaponStations[0].Ammo=43;
        ship.weaponStations[0].Weapons[0].ammo=43;
        var late=typeof(Ticonderoga).GetMethod("LateUpdate",BindingFlags.Instance|BindingFlags.NonPublic);
        late.Invoke(tico,null);
        Assert(!tico.displays[0].gameObject.activeSelf && tico.displays.Skip(1).All(t=>t.gameObject.activeSelf),"individual visible rounds");
        mounts[0].traverseAngle=168;
        mounts[0].elevationAngle=10;
        Assert(!tico.Sync(0).Busy,"no reload after first display");
        ship.weaponStations[0].Ammo=42;
        ship.weaponStations[0].Weapons[0].ammo=42;
        late.Invoke(tico,null);
        Assert(!tico.displays[1].gameObject.activeSelf,"second rail cleared");
        Time.time=2;
        late.Invoke(tico,null);
        Assert(!tico.displays[1].gameObject.activeSelf && tico.Sync(0).Busy && !tico.Sync(1).Busy,"waiting on forward pair only");
        Assert(Math.Abs(mounts[0].elevationAngle+90f)<.01f,"pitch returns in two seconds from the lower limit");
        Time.time=3.85f;
        late.Invoke(tico,null);
        Assert(tico.doors[0].localPosition.x<-.98f && tico.doors[1].localPosition.x>.98f &&
               tico.doors[2].localPosition.x==0 && !tico.displays[0].gameObject.activeSelf,"outward doors before rise");
        Assert(mounts[0].traverseAngle==0 && mounts[0].elevationAngle==-90,"rest pose before hatch movement");
        Time.time=5.5f;
        late.Invoke(tico,null);
        Assert(tico.displays.All(t=>t.gameObject.activeSelf) &&
            Math.Abs(tico.displays[0].localPosition.z+2.65f)<.002f && tico.displays[2].localPosition.z==0,"halfway lift");
        Time.time=7.999f;
        late.Invoke(tico,null);
        Assert(tico.Sync(0).Busy && tico.doors.All(t=>t.localPosition.x==0),"lockout through full 8 seconds");
        Time.time=8f;
        late.Invoke(tico,null);
        Assert(!tico.Sync(0).Busy && tico.displays.All(t=>t.gameObject.activeSelf && t.localPosition.z==0),"pair restored");
        Time.time=0;
        var unrelated=new WeaponStation(ship,false,false,false,false);
        unrelated.Weapons.Add(new Weapon());
        ship.weaponStations.Clear();
        ship.weaponStations.Add(unrelated);
        var duplicate=new WeaponStation(ship,false,false,false,false);
        duplicate.Weapons.Add(mounts[1].slots[0].Weapons[0]);
        ship.weaponStations.Add(duplicate);
        tico.mounts=null;
        LiveLoadout.Ensure(ship,false);
        LiveLoadout.Ensure(ship,true);
        Assert(ship.weaponStations.Count==8 && ship.weaponStations[7]==unrelated,"stable order after clone");
        Assert(ship.weaponStations[0].Ammo==42 && ship.weaponStations[1].Ammo==44,"independent saved ammo");
        Assert(ship.weaponStations.Take(7).Select((s,i)=>s.Number==i && s.OwnerUnit==ship).All(x=>x),"slot identity");
        tico.EnsureHost();
        tico.EnsureHost();
        Assert(mounts.All(m=>m.nativeStarts==1),"host recovery once per mount");
        ship.weaponStations[1].Weapons[0].ammo=43;
        ship.weaponStations[2].Weapons[0].ammo=3;
        LiveLoadout.Ensure(ship,true);
        Assert(((MissileLauncher)ship.weaponStations[1].Weapons[0]).currentCell==1 &&
               ((MissileLauncher)ship.weaponStations[2].Weapons[0]).currentCell==5,"saved deck pose");
        Assert(Ticonderoga.VisibleMask(0)==0 && Ticonderoga.VisibleMask(1)==2 && Ticonderoga.VisibleMask(2)==3,"last pair");
        var roster=new TicoRoster();
        var enemy=new FactionHQ();
        Unit[] items=Enumerable.Range(0,105).Select(i=>(Unit)new Aircraft{NetworkHQ=enemy,persistentID=new PersistentID{id=i+2}}).ToArray();
        tico.sensor.detectedTargets.AddRange(items);
        roster.Update(ship,items.ToList(),null,null);
        Assert(roster.Count==100 && !roster.Available(ship,items[100]),"bounded game contact list");
        var releases=new Missile[4];
        for(int i=0;i<4;i++){
            Assert(roster.Available(ship,items[i]),"distinct slot");
            releases[i]=new Missile{owner=ship,targetID=items[i].persistentID};
            roster.Record(items[i],releases[i]);
            Assert(!roster.Available(ship,items[i]),"no duplicate");
        }
        Assert(roster.Occupied==4 && !roster.Available(ship,items[4]),"four-slot limit");
        releases[0].disabled=true;
        roster.Update(ship,items.ToList(),null,null);
        Assert(roster.Occupied==3 && roster.Available(ship,items[4]),"release of stale reference");
        // Recreate NO 0.35's async ordering. The detector buffer was just
        // cleared but the Turret has a valid published list. Its sibling may
        // complete a different scan while the first mount is still animated.
        var flags=BindingFlags.NonPublic|BindingFlags.Static;
        var begin=typeof(TicoSlotFilter).GetMethod("Prefix",flags);
        var end=typeof(TicoSlotFilter).GetMethod("Postfix",flags);
        var commit=typeof(TicoSlotCommit).GetMethod("Prefix",flags);
        var created=typeof(MissileCreated).GetMethod("Postfix",flags);
        tico.sensor.detectedTargets.Clear();
        var friendly=new Aircraft{NetworkHQ=ship.NetworkHQ};
        var dead=new Aircraft{NetworkHQ=enemy,disabled=true};
        var queued=new[]{null,dead,items[0],friendly,items[1]}.ToList();
        var args=new object[]{mounts[0],queued,null};
        begin.Invoke(null,args);
        Assert(args[2]==tico && queued.SequenceEqual(items.Take(2)),"published candidates survive empty detector buffer");
        mounts[0].selected=queued[0];
        end.Invoke(null,new object[]{mounts[0],args[2]});
        queued.Clear();
        var next=items.Skip(2).ToList();
        begin.Invoke(null,new object[]{mounts[1],next,null});
        Assert(next.Count==99 && next[0]==items[2],"sibling pass preserves existing selection and native order");
        mounts[1].selected=next[0];
        next.Clear();
        var fore=(MissileLauncher)ship.weaponStations[0].Weapons[0];
        var aft=(MissileLauncher)ship.weaponStations[1].Weapons[0];
        fore.missile=aft.missile=new MissileDefinition{jsonKey=Catalog.Standard};
        fore.key=aft.key=Catalog.Standard;
        fore.record=aft.record=(m,t)=>{m.owner=ship;created.Invoke(null,new object[]{m,t,ship});};
        Func<MissileLauncher,Unit,bool> allowed=(m,t)=>(bool)commit.Invoke(null,new object[]{m,ship,t});
        Assert(allowed(fore,items[0]) && allowed(aft,items[2]),"both stations after native list clear");
        Assert(!allowed(fore,items[1]) && !allowed(fore,friendly),"stale and friendly contacts removed");
        int front=fore.ammo,rear=aft.ammo;
        fore.Fire(ship,items[0],Vector3.zero,ship.weaponStations[0],default(GlobalPosition));
        Assert(!allowed(aft,items[0]) && fore.ammo==front-1 && aft.ammo==rear,"first game event per item");
        aft.Fire(ship,items[2],Vector3.zero,ship.weaponStations[1],default(GlobalPosition));
        Assert(!allowed(fore,items[2]) && aft.ammo==rear-1,"independent second event");
        fore.rounds[0].disabled=true;
        Assert(allowed(fore,items[0]),"slot immediately reusable after game despawn");
        items[0].disabled=true;
        Assert(!allowed(fore,items[0]),"disabled item rejected between events");
        items[0].disabled=false;
        tico.sensor.activated=false;
        var untouched=new[]{friendly,items[1]}.ToList();
        begin.Invoke(null,new object[]{mounts[2],untouched,null});
        Assert(untouched.Count==2 && !allowed(fore,items[0]),"only the CG-47 rail pair is filtered");
        ship.IsServer=false;
        begin.Invoke(null,new object[]{mounts[0],untouched,null});
        Assert(untouched.Count==2 && allowed(fore,items[0]),"replicated events are left to the game");
        ship.IsServer=true;
        tico.sensor.activated=true;
        // Exercise both Harmony paths with real mod code, including the case
        // where an event is delivered while the other object's doors are moving.
        var after=typeof(TicoSlotCommit).GetMethod("Postfix",flags);
        Time.time=12f;
        after.Invoke(null,new object[]{aft,ship,true});
        Assert(tico.Sync(1).Busy && !tico.Sync(0).Busy,"successful second shot starts its own clock");
        Assert(allowed(fore,items[0]) && !allowed(aft,items[0]),"no third event inside return animation");
        Mark26Pose.State before;
        Assert(!Mark26Pose.Prefix(mounts[1],0,out before),"busy node not moved by native animation");
        Assert(Mark26Pose.Prefix(mounts[2],0,out before) && before.animation==null,"not applied to unrelated hardware");
        GameManager.IsHeadless=true;
        Time.time=19.999f;
        Assert(!allowed(aft,items[0]),"headless wait");
        Time.time=20f;
        Assert(allowed(aft,items[0]),"headless end");
        GameManager.IsHeadless=false;
        float nativeYaw=0f;
        for(int frame=0;frame<150;frame++){
            Time.time=21f+frame*.02f;
            float diff=112-nativeYaw;
            Assert(Mark26Pose.Prefix(mounts[1],nativeYaw,out before),"animation resumes after cooldown");
            nativeYaw+=Mathf.Clamp(diff,-1.8f,1.8f);
            Mark26Pose.Postfix(mounts[1],before,true,ref nativeYaw,diff,mounts[1].elevationAngle);
            if(frame==0)Assert(Math.Abs(nativeYaw-.072f)<.001f,"first eased frame through Harmony");
        }
        Assert(Math.Abs(nativeYaw-112f)<.002f && Math.Abs(mounts[1].transform.localRotation.angle-112f)<.002f,"animated transform matches game angle");
        VerifyRails(tico,mounts);
        VerifyAnimation();
        TicoWaterlineTests.Run();
        Time.time=0;
        Console.WriteLine("PASS: CG-47 asynchronous list lifetime, both game event paths, duplicate prevention, replica and unrelated stations.");
        var heights=new[]{-5f,3f,61f,304.8f,914.4f,3048f,6000f};
        var ranges=new[]{27800f,27800f,46300f,74100f,124100f,185200f,185200f};
        for(int i=0;i<heights.Length;i++)Assert(Math.Abs(TicoRoster.MapRange(heights[i])-ranges[i])<.1f,"card values");
        Assert(GamePace.Keyframe(0)==0 && GamePace.Keyframe(6)==2 && GamePace.Keyframe(21)==3.5f &&
            GamePace.Keyframe(36)==3.5f && GamePace.MaxMach(false)==.85f,"game-clock values");
        Console.WriteLine("PASS: CG-47 slots, display groups, late load, independent magazines, four active objects, 100 contacts, map card and game keyframes.");
    }

    private static void VerifyRails(Ticonderoga tico,Turret[] mounts){
        Time.time=30;
        var front=tico.ship.weaponStations[0];
        var rear=tico.ship.weaponStations[1];
        tico.railFrames=new[]{new Transform(),new Transform()};
        var a=tico.railFrames[0];
        var b=tico.railFrames[1];
        front.Weapons[0].ammo=front.Ammo=44;
        rear.Weapons[0].ammo=rear.Ammo=44;
        mounts[0].selected=new Aircraft();
        mounts[1].selected=new Aircraft();
        Action<int,float> tick=(index,raw)=>{
            var turret=mounts[index];
            Mark26Pose.State before;
            Assert(Mark26Pose.Prefix(turret,turret.traverseAngle,out before),"active frame");
            turret.elevationAngle=raw;
            tico.axles[index].localRotation=Quaternion.AngleAxis(raw,Vector3.right);
            Mark26Pose.Postfix(turret,before,true,ref turret.traverseAngle,0f,raw);
        };
        GameManager.IsHeadless=true;
        tick(0,0);
        tick(1,-32);
        Assert(a.localRotation.angle==-8 && b.localRotation.angle==-32,"raised low pose and independent high pose");
        Assert(mounts[0].elevationAngle==0 && tico.axles[0].localRotation.angle==0,"native pivot is unchanged");
        for(int k=1;k<=50;k++){
            Time.time=30+k*.02f;
            tick(0,k%2==0?4f:-2f);
        }
        Assert(a.localRotation.angle==-8,"no additive pitch drift");
        front.Weapons[0].ammo=front.Ammo=43;
        rear.Weapons[0].ammo=rear.Ammo=43;
        mounts[0].selected=null;
        mounts[1].selected.disabled=true;
        Time.time=32;
        tick(0,0);
        tick(1,0);
        Assert(!tico.Sync(0).Busy && !tico.Sync(1).Busy && a.localRotation.angle==-8 &&
               b.localRotation.angle==-32,"first event and idle reset keep both last poses");
        GameManager.IsHeadless=false;
        var late=typeof(Ticonderoga).GetMethod("LateUpdate",BindingFlags.Instance|BindingFlags.NonPublic);
        late.Invoke(tico,null);
        Assert(a.localRotation.angle==-8 && b.localRotation.angle==-32,"render tick preserves a held pose");
        mounts[1].selected=new Aircraft();
        for(int k=1;k<=28;k++){
            Time.time=32+k*.02f;
            tick(1,0);
            Assert(b.localRotation.angle==Math.Min(-8,-32+k),"smooth resume after first event");
        }
        mounts[0].selected=new Aircraft();
        for(int k=1;k<=25;k++){
            Time.time=33+k*.02f;
            tick(0,-29);
        }
        Assert(a.localRotation.angle==-29 && b.localRotation.angle==-8,"normal motion resumes for a higher selection");
        Time.time=34;
        rear.Weapons[0].ammo=rear.Ammo=42;
        Assert(tico.Sync(1).Busy && b.localRotation.angle==-8,"second event starts at visible pitch");
        Time.time=34.5f;
        tico.Sync(1);
        Assert(Math.Abs(b.localRotation.angle+33)<.002f && a.localRotation.angle==-29,"smooth return on one pair");
        Time.time=42;
        Assert(!tico.Sync(1).Busy && b.localRotation.angle==-90 && mounts[1].elevationAngle==-90 &&
            tico.axles[1].localRotation.angle==-90,"both pivots parked through reload");
        tick(1,-89);
        Assert(b.localRotation.angle==-89,"next pair is released from vertical");
        Console.WriteLine("PASS: CG-47 rail pose, unchanged stock pivot, idle hold, reacquisition, headless and paired return.");
    }

    private static void VerifyAnimation(){
        Assert(Mark26Animation.Lowest==-10 && Mark26Animation.Highest==90 && Mark26Animation.PitchRate==50,"pitch settings");
        foreach(float dt in new[]{.01f,.02f,1f/30,.05f}){
            float speed=0, angle=0,peak=0;
            for(int step=0;step<Math.Round(4/dt);step++){
                float previous=speed;
                angle+=Mark26Animation.StepYaw(180-angle,dt,ref speed);
                peak=Math.Max(peak,Math.Abs(speed));
                Assert(Math.Abs(speed)<=90.001f && Math.Abs(speed-previous)<=180*dt+.002f,"yaw limits");
                Assert(angle<=180.01f,"settle without overshoot");
            }
            Assert(Math.Abs(peak-90)<.001f && Math.Abs(angle-180)<.001f && Math.Abs(speed)<.001f,"full sweep");
        }
        // A rotating object may already be crossing the wrapping point.
        foreach(int sign in new[]{-1,1}){
            var wrap=new Mark26Animation();
            var ring=new Turret{transform=new Transform(),traverseAngle=sign*161,elevationAngle=-22};
            var pitch=new Transform();
            wrap.Update(3,0,ring,pitch);
            for(int j=0;j<30;j++)wrap.Ease(0,sign*120,j*.02f,.02f);
            wrap.Update(2,.6f,ring,pitch);
            float last=161*sign;
            for(int j=1;j<=155;j++){
                wrap.Update(2,.6f+j*.02f,ring,pitch);
                Assert(Math.Abs(Mathf.DeltaAngle(last,ring.traverseAngle))<1.802f,"no snap at yaw seam");
                last=ring.traverseAngle;
            }
            Assert(Math.Abs(last)<.0001f && ring.elevationAngle==-90,"wrapped yaw parked before opening");
        }
        var state=new Mark26Animation();
        var turret=new Turret{transform=new Transform(),traverseAngle=-179,elevationAngle=10};
        var axle=new Transform();
        state.Update(40,1,turret,axle);
        Assert(!state.Busy && state.Mask==3,"existing saved pair");
        state.Update(38,2,turret,axle);
        Assert(state.Busy && state.Mask==0,"two network updates together");
        state.Update(38,5.1f,turret,axle);
        Assert(turret.traverseAngle==0 && turret.elevationAngle==-90,"rest when no render frames delivered");
        state.Update(44,6,turret,axle);
        Assert(!state.Busy && state.Mask==3 && state.Door==0,"resupply resets pose");
        state.Update(2,7,turret,axle);
        state.Update(1,8,turret,axle);
        Assert(!state.Busy && state.Mask==2,"last single");
        state.Update(0,9,turret,axle);
        state.Update(0,18,turret,axle);
        Assert(!state.Busy && state.Mask==0 && state.Door==0,"no reserve, no phantom displays");
        Console.WriteLine("PASS: CG-47 rotation, acceleration, elevation, paired reload, deck doors, independent hosts and empty magazine.");
    }
}
