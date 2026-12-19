using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using ColdWarNaval;
using UnityEngine;

internal static class KiddIntegrationTests {
    private const BindingFlags Hook = BindingFlags.Static | BindingFlags.NonPublic;
    private static readonly MethodInfo Spawn = typeof(MissileCreated).GetMethod("Postfix", Hook);
    private static readonly MethodInfo Remote = typeof(RemoteDoorCue).GetMethod("Prefix", Hook);
    private static readonly MethodInfo Tick = typeof(Ticonderoga).GetMethod("FixedUpdate", BindingFlags.Instance | BindingFlags.NonPublic);
    private static readonly int[] StartCounts = { 18,18,8,200,200,1000,1000,6,6 };

    private static void Check(bool condition, string note) {
        if (!condition) throw new Exception("DDG-993: " + note);
    }

    private static Ship Create(out Ticonderoga control) {
        var ship = new Ship { NetworkHQ=new FactionHQ(), persistentID=new PersistentID {id=71} };
        ship.definition.jsonKey=Catalog.Kidd;
        control=ship.gameObject.AddComponent<Ticonderoga>();
        control.ship=ship;
        control.sensor=new Radar {attached=ship};
        var info=new[] {new Info(),new Info(),new Info(),new Info()};
        int[] group={0,0,1,2,2,3,3,1,1};
        info[1].targetRequirements=new Req {minRange=2000, maxRange=185200};
        control.mounts=new Turret[9];
        for (int i=0;i<control.mounts.Length;i++) {
            var turret=new Turret {owner=ship, transform=new Transform()};
            var marker=turret.gameObject.AddComponent<NativeMount>();
            marker.displayOrder=i;
            marker.capacity=StartCounts[i];
            marker.owner=ship;
            if (i<3 || i>=7) {
                var launcher=turret.gameObject.AddComponent<MissileLauncher>();
                string key=i<2?Catalog.Standard:Catalog.Harpoon;
                launcher.key=key;
                launcher.missile=new MissileDefinition {jsonKey=key};
                launcher.record=(round,target)=>{
                    round.owner=ship;
                    Spawn.Invoke(null,new object[]{round,target,ship});
                };
                marker.weapon=launcher;
            } else marker.weapon=turret.gameObject.AddComponent<Gun>();
            marker.weapon.info=info[group[i]];
            marker.weapon.ammo=StartCounts[i];
            turret.gameObject.children.Add(turret);
            ship.gameObject.children.Add(marker);
            turret.slots=new[] {new WeaponStation(ship,false,false,false,false)};
            control.mounts[i]=turret;
        }
        LiveLoadout.Ensure(ship,true);
        return ship;
    }

    private static bool Attempt(Ship ship,int slot,Unit target,bool fire) {
        var launcher=(MissileLauncher)ship.weaponStations[slot].Weapons[0];
        KiddFire.State state;
        bool accepted=KiddFire.Prefix(launcher,ship,target,out state);
        try {
            if (accepted && fire)
                launcher.Fire(ship,target,Vector3.zero,ship.weaponStations[slot],default(GlobalPosition));
        } finally { KiddFire.Finalizer(launcher,state); }
        return accepted;
    }

    private static Unit[] Select(Ticonderoga ctrl,int slot,params Unit[] candidates) {
        var list=new List<Unit>(candidates);
        KiddChooseTarget.Prefix(ctrl.mounts[slot],list);
        return list.ToArray();
    }

