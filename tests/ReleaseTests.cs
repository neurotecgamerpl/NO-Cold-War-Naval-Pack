using System;
using System.Collections.Generic;
using System.Reflection;
using ColdWarNaval;
using UnityEngine;

internal static class ReleaseTests {
    const BindingFlags Hook=BindingFlags.NonPublic|BindingFlags.Static;
    static void Check(bool ok,string detail){if(!ok)throw new Exception("Release: "+detail);}
    static void Speed(string key,float knots){
        var stock=new ShipInfo{mass=40,topSpeed=48};
        var def=new ShipDefinition{jsonKey=key,shipInfo=stock};
        var s=new Ship{definition=def};
        var drive=s.gameObject.AddComponent<ShipPropulsion>();
        drive.thrust=9;
        FleetSpeed.Install(s);
        float thrust=drive.thrust;
        FleetSpeed.Install(s);
        var cap=s.GetComponent<FleetSpeed>();
        if(knots==0){Check(!cap && drive.thrust==9 && def.shipInfo==stock,"stock unchanged");return;}
        float kph=knots*1.852f, mps=kph/3.6f;
        Check(Math.Abs(def.shipInfo.topSpeed-kph)<.0001f && def.shipInfo.mass==40 && stock.topSpeed==48,"independent speed card "+key);
        Check(cap && thrust>9 && drive.thrust==thrust && Math.Abs(cap.maxMetresPerSecond-mps)<.0001f,"template "+key);
        s.rb.linearVelocity=new Vector3(30,7,40);
        cap.FixedUpdate();
        var v=s.rb.linearVelocity;
        Check(Math.Abs(v.x-.6f*mps)<.0001f && Math.Abs(v.z-.8f*mps)<.0001f && v.y==7,"heading and heave "+key);
        s.rb.linearVelocity=new Vector3(1,-6,2);
        cap.FixedUpdate();
        Check(s.rb.linearVelocity.x==1 && s.rb.linearVelocity.z==2 && s.rb.linearVelocity.y==-6,"below cap "+key);
        s.rb.linearVelocity=new Vector3(30,1,30);
        s.LocalSim=false;cap.FixedUpdate();
        Check(s.rb.linearVelocity.x==30,"replica");
        s.LocalSim=true;s.rb.isKinematic=true;cap.FixedUpdate();
        Check(s.rb.linearVelocity.x==30,"kinematic");
        s.rb.isKinematic=false;s.disabled=true;cap.FixedUpdate();
        Check(s.rb.linearVelocity.x==30,"disabled");
    }
    static void Card(string key,string model,float minimum,Unit target){
        var owner=new Ship{NetworkHQ=new FactionHQ()};
        owner.definition.jsonKey=model;
        var def=new MissileDefinition{jsonKey=key};
        var launcher=new MissileLauncher{missile=def};
        var slot=new WeaponStation(owner,false,false,false,false);
        slot.Weapons.Add(launcher);
        var select=typeof(TicoSlotFilter).GetMethod("Prefix",Hook);
        var commit=typeof(TicoSlotCommit).GetMethod("Prefix",Hook);
        var request=typeof(NativeLaunchRequest).GetMethod("Prefix",Hook);
        var direct=typeof(DirectOsaLaunch).GetMethod("Prefix",Hook);
        var mount=new Turret{owner=owner,transform=new Transform()};
        var mark=mount.gameObject.AddComponent<NativeMount>();
        mark.displayOrder=key==Catalog.TomB?4:2;
        mark.weapon=launcher;
        target.NetworkHQ=new FactionHQ();
        owner.NetworkHQ.known.Add(new TrackingInfo{unit=target});
        Check(NavalRanges.Minimum(key)==minimum,"card "+key);
        foreach(float d in new[]{minimum-1,minimum,minimum+1}){
            target.transform.position=Vector3.right*d;
            bool ok=d>=minimum;
            Check(NavalRanges.PastMinimum(key,d*d)==ok,key+" minimum");
            if(BunkerRules.Restricted(key)){
                var list=new List<Unit>{target};
                select.Invoke(null,new object[]{mount,list,null});
                Check(list.Count==(ok?1:0),key+" turret "+d);
                Check((bool)request.Invoke(null,new object[]{slot,owner,target})==ok,key+" station "+d);
                Check((bool)commit.Invoke(null,new object[]{launcher,owner,target})==ok,key+" commit "+d);
            }else{
                Check((bool)direct.Invoke(null,new object[]{launcher,owner,target})==ok,key+" direct "+d);
                if(key==Catalog.Moskit){
                    var ctrl=new SarychController{ship=owner,sensor=new Radar()};
                    Check((bool)typeof(SarychController).GetMethod("Sea",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(ctrl,new object[]{target})==ok,key+" list");
                }else{
                    var ctrl=new Cruiser{ship=owner};
                    var bank=new LaunchBank{surface=true,launcher=launcher};
                    Check((bool)typeof(Cruiser).GetMethod("Allowed",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(ctrl,new object[]{bank,target})==ok,key+" list");
                }
            }
        }
        if(key!=Catalog.Harpoon)return;
        foreach(Unit other in new Unit[]{new GroundVehicle(),new Building(),new Aircraft(),new Missile(),new Ship{disabled=true}}){
            other.transform.position=Vector3.forward*5000;
            var list=new List<Unit>{other,target};
            select.Invoke(null,new object[]{mount,list,null});
            Check(list.Count==1 && list[0]==target,"CG-47 ship filter");
            Check(!(bool)request.Invoke(null,new object[]{slot,owner,other}) && !(bool)commit.Invoke(null,new object[]{launcher,owner,other}),"Harpoon blocked target");
            var item=new Missile();item.definition.jsonKey=key;
            Check(!BunkerUnitReference.Prefix(item,other) && BunkerUnitReference.Prefix(item,target),"retarget");
            Unit resolved=other;
            MissionSeekerReady.Prefix(item,ref resolved);
            Check(!resolved,"saved target");
        }
    }
    static void Guns(string key,int first,float length){
        var owner=new Ship();owner.definition.jsonKey=key;
        Check(Math.Abs(Mk45Card.VisualLength(owner)-length)<.00001f,key+" effect anchor");
        for(int i=first;i<=first+1;i++){
            var mount=new Turret{owner=owner,transform=new Transform()};
            var m=mount.gameObject.AddComponent<NativeMount>();
            m.displayOrder=i;m.weapon=new Gun{info=new Info{name=Mk45Card.TicoAsset}};
            Unit inside=new Missile(),outside=new Missile(),plane=new Aircraft();
            inside.transform.position=Vector3.right*5000;
            outside.transform.position=Vector3.right*5001;
            plane.transform.position=Vector3.right*6000;
            var list=new List<Unit>{inside,outside,plane};
            if(key==Catalog.Kidd)KiddChooseTarget.Prefix(mount,list);
            else typeof(TicoSlotFilter).GetMethod("Prefix",Hook).Invoke(null,new object[]{mount,list,null});
            Check(list.Count==2 && list[0]==inside && list[1]==plane,"Mk 45 "+key+" slot "+i);
        }
    }
    internal static void Run(){
        Speed(Catalog.Tico,32.5f);Speed(Catalog.Bunker,32.5f);Speed(Catalog.Kidd,30f);
        Speed(Catalog.Atlant,32.5f);Speed(Catalog.Orlan,31f);Speed(Catalog.Sarych,32.7f);Speed("stock",0);
        Console.WriteLine("PASS: six speed cards, speed limits in m/s, vertical motion, stock templates, disabled and remote ships.");
        Guns(Catalog.Tico,3,6.858f);Guns(Catalog.Bunker,6,7.874f);Guns(Catalog.Kidd,3,6.858f);
        Console.WriteLine("PASS: six Mk 45 visual anchors and separate 5 km game limit for missile objects.");
        Card(Catalog.TomC,Catalog.Bunker,15000,new Building());
        Card(Catalog.TomB,Catalog.Bunker,10000,new Ship());
        Card(Catalog.Harpoon,Catalog.Tico,2000,new Ship());
        Card(Catalog.Granit,Catalog.Orlan,10000,new Ship());
        Card(Catalog.Bazalt,Catalog.Atlant,10000,new Ship());
        Card(Catalog.Moskit,Catalog.Sarych,8000,new Ship());
        Console.WriteLine("PASS: six minimum-distance boundaries and Harpoon ship-only selection, commands and saved targets.");
    }
}
