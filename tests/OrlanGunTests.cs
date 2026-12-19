using System;
using System.Linq;
using System.Reflection;
using UnityEngine;
using ColdWarNaval;

internal static class OrlanGunTests {
    const BindingFlags Hook=BindingFlags.NonPublic|BindingFlags.Static;
    static readonly MethodInfo Fire=typeof(AtlantGunTrigger).GetMethod("Prefix",Hook);
    static readonly MethodInfo Update=typeof(AtlantGunBurst).GetMethod("Prefix",Hook);
    static readonly MethodInfo Filter=typeof(TicoSlotFilter).GetMethod("Prefix",Hook);
    static void Check(bool state,string note){
        if(!state)throw new Exception("Orlan AK-100 "+note);
    }
    static bool Trigger(Gun gun,Unit target){
        return (bool)Fire.Invoke(null,new object[]{gun,target,null});
    }
    static int Tick(Gun gun){
        var args=new object[]{gun,0};
        Update.Invoke(null,args);
        return (int)args[1];
    }
    static void CheckLimits(Ship owner,Gun gun,Info light,Vector3 origin){
        var guard=gun.gameObject.AddComponent<DeckGunClearance>();
        guard.ship=owner;
        guard.ak100=true;
        guard.barrel=new Transform{position=origin};
        guard.muzzles=new[]{new Transform{position=origin}};
        guard.hull=new MeshFilter[0];
        foreach(Unit target in new Unit[]{new Ship(),new Aircraft(),new GroundVehicle(),new Missile()}){
            float max=target is Missile?5000f:21000f;
            foreach(float distance in new[]{99f,100f,101f,4999f,5000f,5001f,20999f,21000f,21001f}){
                target.transform.position=origin+Vector3.right*distance;
                bool allowed=distance>=100f && distance<=max;
                Check(Trigger(gun,target)==allowed,target.GetType().Name+" boundary "+distance);
            }
            target.transform.position=origin+Vector3.forward*max;
            Check(Trigger(gun,target) && Tick(gun)==0,"within range on update");
            target.transform.position+=Vector3.up*300f;
            Check(Tick(gun)==2 && !Trigger(gun,target),"recheck 3D distance on update");
        }
        var lost=new Missile{disabled=true};
        lost.transform.position=origin+Vector3.forward*200f;
        Check(!Trigger(gun,null) && !Trigger(gun,lost),"missing or disabled unit");

        // The native Orlan mount has no CG-47 display order. Deliberately
        // separate its transform from the individual gun's origin.
        var turret=new Turret{owner=owner,transform=new Transform{position=origin-Vector3.right*12f}};
        var mount=turret.gameObject.AddComponent<NativeMount>();
        mount.owner=owner;
        mount.weapon=gun;
        var items=new Unit[]{new Missile(),new Ship(),new Missile(),new Aircraft(),new Ship(),new Missile(),null,lost};
        float[] distances={5001,100,5000,21000,21001,99};
        for(int i=0;i<distances.Length;i++)items[i].transform.position=origin+Vector3.right*distances[i];
        Unit[] valid={items[1],items[2],items[3]};
        Action<Unit[]> expect=ordered=>{
            var candidates=items.ToList();
            Filter.Invoke(null,new object[]{turret,candidates,null});
            Check(candidates.SequenceEqual(ordered),"candidate order, origin or scope");
        };
        expect(valid);
        owner.IsServer=false;
        expect(items);
        owner.IsServer=true;
        owner.LocalSim=false;
        expect(items);
        Check(Trigger(gun,items[0]),"replicated event untouched");
        owner.LocalSim=true;
        mount.weapon=new Gun{attachedUnit=owner,info=light};
        expect(items);
        mount.weapon=new MissileLauncher{attachedUnit=owner};
        expect(items);
        mount.weapon=gun;
        guard.barrel=null;
        turret.transform.position=origin;
        expect(valid);
    }
    internal static void Run(){
        var ship=new Ship();
        ship.definition.jsonKey=Catalog.Orlan;
        var card=new Info{targetRequirements=new Req{minRange=20,maxRange=4200},
            fireInterval=4f,effectiveness=new RoleIdentity{antiSurface=.87f}};
        var light=new Info{name="cwnp_AK-630",fireInterval=.05f,
            targetRequirements=new Req{maxRange=2000,maxAltitude=7000,maxSpeed=1600},
            effectiveness=new RoleIdentity{antiMissile=.8f}};
        Ak100Card.Apply(card,light);
        Check(card.name==Ak100Card.Asset && card.fireInterval==1.2f &&
            card.description.Contains("50 RPM") && card.description.Contains("100 RPM") &&
            card.description.Contains("100 m") && card.description.Contains("21 km") &&
            card.description.Contains("5 km"),"HUD");
        Check(card.targetRequirements.minRange==100f && card.targetRequirements.maxRange==21000f &&
            card.effectiveness.antiMissile>0f && card.effectiveness.antiSurface==.87f,"slot settings");
        int total=0;
        foreach(int i in new[]{0,1}){
            var gun=new Gun{attachedUnit=ship,info=card,fireRate=15f,fireInterval=4f};
            Ak100Card.ApplyCadence(gun);
            Check(gun.fireRate==50f && gun.fireInterval==1.2f && gun.fireInterval==card.fireInterval,"per-turret interval");
            // Count scheduled slots in [0,60) without accumulating float error.
            int slots=0;
            for(int n=0;n*gun.fireInterval<60f;n++)slots++;
            Check(slots==50,"one-minute schedule for turret "+i);
            total+=slots;
            CheckLimits(ship,gun,light,new Vector3(150+i*50,24,-63+i*12));
        }
        Check(total==100,"combined one-minute schedule");
        var other=new Gun{attachedUnit=ship,info=light,fireRate=1200f,fireInterval=.05f};
        Ak100Card.ApplyCadence(other);
        Check(other.fireRate==1200f && other.fireInterval==.05f && light.fireInterval==.05f &&
            light.targetRequirements.maxRange==2000f && light.effectiveness.antiMissile==.8f,"light gun unchanged");
        var alien=new Gun{attachedUnit=new Ship(),info=card,fireRate=12f,fireInterval=5f};
        alien.attachedUnit.definition.jsonKey=Catalog.Atlant;
        Ak100Card.ApplyCadence(alien);
        Check(alien.fireRate==12f && alien.fireInterval==5f,"other ship unchanged");
        var life=typeof(NavalShellRange).GetMethod("Prefix",Hook);
        object[] args={card,new Vector3(1000,0,0),4f};
        life.Invoke(null,args);
        Check((float)args[2]==21f,"21 km BulletSim preset");
        Console.WriteLine("PASS: Orlan AK-100 HUD and two simulated 1.2 s schedules, 50 + 50 slots per minute.");
        Console.WriteLine("PASS: Orlan AK-100 100-21000 m, missiles 100-5000 m, candidate and update checks, replicas and unrelated slots.");
    }
}
