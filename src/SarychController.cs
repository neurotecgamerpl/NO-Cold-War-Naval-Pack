using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
public sealed class SarychController:MonoBehaviour {
    internal const int Tubes=8,Stations=9;
    public Ship ship;
    public Radar sensor;
    public Transform[] scanners,screws,faces;
    internal readonly SarychEyes eyes=new SarychEyes();
    public LaunchBank bank;
    public SarychRail[] rails;
    public Turret[] mounts;
    internal readonly SarychRoster roster=new SarychRoster();
    private readonly SurfaceSalvos salvos=new SurfaceSalvos();
    private readonly List<TrackingInfo> shared=new List<TrackingInfo>();
    private readonly List<WeaponStation> order=new List<WeaponStation>(Stations);
    private float nextScan,nextSync,screwAngle;
    private bool hostSetup,bound;
    private void Awake(){
        if(!ship)ship=GetComponent<Ship>();
        if(!ship)return;
        ship.onInitialize+=Initialize;Initialize();
    }
    private void Start(){Initialize();}
    private void OnDestroy(){if(ship)ship.onInitialize-=Initialize;}
    private void Initialize(){Ensure(true);}
    internal bool Ready(){
        if(!ship || order.Count!=Stations || ship.weaponStations.Count<Stations)return false;
        for(int i=0;i<Stations;i++){
            var slot=order[i];
            if(slot==null || slot.OwnerUnit!=ship || slot.Number!=i || ship.weaponStations[i]!=slot ||
               !slot.WeaponInfo || slot.Weapons==null || slot.Weapons.Count!=1 || !slot.Weapons[0])return false;
        }
        return true;
    }
    internal void Ensure(bool force){
        if(!ship || (!force && bound && Ready()))return;
        if(!bank)bank=ship.GetComponentInChildren<LaunchBank>(true);
        if(rails==null || rails.Length!=2 || !rails[0] || !rails[1])
            rails=ship.GetComponentsInChildren<SarychRail>(true).OrderBy(r=>r.index).ToArray();
        if(mounts==null || mounts.Length!=Stations || mounts.Any(t=>!t)){
            mounts=ship.GetComponentsInChildren<NativeMount>(true).Where(m=>m.displayOrder>=0)
                .OrderBy(m=>m.displayOrder).Select(m=>m.GetComponent<Turret>()).ToArray();
        }
        if(!bank || mounts.Length!=Stations || rails.Length!=2)return;
        order.Clear();
        for(int i=0;i<mounts.Length;i++){
            var t=mounts[i];if(!t)return;
            var mark=t.GetComponent<NativeMount>();if(!mark || !mark.weapon)return;
            mark.owner=ship;mark.Repair(t);
            var slot=t.GetWeaponStations()[0];order.Add(slot);
        }
        // Remove serialized duplicate slots only. Keep other mods' stations.
        ship.weaponStations.RemoveAll(s=>s==null || s.Weapons==null || s.Weapons.Count==0 ||
            s.Weapons.All(w=>!w) || (!order.Contains(s) && order.Any(w=>s.Weapons.Contains(w.Weapons[0]))));
        for(int i=0;i<Stations;i++)NativeStation.Bind(ship,order[i],order[i].Weapons[0],mounts[i]);
        LiveLoadout.Order(ship,order);
        bank.Initialize(ship);
        for(int i=0;i<2;i++)rails[i].Bind(order[i+1]);
        eyes.Bind(faces);
        if(!sensor)sensor=ship.radar as Radar;
        if(sensor)ship.radar=sensor;
        if(!bound && Ready()){
            bound=true;
            Plugin.Log.LogInfo("Sarych live loadout | stations="+ship.weaponStations.Count+" | "+
                string.Join(", ",order.Select(s=>s.WeaponInfo.shortName+"="+s.Ammo).ToArray()));
        }
    }
    internal void EnsureHost(){
        if(hostSetup || !Ready() || !ship.IsServer || !ship.LocalSim || !ship.NetworkHQ || !ship.persistentID.IsValid)return;
        if(!AtlantSpawn.PrepareDrive(ship))return;
        foreach(var turret in mounts)AtlantTurretInitialization.Recover(turret);
        hostSetup=true;
    }
    private bool Local(){return bound && ship && !ship.disabled && ship.IsServer && ship.LocalSim && ship.NetworkHQ;}
    private bool Hostile(Unit t){return t && !t.disabled && t.NetworkHQ && t.NetworkHQ!=ship.NetworkHQ && t.gameObject.activeInHierarchy;}
    private bool Known(Unit t){return FortContact.Published(sensor,t) || ship.NetworkHQ.IsTargetPositionAccurate(t,100f);}
    private bool Sea(Unit t){
        if(!(t is Ship) || !Hostile(t) || !salvos.Available(t))return false;
        return NavalRanges.InBand(Catalog.Moskit,(t.transform.position-ship.transform.position).sqrMagnitude,Catalog.Range) && Known(t);
    }
    private bool Online(){
        return sensor && sensor.activated && sensor.IsOperational() && !sensor.IsJammed() &&
            (scanners==null || scanners.Length==0 || (scanners[0] && scanners[0].gameObject.activeInHierarchy && scanners[0].IsChildOf(ship.transform)));
    }
    private bool Air(SarychRail rail,Unit t){
        if(!(t is Aircraft || t is Missile) || !Hostile(t) || !roster.Available(ship,t,rail))return false;
        var req=rail.launcher.info.targetRequirements;
        var range=(t.transform.position-ship.transform.position).sqrMagnitude;
        float y=t.transform.position.y-Datum.LocalSeaY;
        return range>=req.minRange*req.minRange && range<=req.maxRange*req.maxRange && y>=req.minAltitude &&
               (req.maxAltitude<=0f || y<=req.maxAltitude) && Known(t);
    }
    internal void Created(Missile m,Unit t){
        if(!m || !m.definition)return;
        if(m.definition.jsonKey==Catalog.Moskit){
            var display=m.GetComponent<BazaltDisplay>();
            if(display)display.Attach(bank);
            if(Local() && t)salvos.Add(t,m);
        }else if(Local() && m.definition.jsonKey==Catalog.BukRound && t)roster.Confirm(ship,t,m);
    }
    private bool Request(SarychRail rail,Unit t,float now){
        if(!rail.Free(now) || !rail.Usable(ship) || !Air(rail,t) || !Online() || !roster.Reserve(ship,t,rail))return false;
        rail.Pose(ship,now);return true;
    }
    internal static bool Intercept(Unit owner,MissileLauncher launcher,Unit target){
        var c=owner.GetComponent<SarychController>();
        if(!c || !c.bank || c.rails==null)return true;
        if(c.bank.launcher==launcher){
            if(c.bank.committing)return true;
            if(c.Local() && c.Sea(target))c.bank.Begin(target,Time.time,c.salvos.Remaining(target));
            return false;
        }
        foreach(var rail in c.rails){
            if(!rail || rail.launcher!=launcher)continue;
            if(rail.committing)return true;
            if(c.Local())c.Request(rail,target,Time.time);
            return false;
        }
        return true;
    }
    internal static bool IsCue(int cue){
        return SarychEyes.IsCue(cue) || (cue<=-100 && cue> -100-Tubes) || (cue<=-200 && cue> -200-Tubes) ||
            SarychRail.IsPose(cue) || SarychRail.IsReload(cue);
    }
    internal void Remote(byte station,int cue){
        if(!ship || ship.LocalSim || !IsCue(cue))return;
        Ensure(false);if(!bound)return;
        if(SarychEyes.IsCue(cue)){
            if(station==rails[0].station.Number)eyes.Apply(cue,Time.time);
        }else if(SarychRail.IsPose(cue) || SarychRail.IsReload(cue)){
            foreach(var r in rails)if(r.station.Number==station)r.Apply(cue,Time.time);
        }else if(bank.station.Number==station){
            if(cue<=-200)bank.EmptyTube(-200-cue);else bank.Cue(-100-cue,Time.time);
        }
    }
    private void Refresh(float now){
        roster.Prune(ship,now);salvos.Prune(now,Hostile);
        bool sea=bank.launcher.ammo>0 && bank.selected<0 && now>=bank.readyAt && now>=bank.nextDecision;
        if(sea)bank.nextDecision=now+1;
        bool air=Online() && ((rails[0].Free(now) && rails[0].Usable(ship)) || (rails[1].Free(now) && rails[1].Usable(ship)));
        if(!sea && !air)return;
        if(sea){shared.Clear();ship.NetworkHQ.GetTargetsWithinRange(shared,ship.transform,Catalog.Range,false);}
        // Prefer the existing local list. Each mount can serve either side,
        // and a second reservation in this frame sees the first one.
        if(air && sensor.detectedTargets!=null){
            foreach(var rail in rails){
                if(!rail.Free(now) || !rail.Usable(ship))continue;
                foreach(var target in sensor.detectedTargets){
                    if(!Air(rail,target) || !roster.Reserve(ship,target,rail))continue;
                    rail.Pose(ship,now);break;
                }
            }
        }
        if(!sea)return;
        Unit best=null;float score=float.PositiveInfinity;
        foreach(var item in shared){
            Unit target;if(!item.TryGetUnit(out target) || !Sea(target))continue;
            float sq=(target.transform.position-ship.transform.position).sqrMagnitude;
            if(sq<score){score=sq;best=target;}
        }
        if(best)bank.Begin(best,now,salvos.Remaining(best));
    }
    internal void Update(){
        if(!bound || !ship || ship.disabled)return;
        float now=Time.time;
        bank.Animate(now);
        foreach(var rail in rails)rail.Animate(now);
        if(!Local())return;
        if(now>=nextSync){
            nextSync=now+3f;
            foreach(var rail in rails)ship.SingleRemoteFire(rail.station.Number,rail.Snapshot(now));
        }
        if(now>=nextScan){nextScan=now+.2f;Refresh(now);}
        foreach(var rail in rails){
            if(rail.pending && now>=rail.showAt)rail.Complete(ship,roster,Online() && Air(rail,rail.pending),now);
        }
        if(bank.selected>=0)bank.Advance(ship,Sea(bank.pending),now);
        eyes.Publish(ship,roster,rails[0].station.Number,now);
    }
    private void LateUpdate(){
        if(!bound || !ship || ship.disabled || GameManager.IsHeadless)return;
        eyes.Animate(ship,Time.time);
        if(scanners!=null && sensor && sensor.activated){
            for(int i=0;i<scanners.Length;i++){
                var node=scanners[i];
                if(node && node.IsChildOf(ship.transform))node.localRotation=Quaternion.AngleAxis(Time.time*(i==0?25f:72f),Vector3.up);
            }
        }
        if(screws!=null && ship.rb){
            screwAngle=Mathf.Repeat(screwAngle+Vector3.Dot(ship.rb.linearVelocity,ship.transform.forward)*Time.deltaTime*32f,360f);
            for(int i=0;i<screws.Length;i++)if(screws[i] && screws[i].IsChildOf(ship.transform))
                screws[i].localRotation=Quaternion.AngleAxis(i==0?screwAngle:-screwAngle,Vector3.forward);
        }
    }
}
[HarmonyPatch(typeof(MissileLauncher),"GetReloadProgress")]
internal static class SarychProgress {
    static void Postfix(MissileLauncher __instance,ref float __result){
        if(!LiveLoadout.IsSarych(__instance.attachedUnit))return;
        var rail=__instance.GetComponent<SarychRail>();
        if(rail && rail.readyAt>Time.time && __instance.ammo>0)
            __result=Mathf.Clamp01(1f-(rail.readyAt-Time.time)/SarychRail.Reload);
    }
}
}
