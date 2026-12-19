using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using BepInEx;
using BepInEx.Logging;
using HarmonyLib;
using Mirage;
using UnityEngine;
using Object=UnityEngine.Object;

[assembly:AssemblyVersion("1.0.0.0")]
[assembly:AssemblyFileVersion("1.0.0.0")]
[assembly:AssemblyProduct("Cold War Naval Pack")]
[assembly:AssemblyTitle("Cold War Naval Pack")]
namespace ColdWarNaval {
[BepInPlugin("no.cwnp.naval","Cold War Naval Pack","1.0.0")]
[BepInDependency("no.ground.s75battery")]
public sealed class Plugin:BaseUnityPlugin {
    internal static ManualLogSource Log;
    private float nextAudit;
    private void Update(){
        if(Time.unscaledTime<nextAudit)return;
        nextAudit=Time.unscaledTime+1.5f;
        for(int i=0;i<UnitRegistry.allUnits.Count;i++){
            var ship=UnitRegistry.allUnits[i] as Ship;
            if(!LiveLoadout.IsPackShip(ship) || ship.disabled)continue;
            try{
                LiveLoadout.Ensure(ship,false);
                if(LiveLoadout.IsSarych(ship)){
                    var sarych=ship.GetComponent<SarychController>();
                    if(sarych)sarych.EnsureHost();
                    continue;
                }
                if(LiveLoadout.UsesTicoController(ship)){
                    var tico=ship.GetComponent<Ticonderoga>();
                    if(tico)tico.EnsureHost();
                    continue;
                }
                var controller=ship.GetComponent<Cruiser>();
                if(controller){controller.LogLoadout();AtlantSpawn.EnsureHost(controller);}
            }catch(Exception ex){
                Log.LogError(ship.definition.jsonKey+" live loadout: "+ex);
                nextAudit=Time.unscaledTime+10f;
            }
        }
    }
    private void Awake(){
        Log=Logger;
        var harmony=new Harmony("no.cwnp.naval");
        harmony.PatchAll(typeof(Plugin).Assembly);
        TicoAssets.AttachMapAnimation(harmony);
    }
}
internal static class Fields {
    internal static FieldInfo Find(object obj,string name){
        var field=AccessTools.Field(obj.GetType(),name);
        if(field==null)throw new MissingFieldException(obj.GetType().FullName,name);
        return field;
    }
    internal static T Get<T>(object obj,string name){return (T)Find(obj,name).GetValue(obj);}
    internal static void Set(object obj,string name,object value){Find(obj,name).SetValue(obj,value);}
    internal static void Empty(object obj,string name){
        var f=Find(obj,name);f.SetValue(obj,Array.CreateInstance(f.FieldType.GetElementType(),0));
    }
}
[HarmonyPatch(typeof(Encyclopedia),"AfterLoad",new Type[0])]
[HarmonyAfter("no.ground.s75battery")]
internal static partial class Catalog {
    internal const string Atlant="cwnp_Atlant1164",Bazalt="cwnp_P500",Fort="cwsp_FiveV55R",Osa="cwsp_OsaRound";
    internal const float Length=186.4f,Range=500000f;
    private static int Hash(string s){unchecked{uint h=2166136261;foreach(char c in s){h^=c;h*=16777619;}return (int)(h&0x7ffffffe)|1;}}
    private static T Clone<T>(T donor,string key,string title,Transform root,HashSet<int> occupied,List<Object> allocated) where T:UnitDefinition{
        var d=Object.Instantiate(donor);allocated.Add(d);
        d.name=d.jsonKey=key;d.unitName=d.bogeyName=title;d.WorkshopTag="";
        d.dontAutomaticallyAddToEncyclopedia=false;Fields.Set(d,"disabled",false);Fields.Set(d,"isEventContent",false);
        var go=Object.Instantiate(donor.unitPrefab,root,false);go.name=key;d.unitPrefab=go;go.SetActive(true);
        var u=go.GetComponent<Unit>();u.unitName=title;u.definition=d;
        int i=0;
        foreach(var net in go.GetComponentsInChildren<NetworkIdentity>(true)){
            int id=Hash(key+"/"+(i++));
            if(!occupied.Add(id))throw new InvalidOperationException("Network prefab ID collision for "+key);
            net.PrefabHash=id;
        }
        if(i==0)throw new InvalidOperationException("Missing network identity on "+key);
        return d;
    }
    [HarmonyPrefix]
    private static void Prefix(Encyclopedia __instance){
        RegisterCruiser(__instance,false);
        RegisterTiconderoga(__instance);
        RegisterCruiser(__instance,true);
        RegisterTiconderoga(__instance,true);
        RegisterSarych(__instance);
        RegisterKidd(__instance);
    }
    private static void RegisterCruiser(Encyclopedia e,bool orlan){
        string key=orlan?Orlan:Atlant;
        string roundKey=orlan?Granit:Bazalt;
        if(e.ships.Any(d=>d && d.jsonKey==key))return;
        ShipDefinition shipDef=null;
        MissileDefinition round=null;
        GameObject vault=null;var allocated=new List<Object>();
        try{
            var fort=e.missiles.FirstOrDefault(d=>d && d.jsonKey==Fort && d.unitPrefab);
            if(!fort)throw new InvalidOperationException("CWSP has not registered "+Fort+". Install a CWSP version containing 5V55R.");
            var osa=e.missiles.FirstOrDefault(d=>d && d.jsonKey==Osa && d.unitPrefab);
            if(!osa)throw new InvalidOperationException("CWSP has not registered "+Osa+". Install Cold War SAM Pack with the 9K33 Osa.");
            if(e.missiles.Any(m=>m && m.jsonKey==roundKey))throw new InvalidOperationException("Duplicate key "+roundKey);
            var donor=StockShip(e,orlan?OrlanLength:Length);
            var cruise=StockCruise(e);
            if(!donor || !cruise)throw new InvalidOperationException("A native DDG/FFG and a conventional cruise missile are required.");
            vault=new GameObject("Cold War Naval Pack templates");vault.SetActive(false);Object.DontDestroyOnLoad(vault);
            var ids=new HashSet<int>(Resources.FindObjectsOfTypeAll<NetworkIdentity>().Select(n=>n.PrefabHash));
            round=Clone(cruise,roundKey,orlan?"P-700 Granit":"P-500 Bazalt",vault.transform,ids,allocated);
            shipDef=Clone(donor,key,orlan?"Prj. 1144 Orlan":"Prj. 1164 Atlant",vault.transform,ids,allocated);
            ConfigureRound(round,allocated);
            ConfigureShip(shipDef,round,fort,osa,donor,e,allocated);
            e.ships.Add(shipDef);e.missiles.Add(round);
            Plugin.Log.LogInfo("Registered "+shipDef.unitName+" | hull="+donor.jsonKey+" | "+round.unitName+" donor="+cruise.jsonKey+" | S-300F="+fort.jsonKey+" | Osa-M="+osa.jsonKey);
        }catch(Exception ex){
            if(shipDef)e.ships.Remove(shipDef);
            if(round)e.missiles.Remove(round);
            if(vault)Object.Destroy(vault);
            foreach(var obj in allocated)if(obj)Object.Destroy(obj);
            Plugin.Log.LogError(key+" registration failed. "+ex);
        }
    }
    private static ShipDefinition StockShip(Encyclopedia e,float length){
        return e.ships.Where(d=>d && d.unitPrefab && d.jsonKey!=Atlant && d.jsonKey!=Tico && d.jsonKey!=Bunker && d.jsonKey!=Orlan && d.jsonKey!=Sarych && d.jsonKey!=Kidd && (d.shipType==ShipType.DDG || d.shipType==ShipType.FFG)
                && d.unitPrefab.GetComponentInChildren<Radar>(true) && d.unitPrefab.GetComponentInChildren<ShipPart>(true))
                .OrderBy(d=>!string.IsNullOrEmpty(d.WorkshopTag)).ThenBy(d=>d.shipType!=ShipType.DDG)
                .ThenBy(d=>Mathf.Abs(d.length-length)).ThenBy(d=>d.jsonKey,StringComparer.Ordinal).FirstOrDefault();
    }
    private static MissileDefinition StockCruise(Encyclopedia e,bool preferNavalVls=false){
        var navalRounds=new HashSet<MissileDefinition>(e.ships.Where(s=>s && s.unitPrefab)
                .SelectMany(s=>s.unitPrefab.GetComponentsInChildren<MissileLauncher>(true)).Where(w=>w && w.missile).Select(w=>w.missile));
        return e.missiles.Where(d=>d && d.unitPrefab && d.jsonKey!=Bazalt && d.jsonKey!=Harpoon && !BunkerRules.Tomahawk(d.jsonKey) && d.jsonKey!=Granit && d.jsonKey!=Moskit && d.unitPrefab.GetComponentInChildren<OpticalSeekerCruiseMissile>(true))
                .Where(d=>{var m=d.unitPrefab.GetComponent<Missile>();
                    if(!m)return false;
                    var w=m.GetWeaponInfo();var stages=Fields.Get<Array>(m,"motors");
                    return w && !w.nuclear && stages!=null && stages.Cast<object>().Any(o=>o!=null && Fields.Get<float>(o,"fuelMass")>0f);})
                .OrderBy(d=>!string.IsNullOrEmpty(d.WorkshopTag))
                .ThenByDescending(d=>preferNavalVls && navalRounds.Contains(d) && d.unitPrefab.GetComponentInChildren<VLSBooster>(true)!=null)
                .ThenByDescending(d=>navalRounds.Contains(d))
                .ThenByDescending(d=>d.unitPrefab.GetComponent<Missile>().GetWeaponInfo().effectiveness.antiSurface).ThenBy(d=>d.jsonKey,StringComparer.Ordinal).FirstOrDefault();
    }
    private static void ConfigureRound(MissileDefinition d,List<Object> allocated){
        var go=d.unitPrefab;var m=go.GetComponent<Missile>();
        var info=Object.Instantiate(m.GetWeaponInfo());allocated.Add(info);
        bool granit=d.jsonKey==Granit;
        info.name=granit?"cwnp_GranitInfo":"cwnp_BazaltInfo";info.shortName=granit?"P-700":"P-500";info.weaponName=d.unitName;info.weaponPrefab=go;
        info.description=granit?"Orlan sea-skimming cruise missile. Mach 1.6, 750 kg TNT.":"Ship-launched sea-skimming cruise missile. 500 km, Mach 2, 1,000 kg TNT.";
        info.maxSpeed=CruiseCap(d.jsonKey);info.blastDamage=granit?750f:1000f;
        info.overHorizon=true;info.nuclear=false;
        var req=info.targetRequirements;req.minRange=NavalRanges.Minimum(d.jsonKey);req.maxRange=Range;req.lineOfSight=false;info.targetRequirements=req;
        Fields.Set(m,"info",info);Fields.Set(m,"blastYield",info.blastDamage);
        d.code=info.shortName;d.description=info.description;
        var seeker=go.GetComponentInChildren<OpticalSeekerCruiseMissile>(true);
        Fields.Set(seeker,"altitudeTarget",10f);
        Fields.Set(seeker,"tangibleDelay",Mathf.Max(.65f,Fields.Get<float>(seeker,"tangibleDelay")));
        ClearCruiseBonuses(seeker);
        GameMotors.Configure(m,info.maxSpeed);
        Artwork.MaskStock(go);
        go.AddComponent<BazaltFlight>();
        var visual=Artwork.PointAt(go.transform,info.shortName+" visual",Vector3.zero,Quaternion.identity);
        visual.gameObject.layer=go.layer;
        var pieces=Artwork.Install(visual,granit?"granit.mesh.gz":"bazalt.mesh.gz");
        var pose=go.AddComponent<BazaltDisplay>();
        pose.visual=visual;pose.fins=pieces[granit?"Granit fins":"P-500 display fins"];
        if(granit){
            var bounds=pieces["Granit"].GetComponent<MeshFilter>().sharedMesh.bounds;
            bounds.Encapsulate(pose.fins.GetComponent<MeshFilter>().sharedMesh.bounds);
            d.length=bounds.size.z;d.width=bounds.size.x;d.height=bounds.size.y;
            pose.emergence=d.length+BazaltDisplay.StandOff;
        }else{
            d.length=11.7f;d.width=3.46f;d.height=1.65f;
        }
    }
    internal static void ClearCruiseBonuses(OpticalSeekerCruiseMissile seeker){
        foreach(var field in new[]{"topAttack","terminalBoost"}){
            var value=Fields.Get<object>(seeker,field);
            if(value==null)continue;
            var settings=AccessTools.Method(typeof(object),"MemberwiseClone").Invoke(value,null);
            Fields.Set(settings,"Amount",0f);
            Fields.Set(seeker,field,settings);
        }
    }
    private static bool HasMissileStation(Turret turret){
        var slots=turret.GetWeaponStations();
        return slots!=null && slots.Any(s=>s!=null && s.Weapons!=null && s.Weapons.OfType<MissileLauncher>().Any());
    }
    private static float PrepareHull(Ship ship){
        var go=ship.gameObject;
        FleetSpeed.Install(ship);
        // Remove stock weapon behaviours only. Their parents can carry hull parts and network identities.
        foreach(var t in go.GetComponentsInChildren<Turret>(true))Object.DestroyImmediate(t);
        foreach(var fc in go.GetComponentsInChildren<FireControl>(true))Object.DestroyImmediate(fc);
        foreach(var w in go.GetComponentsInChildren<Weapon>(true))Object.DestroyImmediate(w);
        ship.weaponStations.Clear();
        float waterline=Artwork.RestWaterline(ship);
        Artwork.MaskStock(go);
        return waterline;
    }
    private static void ConfigureShip(ShipDefinition d,MissileDefinition bazalt,MissileDefinition fort,MissileDefinition osa,ShipDefinition donor,Encyclopedia catalog,List<Object> allocated){
        var go=d.unitPrefab;var root=go.transform;var ship=go.GetComponent<Ship>();
        bool orlan=d.jsonKey==Orlan;
        d.code=orlan?"PRJ.1144":"PRJ.1164";
        d.description=orlan?"Missile cruiser. 20 P-700 Granit, 12 S-300F drums with 96 5V55R, two Osa-M with 20 9M33M each, two AK-100 and eight AK-630. Two Top Domes support up to 12 concurrent Fort contacts.":"Missile cruiser. 16 P-500 Bazalt canisters and eight S-300F drums with 64 5V55R rounds. Two retractable Osa-M mounts. One AK-130 turret and six AK-630 mounts. 3R41 Volna supports six simultaneous contacts.";
        d.length=orlan?OrlanLength:Length;d.width=orlan?28.5f:21.8f;d.height=orlan?61.3f:49.5f;
        float waterline=PrepareHull(ship);
        var artRoot=Artwork.PointAt(root,orlan?"Orlan model datum":"Atlant model datum",Vector3.up*waterline,Quaternion.identity);
        var parts=Artwork.Install(artRoot,orlan?"orlan.mesh.gz":"atlant.mesh.gz");Artwork.BindCompartments(ship,parts);
        if(orlan)OrlanHull.Strengthen(ship);
        var ctrl=go.AddComponent<Cruiser>();ctrl.ship=ship;ctrl.dome=parts["Top Dome"];
        ctrl.fore=parts[orlan?"Fore aerial":"Fore scanner"];ctrl.aft=parts[orlan?"Aft aerial":"Aft scanner"];
        var sensors=go.GetComponentsInChildren<Radar>(true);
        var vol=sensors.OrderByDescending(r=>r.RadarParameters.maxRange).First();
        foreach(var r in sensors)if(r!=vol)Object.DestroyImmediate(r);
        var point=Artwork.PointAt(ctrl.dome,"3R41 scanner",new Vector3(0,3.8f,0),Quaternion.identity);
        Fields.Set(vol,"attachedUnit",ship);Fields.Set(vol,"scanner",point);
        Fields.Set(vol,"part",ctrl.dome.GetComponentInParent<ShipPart>(true));
        Fields.Empty(vol,"rotators");Fields.Set(vol,"radarCone",0f);vol.activated=true;
        var rp=vol.RadarParameters;rp.maxRange=Mathf.Max(rp.maxRange,fort.unitPrefab.GetComponent<Missile>().GetWeaponInfo().targetRequirements.maxRange);
        vol.RadarParameters=rp;ship.radar=vol;ctrl.volna=vol;
        ctrl.modelWaterline=waterline;
        if(orlan)FitOrlan(ctrl,parts);
        var template=StationTemplate(donor,catalog);
        ctrl.bow=MakeBank(artRoot,ship,parts,bazalt,true,template,vol);
        ctrl.stern=MakeBank(artRoot,ship,parts,fort,false,template,vol);
        ctrl.gunMounts=ShipWeapons.InstallGuns(ship,parts,donor,catalog,vol,template,allocated,orlan:orlan);
        ctrl.osaMounts=new[]{OsaMount.Fit(0,ship,artRoot,parts,osa,template,vol),OsaMount.Fit(1,ship,artRoot,parts,osa,template,vol)};
    }
    private static Turret StationTemplate(ShipDefinition donor,Encyclopedia catalog){
        var turrets=new[]{donor}.Concat(catalog.ships).Where(s=>s && s.unitPrefab && s.jsonKey!=Atlant && s.jsonKey!=Tico && s.jsonKey!=Bunker && s.jsonKey!=Orlan && s.jsonKey!=Sarych)
            .Distinct().SelectMany(s=>s.unitPrefab.GetComponentsInChildren<Turret>(true)).ToArray();
        var template=turrets.FirstOrDefault(HasMissileStation) ?? turrets.FirstOrDefault();
        if(!template)throw new InvalidOperationException("No naval turret template in the game catalog");
        return template;
    }
    private static LaunchBank MakeBank(Transform root,Ship ship,Dictionary<string,Transform> parts,MissileDefinition d,bool surface,Turret template,Radar radar){
        bool orlan=LiveLoadout.IsOrlan(ship);
        int count=LaunchBank.Count(orlan,surface);
        var go=new GameObject(surface?(orlan?"P-700 cells":"P-500 canisters"):"S-300F Fort");go.transform.SetParent(root,false);
        var bank=go.AddComponent<LaunchBank>();
        bank.surface=surface;bank.front=new Transform[count];bank.back=surface && !orlan?new Transform[count]:new Transform[0];
        bank.loaded=surface?new Transform[count]:new Transform[0];
        bank.ports=new Transform[count];bank.sections=new ShipPart[count];
        for(int i=0;i<count;i++){
            Transform hinge=parts[(surface?(orlan?"G hatch ":"B hatch "):"F hatch ")+i];bank.front[i]=hinge;
            if(surface){
                if(!orlan)bank.back[i]=parts["B rear "+i];
                bank.loaded[i]=parts["Load "+i];
            }
            Transform structure=hinge.parent;
            bank.sections[i]=hinge.GetComponentInParent<ShipPart>(true);
            Vector3 position;
            Quaternion rotation;
            if(surface && orlan){
                var top=root.InverseTransformPoint(bank.loaded[i].position);
                // Read the mesh orientation from the two authored pivots.
                var foot=root.InverseTransformPoint(parts["Granit cell "+i].position);
                var axis=(top-foot).normalized;
                position=top+axis*(d.length*.5f+BazaltDisplay.StandOff);
                rotation=Quaternion.LookRotation(axis,Vector3.up);
            }else if(surface){
                float[] xs={-9.14f,9.14f,-6.55f,6.55f};
                Vector3 dir=new Vector3(0,3.93f,12.02f).normalized;
                position=new Vector3(xs[i%4],12.93f,54.02f-(i/4)*11.41f)-dir*6.07f;
                rotation=Quaternion.LookRotation(dir);
            }else{
                // Orlan has one centered mouth. Atlant retains the original rim offset.
                position=orlan
                    ? root.InverseTransformPoint(parts["Fort drum "+i].position)+Vector3.up*.145f
                    : root.InverseTransformPoint(hinge.position)+new Vector3(.50f,0f,0f);
                rotation=Quaternion.LookRotation(Vector3.up,Vector3.back);
            }
            var p=Artwork.PointAt(root,(surface?(orlan?"Granit port ":"Bazalt port "):"Fort port ")+i,position,rotation);p.SetParent(structure,true);bank.ports[i]=p;
        }
        var launcher=go.AddComponent<MissileLauncher>();bank.launcher=launcher;
        launcher.attachedUnit=ship;launcher.missile=d;launcher.info=d.unitPrefab.GetComponent<Missile>().GetWeaponInfo();launcher.ammo=count*(surface?1:8);
        launcher.Rearmable=false;Fields.Set(launcher,"launchTransforms",bank.ports);Fields.Set(launcher,"currentCell",0);
        Fields.Set(launcher,"fireInterval",.1f);Fields.Set(launcher,"ejectionVelocity",new Vector3(0,0,surface?32f:30f));
        Fields.Set(launcher,"maxAmmo",launcher.ammo);
        var elevation=Artwork.PointAt(go.transform,"Elevation",Vector3.zero,Quaternion.identity);
        bank.director=ShipWeapons.FitTurret(go,ship,launcher,elevation,template,radar,surface,launcher.ammo,null);
        return bank;
    }
}
[HarmonyPatch(typeof(Missile),"GetTopSpeed")]
internal static class PackSpeedReadout {
    static bool Prefix(Missile __instance,ref float __result){
        if(!__instance.definition)return true;
        string key=__instance.definition.jsonKey;
        if(key==Catalog.Bazalt || key==Catalog.Granit || key==Catalog.Moskit || BunkerRules.Tomahawk(key))__result=Catalog.CruiseCap(key);
        else if(key==Catalog.Standard || key==Catalog.Boosted || key==Catalog.Harpoon)
            __result=GamePace.MaxMach(key!=Catalog.Harpoon)*LevelInfo.GetSpeedOfSound(0);
        else return true;
        return false;
    }
}
[HarmonyPatch(typeof(Missile),"CalcRange")]
internal static class BazaltRangeReadout {
    static void Postfix(Missile __instance,ref float __result,ref float __5){
        if(!__instance.definition)return;
        var key=__instance.definition.jsonKey;
        if(BunkerRules.Tomahawk(key)){
            __result=__5=BunkerRules.MapRange;
            return;
        }
        if(key!=Catalog.Bazalt && key!=Catalog.Granit && key!=Catalog.Moskit)return;
        __result=Mathf.Min(__result,Catalog.Range);__5=Mathf.Min(__5,__result);
    }
}
public sealed class BazaltFlight:MonoBehaviour {
    private Missile missile;
    private double travelled;
    private float speedFloor;
    private static readonly WaitForFixedUpdate afterPhysics=new WaitForFixedUpdate();
    private void OnEnable(){
        missile=GetComponent<Missile>();travelled=0;speedFloor=0;StartCoroutine(Track());
    }
    private void OnDisable(){StopAllCoroutines();}
    private IEnumerator Track(){
        while(missile && !missile.disabled){yield return afterPhysics;AfterStep();}
    }
    private void AfterStep(){
        if(!missile || missile.disabled || !missile.LocalSim || !missile.rb || missile.rb.isKinematic)return;
        var rb=missile.rb;var v=rb.linearVelocity;float speed=v.magnitude;
        travelled+=new Vector2(v.x,v.z).magnitude*Time.fixedDeltaTime;
        if(travelled>=Catalog.Range){missile.Detonate(v,false,false);return;}
        if(speed<.1f)return;
        float cap=Catalog.CruiseCap(missile.definition.jsonKey);
        if(missile.EngineOn())speedFloor=Mathf.MoveTowards(Mathf.Max(speedFloor,Mathf.Min(speed,cap)),cap,32f*Time.fixedDeltaTime);
        float next=Mathf.Min(cap,missile.EngineOn()?Mathf.Max(speed,speedFloor):speed);
        rb.linearVelocity=v*(next/speed);
    }
}
}
