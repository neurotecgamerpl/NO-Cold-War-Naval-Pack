using System;
using System.Reflection;
using ColdWarNaval;
using UnityEngine;

internal static class ContactTests {
    private static void Check(bool test,string message){if(!test)throw new Exception(message);}
    private static void Patch(Type type,string name,params object[] args){
        type.GetMethod(name,BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,args);
    }
    internal static void Run(){
        foreach(var key in new[]{"cwnp_9M33M",Catalog.Osa,Catalog.Fort,"untouched",null}){
            object[] arguments={key};
            Patch(typeof(LegacyOsaPrefab),"Prefix",arguments);
            Check((string)arguments[0]==(key=="cwnp_9M33M"?Catalog.Osa:key),"saved prefab key redirection");
        }
        var ship=new Ship{NetworkHQ=new FactionHQ(),persistentID=new PersistentID{id=77}};
        ship.transform.position=new Vector3(8590,0,0);
        UnitRegistry.named.Add("destination",ship);
        foreach(var key in new[]{Catalog.Bazalt,Catalog.Granit,Catalog.Harpoon,"AShM1","unrelated"}){
            foreach(bool started in new[]{true,false}){
                var round=new Missile{NetworkHQ=new FactionHQ()};
                round.definition.jsonKey=key;
                var optical=round.gameObject.AddComponent<OpticalSeekerCruiseMissile>();
                if(started)optical.terrainClearVector=Vector3.forward*1000f;
                Patch(typeof(MissionSeekerReady),"Postfix",round,true);
                Check(round.setAimCount==0,"ordinary launch has no mission marker");
                Patch(typeof(SavedCruiseTarget),"Postfix",round,"","");
                Check(round.GetComponent<MissionCruiseTarget>()==null,"no explicit destination");
                Patch(typeof(SavedCruiseTarget),"Postfix",round,"destination","");
                if(key=="unrelated"){Check(round.GetComponent<MissionCruiseTarget>()==null,"other prefab unchanged");continue;}
                if(!started)Check(round.setAimCount==0,"wait for native initialization");
                Patch(typeof(MissionSeekerReady),"Postfix",round,true);
                Check(round.targetID==ship.persistentID && ReferenceEquals(optical.targetUnit,ship),"mission target resolved");
                Check(round.lastAim.x==8590 && optical.knownPos.x==8590 && optical.aimPos.x==8590,"missing HQ track uses named mission position");
                ship.transform.position=new Vector3(9580,0,0);
                Patch(typeof(MissionSeekerReady),"Postfix",round,true);
                Check(round.setAimCount==1 && round.lastAim.x==8590,"position seeded once only");
                ship.transform.position=new Vector3(8590,0,0);
            }
        }
        var delayed=new Missile{NetworkHQ=new FactionHQ()};
        delayed.definition.jsonKey=Catalog.Bazalt;
        delayed.gameObject.AddComponent<OpticalSeekerCruiseMissile>().terrainClearVector=Vector3.forward*1000f;
        Patch(typeof(SavedCruiseTarget),"Postfix",delayed,"late target","");
        Check(delayed.setAimCount==0 && !delayed.targetID.IsValid,"mission ship not loaded yet");
        var marker=delayed.GetComponent<MissionCruiseTarget>();
        var retry=typeof(MissionCruiseTarget).GetMethod("WaitForMissionUnits",BindingFlags.NonPublic|BindingFlags.Instance);
        var routine=(System.Collections.IEnumerator)retry.Invoke(marker,null);
        Check(routine.MoveNext(),"mission lookup yields between attempts");
        UnitRegistry.named.Add("late target",ship);
        Check(!routine.MoveNext() && delayed.setAimCount==1 && delayed.targetID==ship.persistentID,"ship loaded after the missile");
        var laserTarget=new Missile();
        foreach(var key in new[]{Catalog.Bazalt,"AShM1"}){
            laserTarget.definition.jsonKey=key;
            BazaltLaser.Apply(laserTarget,0,40,1,80,0,default(PersistentID));
            Check(laserTarget.blast==(key==Catalog.Bazalt?20:40) && laserTarget.heat==(key==Catalog.Bazalt?40:80),"laser hit correctly scoped");
        }
        var owner=new Ship{NetworkHQ=new FactionHQ()};owner.definition.jsonKey=Catalog.Atlant;
        var fort=new Missile{owner=owner};fort.definition.jsonKey=Catalog.Fort;
        var target=new Missile{NetworkHQ=ship.NetworkHQ,persistentID=ship.persistentID};
        var radar=new Radar{attached=owner};
        object[] args={fort,target,radar,null,-10f};
        Patch(typeof(RestoreFortContact),"Prefix",args);
        Check(args[3]==null,"no fresh radar observation");
        radar.detectedTargets.Add(target);radar.jammed=true;
        Patch(typeof(RestoreFortContact),"Prefix",args);
        Check(args[3]==null,"jammed radar cannot restore");
        radar.jammed=false;fort.targetID=new PersistentID{id=34};
        Patch(typeof(RestoreFortContact),"Prefix",args);
        Check(args[3]==null,"new assignment preserved");
        fort.targetID=default(PersistentID);
        Patch(typeof(RestoreFortContact),"Prefix",args);
        Check(ReferenceEquals(args[3],target.transform) && !fort.targetID.IsValid,"native game can reassess original contact without forcing a lock");
        UnitRegistry.named.Clear();
        Console.WriteLine("PASS: named mission targets, both spawn orders, unmodified ordinary launch, radar contact recovery, laser hit isolation.");
    }
}