    internal static void Run() {
        Time.time=0f;
        UnitRegistry.allUnits.Clear();
        Ticonderoga ctrl;
        var ship=Create(out ctrl);
        var slots=ship.weaponStations;
        Check(ship.GetComponent<Cruiser>()==null && slots.Select(s=>s.Ammo).SequenceEqual(StartCounts),"native station order and capacities");
        Check(slots.Select(s=>s.WeaponInfo).Distinct().Count()==4 && slots.All(s=>s.Weapons.Count==1),"four HUD groups and individual native ammo records");
        var enemy=new FactionHQ();
        var surface=new Ship {NetworkHQ=enemy,persistentID=new PersistentID{id=10}};
        surface.transform.position=Vector3.forward*2000f;
        var air=Enumerable.Range(0,4).Select(n=>new Aircraft {NetworkHQ=enemy,persistentID=new PersistentID{id=20+n}}).ToArray();
        foreach (var t in air.Cast<Unit>().Concat(new[]{(Unit)surface})) {
            ship.NetworkHQ.known.Add(new TrackingInfo{unit=t});
            ctrl.sensor.detectedTargets.Add(t);
        }
        surface.transform.position=Vector3.forward*1999f;
        Check(Select(ctrl,2,surface).Length==0 && Select(ctrl,7,surface).Length==0,"Kidd minimum range on deck and rail");
        Check(!Attempt(ship,2,surface,false) && !Attempt(ship,7,surface,false),"Kidd near unit final check");
        surface.transform.position=Vector3.forward*2000f;
        Check(Select(ctrl,0,air[0],surface).Length==0 && Select(ctrl,7,air[0],surface).SequenceEqual(new Unit[]{surface}),"forward shared rail filters");
        Check(Select(ctrl,8,surface).Length==0 && Select(ctrl,1,surface,air[0]).SequenceEqual(new Unit[]{air[0]}),"aft shared rail filters");
        Check(Select(ctrl,2,air[0],surface).SequenceEqual(new Unit[]{surface}),"fixed deck sockets independent");
        Check(!Attempt(ship,0,air[0],true) && !Attempt(ship,8,surface,true) && !Attempt(ship,1,surface,true),"blocked native shots do not debit");
        Check(Attempt(ship,7,surface,true) && Attempt(ship,2,surface,true),"rail and deck can debit independently");
        Check(slots[7].Ammo==5 && slots[2].Ammo==7 && slots[8].Ammo==6,"independent Harpoon inventory");
        Check(Attempt(ship,1,air[0],true) && !Attempt(ship,1,air[0],true),"spawn routes to the RIM roster");
        Check(Attempt(ship,1,air[1],true),"second channel");
        Time.time=9;
        Check(!Attempt(ship,1,air[2],false),"third simultaneous RIM denied after regular reload");
        ((MissileLauncher)slots[1].Weapons[0]).rounds[0].disabled=true;
        Check(Attempt(ship,1,air[2],false) && Attempt(ship,1,air[2],false),"released and dry-attempt slots reusable");
        // NO's faction query omits a contact until its tracking record is precise.
        // A newly published onboard radar contact must still switch both rails.
        ship.NetworkHQ.known.RemoveAll(k=>k.unit==surface);
        surface.transform.position=new Vector3(100001f,0f,0f);
        Time.time=10; Tick.Invoke(ctrl,null);
        Check(!Attempt(ship,8,surface,true) && !Attempt(ship,1,air[2],true) && Attempt(ship,2,surface,false),"role change blocks only the switching physical rail");
        Time.time=25.999f;
        Check(!Attempt(ship,8,surface,true),"closed before entire change duration");
        Time.time=26;
        Check(Attempt(ship,8,surface,true) && !Attempt(ship,1,air[2],false),"dual Harpoon through native commit");
        surface.disabled=true; Time.time=86.01f; Tick.Invoke(ctrl,null);
        Time.time=102.02f; Tick.Invoke(ctrl,null);
        Check(Attempt(ship,0,air[2],false) && Attempt(ship,1,air[2],false),"both native rails return to RIM after idle");
        Check(!Attempt(ship,7,surface,false) && !Attempt(ship,8,surface,false),"retired Harpoon stations blocked");
        int[] partial=slots.Select(s=>s.Ammo).ToArray();
        var spare=new WeaponStation(ship,false,false,false,false);
        spare.Weapons.Add(new Weapon());
        slots.Clear();
        slots.Add(spare);
        ctrl.mounts=null;
        LiveLoadout.Ensure(ship,true);
        Check(slots.Count==10 && slots[9]==spare && slots.Take(9).Select(s=>s.Ammo).SequenceEqual(partial),"rebuild preserves native counts and unrelated slots");
        foreach(int i in new[]{0,1,2,7,8})
            Check(((MissileLauncher)slots[i].Weapons[0]).currentCell==(StartCounts[i]-partial[i])%(i==2?8:2),"local socket resume for station "+i);
        UnitRegistry.named["test-kidd-save-owner"]=ship;
        var restored=new Missile {definition=new Definition{jsonKey=Catalog.Standard},targetID=air[3].persistentID};
        var saved=typeof(SavedCruiseTarget).GetMethod("Postfix",Hook);
        saved.Invoke(null,new object[]{restored,null,"test-kidd-save-owner"});
        saved.Invoke(null,new object[]{restored,null,"test-kidd-save-owner"});
        Check(!Attempt(ship,0,air[2],false),"saved incoming actor consumes remaining channel by ship name");
        ((MissileLauncher)slots[1].Weapons[0]).rounds[1].disabled=true;
        Check(Attempt(ship,0,air[2],false),"duplicate saved callback retains exactly one actor");
        UnitRegistry.named.Remove("test-kidd-save-owner");
        ship.IsServer=false; ship.LocalSim=false;
        var unchanged=Select(ctrl,0,air[0],surface);
        Check(unchanged.Length==2,"passive network replica");
        var snapshot=new KiddVisual(KiddRound.Rim).Snapshot(Time.time);
        Check(!(bool)Remote.Invoke(null,new object[]{ship,(byte)1,snapshot}),"reserved remote snapshot intercepted");
        Check((bool)Remote.Invoke(null,new object[]{ship,(byte)1,5}),"ordinary remote messages stay native");
        UnitRegistry.allUnits.Clear();
        Time.time=0f;
        Console.WriteLine("PASS: Kidd native station rebinding, restored counts, target selection, role-gated fire, synchronous spawns, two RIM channels, deck independence and remote cues.");
    }
}
