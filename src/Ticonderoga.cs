using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
// Game-object bookkeeping only. Nuclear Option supplies contacts, priorities and shots.
internal sealed class TicoRoster {
    internal const int Capacity=100, Channels=4, Magazine=44, Canisters=8;
    internal const float MaxMapRange=185200f;
    private readonly HashSet<Unit> contacts=new HashSet<Unit>();
    private readonly Dictionary<Unit,Missile> active=new Dictionary<Unit,Missile>();
    private readonly List<Unit> expired=new List<Unit>(Channels);

    internal int Count {get{return contacts.Count;}}
    internal int Occupied {get{return active.Count;}}

    private static bool Valid(Ship owner,Unit item){
        return owner && owner.NetworkHQ && item && !item.disabled && item.NetworkHQ &&
               item.NetworkHQ!=owner.NetworkHQ && item.gameObject.activeInHierarchy;
    }
    internal void Prune(Ship owner){
        expired.Clear();
        foreach(var pair in active){
            var obj=pair.Value;
            if(!obj || obj.disabled || !obj.gameObject.activeInHierarchy ||
               !Valid(owner,pair.Key) || obj.owner!=owner ||
               (obj.targetID.IsValid && obj.targetID!=pair.Key.persistentID))expired.Add(pair.Key);
        }
        foreach(var key in expired)active.Remove(key);
    }

    // Snapshot the list supplied to this turret by the game. The detector's
    // pending job buffer can be empty in both ChooseTarget and Fire.
    internal void Update(Ship owner,List<Unit> published,Unit first,Unit second){
        Prune(owner);
        contacts.Clear();
        foreach(var key in active.Keys)contacts.Add(key);
        // Preserve the other mount's selection if its animation spans frames.
        if(Valid(owner,first))contacts.Add(first);
        if(Valid(owner,second))contacts.Add(second);
        if(published==null)return;
        foreach(var item in published){
            if(contacts.Count==Capacity)break;
            if(Valid(owner,item))contacts.Add(item);
        }
    }

    // These are the player's five game-map bands. Interpolate the UI values
    // directly and clamp outside the card, with no ballistics calculation.
    private static readonly float[] levels={3f,61f,304.8f,914.4f,3048f};
    private static readonly float[] spans={27800f,46300f,74100f,124100f,MaxMapRange};
    internal static float MapRange(float level){
        for(int i=1;i<levels.Length;i++){
            if(level>levels[i])continue;
            float t=Mathf.InverseLerp(levels[i-1],levels[i],level);
            return spans[i-1]+(spans[i]-spans[i-1])*t;
        }
        return MaxMapRange;
    }
    internal bool Available(Ship ship,Unit item){
        if(!Valid(ship,item) || !contacts.Contains(item) || active.Count>=Channels || active.ContainsKey(item))return false;
        float range=MapRange(item.transform.position.y-Datum.LocalSeaY);
        return (item.transform.position-ship.transform.position).sqrMagnitude<=range*range;
    }
    internal void Record(Unit item,Missile instance){
        if(item && instance && active.Count<Channels)active[item]=instance;
    }
}

public sealed partial class Ticonderoga:MonoBehaviour {
    public Ship ship;
    public Radar sensor;
    public Turret[] mounts;
    public Transform[] scanners,screws,displays,dishes,doors,axles,railFrames;
    private readonly TicoRoster roster=new TicoRoster();
    private readonly Mark26Animation[] pairs={new Mark26Animation(),new Mark26Animation()};
    private WeaponStation[] slots=new WeaponStation[7];
    public Transform[] vlsLids;
    private BunkerCovers covers;
    private string Label {get{return LiveLoadout.IsKidd(ship)?"DDG-993":LiveLoadout.IsBunker(ship)?"CG-52":"CG-47";}}
    private bool hostSetup,reported;
    private bool reportedList,reportedSelection,reportedSpawn;
    private float screwAngle;

    private void Awake(){
        if(!ship)ship=GetComponent<Ship>();
        if(!ship)return;
        ship.onInitialize+=Initialize;
        Initialize();
    }
    private void OnDestroy(){if(ship)ship.onInitialize-=Initialize;}
    private void Start(){Ensure(true);}
    private void Initialize(){Ensure(true);}

