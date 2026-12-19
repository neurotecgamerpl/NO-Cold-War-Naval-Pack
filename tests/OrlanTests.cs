using System;
using System.Linq;
using System.Reflection;
using UnityEngine;
using ColdWarNaval;

partial class Run {
    static Cruiser OrlanStub(bool host){
        var s=new Ship{NetworkHQ=new FactionHQ(),IsServer=host,LocalSim=host};
        s.definition.jsonKey=Catalog.Orlan;
        var c=new Cruiser{ship=s,transform=s.transform,volna=new Radar(),volna2=new Radar(),
            dome=Tr(s),dome2=Tr(s),fore=Tr(s),aft=Tr(s),bow=Bank(s,true),stern=Bank(s,false)};
        s.gameObject.children.Add(c);
        var main=new Info{shortName="AK-100 100 mm"};
        var small=new Info{shortName="AK-630"};
        for(int i=0;i<10;i++)Mount(s,new Weapon{ammo=120,info=i<2?main:small},"Gun mount "+i);
        var port=Osa(s,0);
        Osa(s,1).launcher.info=port.launcher.info;
        Call(c,"Awake");
        c.volna2.guidedMissiles=new System.Collections.Generic.List<Missile>();
        Call(c,"Start");
        LiveLoadout.Ensure(s,true);LiveLoadout.Ensure(s,true);
        Check(c.ReadyForDisplay() && s.weaponStations.Count==14,"Orlan station order and count");
        Check(s.weaponStations[0].FullAmmo==20 && s.weaponStations[1].FullAmmo==96 &&
            s.weaponStations[12].FullAmmo==20 && s.weaponStations[13].FullAmmo==20,"Orlan magazines");
        Check(s.weaponStations.Where((w,j)=>w.Number!=j || w.OwnerUnit!=s).Count()==0,"station indexing");
        Check(s.weaponStations.GroupBy(w=>w.WeaponInfo).Count()==5,"Orlan display groups");
        c.bow.launcher.record=c.Spawned;
        c.stern.launcher.record=(m,t)=>{
            var before=c.SourceFor(m);
            c.Spawned(m,t);
            Check(before==c.SourceFor(m),"same source on both sides of spawn callback");
        };
        return c;
    }
    static void OrlanTests(){
        var enemy=new FactionHQ();
        for(int off=0;off<4;off++){
            Time.time=0;
            var c=OrlanStub(true);
            if((off&1)!=0)c.volna.jammed=true;
            if((off&2)!=0)c.dome2.gameObject.SetActive(false);
            for(int i=0;i<16;i++){
                var a=new Aircraft{NetworkHQ=enemy,persistentID=new PersistentID{id=i+1}};
                a.transform.position=new Vector3(i*128,1000,9000);
                c.volna.detectedTargets.Add(a);c.volna2.detectedTargets.Add(a);
            }
            for(int i=0;i<=600;i++)Step(c,i*.05f);
            var active=c.stern.launcher.rounds;
            int first=(off&1)==0?6:0,second=(off&2)==0?6:0;
            Check(active.Count==first+second && active.Select(m=>m.targetID.id).Distinct().Count()==active.Count,
                  "no duplicate entries, maximum six per active display");
            Check(active.Count(m=>c.SourceFor(m)==c.volna)==first && active.Count(m=>c.SourceFor(m)==c.volna2)==second,
                  "independent Top Dome slots");
            if(off==0){
                active[1].disabled=true;
                for(int i=601;i<=700;i++)Step(c,i*.05f);
                Check(active.Count==13 && c.SourceFor(active.Last())==c.volna2,"recycle a released slot");
            }
        }
        var hull=OrlanStub(true);
        var actor=new Missile{owner=hull.ship};
        actor.gameObject.children.Add(actor);
        var pose=actor.gameObject.AddComponent<BazaltDisplay>();
        pose.visual=new Transform();pose.fins=new Transform();
        pose.transform=actor.transform;
        pose.emergence=10f+BazaltDisplay.StandOff;
        pose.OnEnable();
        Check(pose.Attach(hull.bow),"Granit hatch match");
        float last=-11f;
        for(int i=0;i<184;i++){
            float z=i*.1f;
            actor.transform.position=new Vector3(0,0,z);
            pose.LateUpdate();
            if(i==0)Check(Math.Abs(pose.visual.position.z+pose.emergence)<.0001f,"nose at hatch");
            Check(actor.transform.position.z==z && pose.visual.position.z>=last && pose.visual.position.z<=z+.0001f,
                  "visual motion is forward, isolated from actor");
            last=pose.visual.position.z;
        }
        pose.OnDisable();
        Check(pose.fins.localScale.x==1 && pose.visual.localPosition.sqrMagnitude==0,"reset after reuse");
        Console.WriteLine("PASS: Granit visual emergence, actor isolation and pooled reset.");
        var dest=new Ship{NetworkHQ=enemy};
        foreach(var bank in new[]{hull.bow,hull.stern}){
            int count=bank.surface?20:96;
            for(int j=0;j<count;j++){
                float now=j*12;
                Check(bank.Begin(dest,now),"fresh hatch");
                bank.Animate(now+bank.Duration+.01f);
                int leaf=j%bank.ports.Length;
                float full=bank.surface?(leaf%4<2?90f:-90f):102f;
                Check(bank.front[leaf].localRotation.angle==full,"open pose "+leaf);
                bank.Advance(hull.ship,true,now+bank.Duration+.01f);
                bank.Animate(now+bank.Duration+2f);
                Check(bank.front[leaf].localRotation.angle==0,"closed pose "+leaf);
                Check(bank.launcher.fired[j]==j%bank.ports.Length,"all hatch indices used");
            }
            Check(bank.launcher.ammo==0 && bank.left.All(n=>n==0) && !bank.Begin(dest,5000),"clean empty state");
        }
        var part=Bank(hull.ship,true);part.launcher.ammo=1;part.Initialize(hull.ship);
        Check(part.cursor==19 && part.loaded.Count(t=>t.gameObject.activeSelf)==1,"saved Orlan with one remaining");
        var client=OrlanStub(false);
        var cue=typeof(RemoteDoorCue).GetMethod("Prefix",BindingFlags.Static|BindingFlags.NonPublic);
        Action<int> send=k=>Check(!(bool)cue.Invoke(null,new object[]{client.ship,client.bow.station.Number,k}),"accepted last door cue");
        Time.time=0;send(-119);
        Step(client,client.bow.Duration+.01f);
        Check(client.bow.front[19].localRotation.angle==-90,"replica opens last Granit");
        send(-219);
        Check(!client.bow.loaded[19].gameObject.activeSelf && client.bow.launcher.ammo==20,"replica has no second firing");
        Check((bool)cue.Invoke(null,new object[]{client.ship,client.bow.station.Number,-120}),"out of range ignored");
        Console.WriteLine("PASS: Orlan 14 stations, 5 UI groups, 12/6/6/0 contacts, saved ammo, 20 + 96 cell cycles and replica cues.");
    }
}
