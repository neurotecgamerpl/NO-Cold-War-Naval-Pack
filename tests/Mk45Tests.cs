using System;
using System.Reflection;
using System.Linq;
using UnityEngine;
using ColdWarNaval;

internal static class Mk45Tests {
    static void Check(bool state,string note){
        if(!state)throw new Exception("CG-47/52 127 mm card "+note);
    }
    static readonly MethodInfo Fire=typeof(AtlantGunTrigger).GetMethod("Prefix",BindingFlags.Static|BindingFlags.NonPublic);
    static bool Trigger(Gun gun,Unit target,ref Unit stored){
        var args=new object[]{gun,target,stored};
        bool valid=(bool)Fire.Invoke(null,args);
        stored=(Unit)args[2];
        return valid;
    }
    internal static void Run(){
        var original=new Info{targetRequirements=new Req{minRange=300,maxRange=5000,maxAltitude=600,maxSpeed=30},
                              effectiveness=new RoleIdentity{antiSurface=.86f,antiRadar=.25f}};
        var light=new Info{targetRequirements=new Req{maxRange=2000,maxAltitude=7000,maxSpeed=2000},
                           effectiveness=new RoleIdentity{antiAir=.7f,antiMissile=.9f}};
        foreach(string key in new[]{Catalog.Tico,Catalog.Bunker,Catalog.Kidd}){
            var card=new Info{targetRequirements=original.targetRequirements,effectiveness=original.effectiveness};
            var owner=new Ship();
            owner.definition.jsonKey=key;
            float max=key==Catalog.Bunker?36000f:23000f;
            Mk45Card.Apply(card,light,owner);
            Check(card.fireInterval==3f && card.description.Contains("20 RPM"),"card interval and description");
            Check(original.fireInterval==0f && light.fireInterval==0f,"other cards unchanged");
            foreach(float inherited in new[]{7f,70f}){
                var mount=new Gun{attachedUnit=owner,info=card,fireRate=inherited,fireInterval=60f/inherited};
                Mk45Card.ApplyRate(mount);
                Check(mount.fireRate==20f && mount.fireInterval==card.fireInterval &&
                      60f/mount.fireRate==3f,"each Mk 45 must override its donor and match Gun.Awake");
            }
            Check(card.description.Contains("100 m to "+(int)(max/1000f)+" km") && original.description==null,"game text");
            var req=card.targetRequirements;
            var roles=card.effectiveness;
            Check(req.minRange==100f && req.maxRange==max && req.maxAltitude==7000f && req.maxSpeed==2000f,"limits");
            Check(roles.antiAir==1f && roles.antiMissile==1f && roles.antiSurface==.86f && roles.antiRadar==.25f,"roles");
            Check(original.targetRequirements.minRange==300f && original.targetRequirements.maxRange==5000f &&
                  original.effectiveness.antiAir==0f && original.effectiveness.antiMissile==0f &&
                  light.targetRequirements.maxRange==2000f && light.effectiveness.antiAir==.7f && light.effectiveness.antiMissile==.9f,"donor isolation");
            var gun=new Gun{attachedUnit=owner,info=card};
            var guard=gun.gameObject.AddComponent<DeckGunClearance>();
            guard.mk45=true;
            guard.ship=owner;
            guard.barrel=new Transform();
            guard.muzzles=new[]{new Transform()};
            guard.hull=new MeshFilter[0];
            Unit stored=null;
            foreach(Unit target in new Unit[]{new Aircraft(),new Missile(),new Ship(),new Aircraft(),new GroundVehicle(),new Missile(),new Building()}){
                target.transform.position=new Vector3(100,0,0);
                Check(Trigger(gun,target,ref stored),"minimum included");
                Check(stored==((target is Aircraft || target is Missile)?target:null),"native proximity reference");
                float cap=target is Missile?5000f:max;
                target.transform.position=new Vector3(0,0,cap);
                Check(Trigger(gun,target,ref stored),"maximum included");
                target.transform.position=new Vector3(0,0,cap+1);
                Check(!Trigger(gun,target,ref stored),"above maximum");
                target.transform.position=new Vector3(99,0,0);
                Check(!Trigger(gun,target,ref stored),"below minimum");
            }
            var middle=new Aircraft();
            middle.transform.position=Vector3.right*25000;
            Check(Trigger(gun,middle,ref stored)==(key==Catalog.Bunker),"different 25 km result");
            var life=typeof(NavalShellRange).GetMethod("Prefix",BindingFlags.Static|BindingFlags.NonPublic);
            object[] args={card,new Vector3(1000,0,0),4f};
            life.Invoke(null,args);
            Check((float)args[2]==(key==Catalog.Bunker?4f:23f),"isolated CG-47 BulletSim preset");
            var invalid=new Missile{disabled=true};
            invalid.transform.position=new Vector3(200,0,0);
            stored=new Aircraft();
            Check(!Trigger(gun,invalid,ref stored) && stored==null,"disabled game unit");
            stored=new Aircraft();
            Check(Trigger(gun,null,ref stored) && stored==null,"untargeted reset");
            var saved=new Missile();
            stored=saved;
            owner.LocalSim=false;
            Check(Trigger(gun,new Ship(),ref stored) && stored==saved,"remote replica untouched");
            owner.LocalSim=true;
            guard.mk45=false;
            Check(Trigger(gun,new Ship(),ref stored) && stored==saved,"other gun untouched");
        }
        CheckSlots();
        // Kidd's two rails also carry Harpoons, creating extra native stations.
        // The range filter must follow the fitted gun instead of its slot number.
        var kiddTurret=new Turret{transform=new Transform()};
        var marker=kiddTurret.gameObject.AddComponent<NativeMount>();
        var units=new System.Collections.Generic.List<Unit>{new Ship(),new Aircraft()};
        units[0].transform.position=Vector3.right*1000f;
        units[1].transform.position=Vector3.right*27000f;
        marker.weapon=new Gun{info=new Info()};
        Check(!Mk45Card.FilterKidd(kiddTurret,units) && units.Count==2,"DDG-993 CIWS retains its own candidate list");
        marker.weapon.info.name=Mk45Card.TicoAsset;
        Check(Mk45Card.FilterKidd(kiddTurret,units) && units.Count==1,"DDG-993 Mk45 uses CG-47 target bounds");
        Console.WriteLine("PASS: CG-47, CG-52 and DDG-993 Mk 45, 20 RPM per mount, 3 s game and card intervals, 23/36 km ranges, both air tags, stock proximity reference, surface reset, donors and replicas.");
    }
    static void CheckSlots(){
        var ship=new Ship();
        ship.definition.jsonKey=Catalog.Tico;
        var hook=typeof(TicoSlotFilter).GetMethod("Prefix",BindingFlags.NonPublic|BindingFlags.Static);
        foreach(int slot in new[]{2,3,4,5,6}){
            var turret=new Turret{owner=ship,transform=new Transform{position=new Vector3(20,30,40)}};
            turret.gameObject.AddComponent<NativeMount>().displayOrder=slot;
            Unit[] source={new Aircraft(),new Missile(),new Ship(),new Aircraft(),new Missile(),null};
            float[] distances={99,100,23000,23001,500};
            for(int i=0;i<distances.Length;i++)
                source[i].transform.position=turret.transform.position+Vector3.right*distances[i];
            foreach(bool replica in new[]{false,true}){
                ship.LocalSim=!replica;
                var list=source.ToList();
                hook.Invoke(null,new object[]{turret,list,null});
                var expected=!replica && (slot==3 || slot==4)?new Unit[]{source[1],source[2],source[4]}:source;
                Check(list.SequenceEqual(expected),"host list and unmodified neighbours");
            }
        }
    }
}