    private bool Ready(){
        if(!ship || ship.weaponStations.Count<slots.Length || mounts==null || mounts.Length!=slots.Length)return false;
        for(int i=0;i<slots.Length;i++){
            var slot=slots[i];
            if(slot==null || slot.OwnerUnit!=ship || slot.Number!=i || ship.weaponStations[i]!=slot ||
               !slot.WeaponInfo || slot.Weapons==null || slot.Weapons.Count!=1 || !slot.Weapons[0])return false;
        }
        return true;
    }
    internal void Ensure(bool force){
        if(!ship)return;
        bool bunker=LiveLoadout.IsBunker(ship);
        bool kidd=LiveLoadout.IsKidd(ship);
        int expected=kidd?KiddSlots:bunker?BunkerRules.Slots:7;
        if(slots.Length!=expected)slots=new WeaponStation[expected];
        if(!force && Ready())return;
        if(mounts==null || mounts.Length!=slots.Length || mounts.Any(t=>!t)){
            mounts=ship.GetComponentsInChildren<NativeMount>(true).Where(m=>m.displayOrder>=0)
                .OrderBy(m=>m.displayOrder).Select(m=>m.GetComponent<Turret>()).ToArray();
        }
        if(mounts.Length!=slots.Length || mounts.Any(t=>!t))return;
        var ordered=new List<WeaponStation>(slots.Length);
        for(int i=0;i<mounts.Length;i++){
            var turret=mounts[i];
            var marker=turret.GetComponent<NativeMount>();
            if(!marker || !marker.weapon)return;
            marker.owner=ship;
            marker.Repair(turret);
            var slot=turret.GetWeaponStations()[0];
            if(slot.Weapons[0] is MissileLauncher){
                var magazine=(MissileLauncher)slot.Weapons[0];
                int used=Math.Max(0,marker.capacity-magazine.ammo);
                int count=bunker?BunkerRules.Capacity(i):i==2?TicoRoster.Canisters:2;
                Fields.Set(magazine,"currentCell",used%count);
            }
            slots[i]=slot;
            ordered.Add(slot);
        }
        // Unity may inline a second copy of the slot into the ship list.
        ship.weaponStations.RemoveAll(s=>s==null || s.Weapons==null || s.Weapons.Count==0 ||
            s.Weapons.All(w=>!w) || (!ordered.Contains(s) && ordered.Any(w=>s.Weapons.Contains(w.Weapons[0]))));
        for(int i=0;i<slots.Length;i++)NativeStation.Bind(ship,slots[i],slots[i].Weapons[0],mounts[i]);
        LiveLoadout.Order(ship,ordered);
        if(!sensor)sensor=ship.radar as Radar;
        if(sensor)ship.radar=sensor;
        if(!reported && Ready()){
            reported=true;
            Plugin.Log.LogInfo(Label+" live loadout | stations="+ship.weaponStations.Count+" | "+
                string.Join(", ",ordered.Select(s=>s.WeaponInfo.shortName+"="+s.Ammo).ToArray()));
        }
    }
    internal void EnsureHost(){
        if(hostSetup || !Ready() || !ship.IsServer || !ship.LocalSim || !ship.NetworkHQ || !ship.persistentID.IsValid)return;
        if(!AtlantSpawn.PrepareDrive(ship))return;
        foreach(var turret in mounts)AtlantTurretInitialization.Recover(turret);
        hostSetup=true;
    }

