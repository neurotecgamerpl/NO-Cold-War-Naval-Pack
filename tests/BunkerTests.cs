using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using ColdWarNaval;
using UnityEngine;

internal static class BunkerTests {
    const BindingFlags Hook=BindingFlags.NonPublic|BindingFlags.Static;
    static void Check(bool state,string message){if(!state)throw new Exception("CG-52 "+message);}
    static readonly int[] expected={45,45,6,6,10,10,200,200,1000,1000};
    internal static void Run(){
        Time.time=0f;
        var ship=new Ship{NetworkHQ=new FactionHQ(),persistentID=new PersistentID{id=351}};
        ship.definition.jsonKey=Catalog.Bunker;
        var c=ship.gameObject.AddComponent<Ticonderoga>();
        c.ship=ship;c.sensor=new Radar();c.mounts=new Turret[10];
        c.vlsLids=Enumerable.Range(0,122).Select(i=>new Transform()).ToArray();
        var shared=Enumerable.Range(0,5).Select(i=>new Info()).ToArray();
        string[] names={Catalog.Boosted,Catalog.TomC,Catalog.TomB};
        for(int i=0;i<10;i++){
            var t=new Turret{owner=ship,transform=new Transform()};
            t.gameObject.children.Add(t);
            var marker=t.gameObject.AddComponent<NativeMount>();
            marker.capacity=expected[i];marker.owner=ship;marker.displayOrder=i;
            var w=i<6?(Weapon)new MissileLauncher{missile=new MissileDefinition{jsonKey=names[i/2]}}:new Gun();
            marker.weapon=w;
            w.info=shared[i/2];w.ammo=expected[i];
            t.slots=new[]{new WeaponStation(ship,false,false,false,false)};
            ship.gameObject.children.Insert(0,marker);
            c.mounts[i]=t;
        }
        LiveLoadout.Ensure(ship,true);
        c.EnsureHost();c.EnsureHost();
        var slots=ship.weaponStations.ToArray();
        Check(slots.Length==10 && c.mounts.All(t=>t.nativeStarts==1),"station startup");
        Check(slots.Select(s=>s.Ammo).SequenceEqual(expected),"counts");
        Check(slots.GroupBy(s=>s.WeaponInfo).Select(g=>g.Sum(s=>s.Ammo)).SequenceEqual(new[]{90,12,20,400,2000}),"display groups");
        Check(LiveLoadout.IsPackShip(ship) && !LiveLoadout.IsCruiser(ship) && !LiveLoadout.IsTico(ship),"controller isolation");
        Check(c.mounts.All(t=>{Mark26Pose.State s;return Mark26Pose.Prefix(t,0,out s) && s.animation==null;}),"no rail animation");
        var late=typeof(Ticonderoga).GetMethod("LateUpdate",BindingFlags.NonPublic|BindingFlags.Instance);
        Action draw=()=>late.Invoke(c,null);
        draw();
        var cells=new HashSet<int>();
        for(int i=0;i<6;i++){
            Check(expected[i]==BunkerRules.Capacity(i),"group "+i);
            var launcher=(MissileLauncher)slots[i].Weapons[0];
            for(int j=0;j<expected[i];j++){
                int cell=BunkerRules.Lid(i,j);
                Check(cell/61==i%2 && cells.Add(cell),"unique lid "+cell);
                launcher.ammo=slots[i].Ammo=expected[i]-j;
                LiveLoadout.Ensure(ship,true);
                Check(launcher.currentCell==j,"restore cursor "+i+"/"+j);
                launcher.ammo=--slots[i].Ammo;
                draw();
                Check(c.vlsLids[cell].localRotation.angle==-88f && c.vlsLids.Count(t=>t.localRotation.angle!=0)==1,"one cover "+cell);
                Time.time+=1.3f;
                draw();
                Check(c.vlsLids.All(t=>t.localRotation.angle==0),"closed "+cell);
            }
        }
        Check(cells.Count==122 && slots.Take(6).All(s=>s.Ammo==0),"two complete banks");
        for(int i=0;i<6;i++)slots[i].Ammo=slots[i].Weapons[0].ammo=expected[i];
        slots[1].Ammo=slots[1].Weapons[0].ammo=31;
        c.mounts=null;
        LiveLoadout.Ensure(ship,true);
        Check(ship.weaponStations.SequenceEqual(slots) && ((MissileLauncher)slots[1].Weapons[0]).currentCell==14,"partial save, order and cursor");
        var lateJoin=new BunkerCovers();
        lateJoin.Update(c.vlsLids,slots,1);
        Check(c.vlsLids.All(t=>t.localRotation.angle==0),"late join no replay");
        slots[2].Ammo-=2; slots[5].Ammo--;
        lateJoin.Update(c.vlsLids,slots,2);
        Check(c.vlsLids[45].localRotation.angle==-88 && c.vlsLids[46].localRotation.angle==-88 && c.vlsLids[112].localRotation.angle==-88,"combined replica frame");
        lateJoin.Update(c.vlsLids,slots,4);
        Time.time=0f;
        Check(BunkerRules.Mach==.75f && BunkerRules.SeaHeight==30 && BunkerRules.Damage==450 && BunkerRules.MapRange==460000,"game card");
        Console.WriteLine("PASS: CG-52 ten native stations, five groups, all 122 unique lids, partial ammo, clone, late join and batched updates.");
        CheckClasses(ship,c,slots);
        Check(GamePace.IntroFrame(0)==0 && GamePace.IntroFrame(3)>GamePace.Keyframe(3) &&
              GamePace.IntroFrame(6)==GamePace.Keyframe(6) && GamePace.IntroFrame(18)==GamePace.Keyframe(18),"backup intro");
        var actor=new Missile();
        var display=actor.gameObject.AddComponent<BunkerBoosterDisplay>();
        actor.gameObject.children.Add(actor);
        display.tail=new Transform();
        var enable=typeof(BunkerBoosterDisplay).GetMethod("OnEnable",BindingFlags.NonPublic|BindingFlags.Instance);
        var render=typeof(BunkerBoosterDisplay).GetMethod("LateUpdate",BindingFlags.NonPublic|BindingFlags.Instance);
        enable.Invoke(display,null);
        render.Invoke(display,null);
        Check(display.tail.gameObject.activeSelf,"booster at start");
        actor.timeSinceSpawn=GamePace.Intro;
        render.Invoke(display,null);
        Check(!display.tail.gameObject.activeSelf,"booster hidden after intro");
        enable.Invoke(display,null);
        Check(display.tail.gameObject.activeSelf,"pooled booster reset");
        Console.WriteLine("PASS: alternate VLS intro, CG-47 curve isolation and pooled booster display.");
    }
    static void CheckClasses(Ship ship,Ticonderoga controller,WeaponStation[] slots){
        var team=new FactionHQ();
        Unit[] objects={new Ship(),new Building(),new GroundVehicle(),new Aircraft(),new Missile(),new Unit(),new Building{disabled=true},new Ship{disabled=true},null};
        for(int i=0;i<objects.Length-1;i++){
            objects[i].NetworkHQ=team;
            objects[i].persistentID=new PersistentID{id=i+5100};
            objects[i].transform.position=new Vector3(i*25f,40,16000f);
        }
        var filter=typeof(TicoSlotFilter).GetMethod("Prefix",Hook);
        var station=typeof(NativeLaunchRequest).GetMethod("Prefix",Hook);
        var commit=typeof(TicoSlotCommit).GetMethod("Prefix",Hook);
        for(int i=0;i<6;i++){
            var launcher=(MissileLauncher)slots[i].Weapons[0];
            string key=launcher.missile.jsonKey;
            var expectedSet=i<2?new[]{objects[3],objects[4]}:i<4?new[]{objects[1],objects[2]}:new[]{objects[0]};
            var options=objects.ToList();
            filter.Invoke(null,new object[]{controller.mounts[i],options,null});
            Check(options.SequenceEqual(expectedSet),"candidate list "+i);
            foreach(var item in objects){
                bool ok=expectedSet.Contains(item);
                Check((bool)commit.Invoke(null,new object[]{launcher,ship,item})==ok,"native reference "+i);
                if(i<2)continue;
                Check((bool)station.Invoke(null,new object[]{slots[i],ship,item})==ok,"station reference "+i);
                var missile=new Missile{NetworkHQ=ship.NetworkHQ};
                missile.definition.jsonKey=key;
                Unit resolved=item;
                MissionSeekerReady.Prefix(missile,ref resolved);
                Check(resolved==(ok?item:null),"init reference "+i);
                Check(BunkerUnitReference.Prefix(missile,item)==(!item || ok),"changed reference "+i);
                if(!item)continue;
                var visual=missile.gameObject.AddComponent<OpticalSeekerCruiseMissile>();
                visual.terrainClearVector=Vector3.forward;
                UnitRegistry.named["explicit"]=item;
                missile.gameObject.AddComponent<MissionCruiseTarget>().Bind(missile,"explicit");
                Check(missile.setAimCount==(ok?1:0) && visual.targetUnit==(ok?item:null),"saved mission "+i);
                UnitRegistry.named.Clear();
            }
            ship.IsServer=false;
            filter.Invoke(null,new object[]{controller.mounts[i],options=objects.ToList(),null});
            Check(options.SequenceEqual(objects),"client callback preserved");
            ship.IsServer=true;
        }
        var unrelated=new Missile();
        unrelated.definition.jsonKey="stock_missile";
        Check(BunkerUnitReference.Prefix(unrelated,objects[1]),"non-CG52 unchanged");
        Console.WriteLine("PASS: CG-52 B/C unit classes, saved mission and command filters, disabled objects, unrelated content and replica events.");
    }
}