    private Unit Selected(int i){
        return mounts!=null && mounts.Length>i && mounts[i] ? mounts[i].GetTarget() : null;
    }
    private bool Online(){
        return ship && !ship.disabled && sensor && sensor.activated && ship.IsServer && ship.LocalSim;
    }
    internal void FilterPublished(List<Unit> published){
        if(published==null || !ship || !ship.IsServer || !ship.LocalSim)return;
        if(!Online()){published.Clear();return;}
        var first=Selected(0);
        var second=Selected(1);
        roster.Update(ship,published,first,second);
        // Compact this turret's scratch list in native order. Nuclear Option
        // still assigns priority, moves the articulated nodes and fires.
        int keep=0;
        for(int i=0;i<published.Count;i++){
            var item=published[i];
            if(roster.Available(ship,item))published[keep++]=item;
        }
        if(keep<published.Count)published.RemoveRange(keep,published.Count-keep);
        if(!reportedList && keep>0){
            reportedList=true;
            Plugin.Log.LogInfo(Label+" RIM-66H | native candidates="+keep);
        }
    }
    internal void NoteSelection(Turret mount){
        if(!reportedSelection && mount && mount.GetTarget()){
            reportedSelection=true;
            Plugin.Log.LogInfo(Label+" RIM-66H | native target assigned");
        }
    }
    internal bool CanUseSlot(Unit item){
        if(!Online())return false;
        roster.Prune(ship);
        return roster.Available(ship,item);
    }
    internal void Created(Missile instance,Unit item){
        if(!instance || !instance.definition || instance.definition.jsonKey!=(LiveLoadout.IsBunker(ship)?Catalog.Boosted:Catalog.Standard))return;
        if(LiveLoadout.IsKidd(ship)){KiddCreated(instance,item);return;}
        roster.Record(item,instance);
        if(!reportedSpawn){
            reportedSpawn=true;
            Plugin.Log.LogInfo(Label+" RIM-66H | game spawn confirmed");
        }
    }

    internal static int VisibleMask(int count){
        if(count<=0)return 0;
        return count%2==0?3:2;
    }
    internal int PairOf(Turret mount){
        if(!mount || mounts==null || mounts.Length<2)return -1;
        return mounts[0]==mount?0:mounts[1]==mount?1:-1;
    }
    internal int PairOf(MissileLauncher obj){
        for(int i=0;i<2;i++){
            var slot=slots[i];
            if(slot!=null && slot.Weapons!=null && slot.Weapons.Count==1 && ReferenceEquals(slot.Weapons[0],obj))return i;
        }
        return -1;
    }
    internal Mark26Animation Sync(int i){
        var state=pairs[i];
        if(slots[i]!=null && mounts!=null && mounts.Length>i)
            state.Update(slots[i].Ammo,Time.time,mounts[i],
                axles!=null && axles.Length>i?axles[i]:null,
                railFrames!=null && railFrames.Length>i?railFrames[i]:null);
        return state;
    }
    private void FixedUpdate(){
        if(!ship || ship.disabled)return;
        if(LiveLoadout.IsBunker(ship))return;
        if(LiveLoadout.IsKidd(ship)){TickKidd();return;}
        // Station and network ammo updates can also arrive without any camera.
        Sync(0);Sync(1);
    }
    private void DisplayMagazine(int i){
        if(slots[i]==null)return;
        var state=Sync(i);
        for(int j=0;j<2;j++){
            int index=2*i+j;
            var display=displays[index];
            if(display){
                bool show=(state.Mask&(1<<j))!=0;
                display.localPosition=Vector3.forward*((state.Lift-1f)*Mark26Animation.LiftDistance);
                if(display.gameObject.activeSelf!=show)display.gameObject.SetActive(show);
            }
            if(doors!=null && doors.Length>index && doors[index])
                doors[index].localPosition=Vector3.right*((j==0?-1f:1f)*state.Door*Mark26Animation.DoorTravel);
        }
    }
    private void LateUpdate(){
        if(!ship || ship.disabled || GameManager.IsHeadless)return;
        if(LiveLoadout.IsBunker(ship)){
            if(covers==null)covers=new BunkerCovers();
            covers.Update(vlsLids,slots,Time.time);
        }else if(LiveLoadout.IsKidd(ship)){DrawKidd();}
        else if(displays!=null && displays.Length==4){DisplayMagazine(0);DisplayMagazine(1);}
        if(scanners!=null && sensor && sensor.activated){
            for(int i=0;i<scanners.Length;i++){
                var node=scanners[i];
                if(node && node.IsChildOf(ship.transform))node.localRotation=Quaternion.AngleAxis(Time.time*(i==0?25f:72f),Vector3.up);
            }
        }
        // The small dishes mirror each pair's visible yaw. Use local artwork
        // transforms on each client, including when a compartment detaches.
        if(!LiveLoadout.IsKidd(ship) && dishes!=null && mounts!=null && mounts.Length>=2){
            for(int i=0;i<dishes.Length;i++){
                var node=dishes[i];
                var ring=mounts[i/2];
                if(node && ring && node.IsChildOf(ship.transform) && ring.transform.IsChildOf(ship.transform))
                    node.localRotation=ring.transform.localRotation;
            }
        }
        if(screws==null || !ship.rb)return;
        screwAngle=Mathf.Repeat(screwAngle+Vector3.Dot(ship.rb.linearVelocity,ship.transform.forward)*Time.deltaTime*32f,360f);
        for(int i=0;i<screws.Length;i++){
            var prop=screws[i];
            if(prop && prop.IsChildOf(ship.transform))prop.localRotation=Quaternion.AngleAxis(i==0?screwAngle:-screwAngle,Vector3.forward);
        }
    }
}

// NO 0.35 clears TargetDetector.detectedTargets before posting the next
// asynchronous scan. Only use the private candidate list of these two turrets.
[HarmonyPatch(typeof(Turret),"ChooseTarget")]
internal static class TicoSlotFilter {
    private static void Prefix(Turret __instance,List<Unit> ___potentialTargets,out Ticonderoga __state){
        __state=null;
        var owner=__instance.GetAttachedUnit();
        if(LiveLoadout.IsOrlan(owner)){
            if(owner.IsServer && owner.LocalSim)Ak100Card.Filter(__instance,___potentialTargets);
            return;
        }
        if(!LiveLoadout.IsTicoClass(owner) || !owner.IsServer || !owner.LocalSim)return;
        var mount=__instance.GetComponent<NativeMount>();
        if(!mount || mount.displayOrder<0)return;
        bool bunker=LiveLoadout.IsBunker(owner);
        int firstGun=bunker?BunkerRules.Groups:3;
        if(mount.displayOrder==firstGun || mount.displayOrder==firstGun+1){
            Mk45Card.Filter(__instance.transform.position,___potentialTargets,Mk45Card.MaxRange(owner));
            return;
        }
        if((bunker && mount.displayOrder<BunkerRules.Groups) || (!bunker && mount.displayOrder==2)){
            var launcher=mount.weapon as MissileLauncher;
            if(launcher && launcher.missile)BunkerRules.Filter(launcher.missile.jsonKey,owner,___potentialTargets);
        }
        if(mount.displayOrder>=2)return;
        __state=owner.GetComponent<Ticonderoga>();
        if(__state)__state.FilterPublished(___potentialTargets);
    }
    private static void Postfix(Turret __instance,Ticonderoga __state){
        if(__state)__state.NoteSelection(__instance);
    }
}
[HarmonyPatch(typeof(MissileLauncher),"Fire")]
internal static class TicoSlotCommit {
    private static bool Prefix(MissileLauncher __instance,Unit __0,Unit __1){
        if(!LiveLoadout.IsTicoClass(__0) || !__0.IsServer || !__0.LocalSim || !__instance.missile)return true;
        string key=__instance.missile.jsonKey;
        bool bunker=LiveLoadout.IsBunker(__0);
        if(BunkerRules.Restricted(key))return BunkerRules.Eligible(key,__0,__1);
        if(key!=(bunker?Catalog.Boosted:Catalog.Standard))return true;
        if(bunker && !BunkerRules.Accepts(key,__1))return false;
        var controller=__0.GetComponent<Ticonderoga>();
        if(!controller)return false;
        int i=controller.PairOf(__instance);
        return i>=0 && (bunker || !controller.Sync(i).Busy) && controller.CanUseSlot(__1);
    }
    private static void Postfix(MissileLauncher __instance,Unit __0,bool __runOriginal){
        if(!__runOriginal || !LiveLoadout.IsTico(__0) || !__instance.missile || __instance.missile.jsonKey!=Catalog.Standard)return;
        var controller=__0.GetComponent<Ticonderoga>();
        if(!controller)return;
        int i=controller.PairOf(__instance);
        if(i>=0)controller.Sync(i);
    }
}
}
