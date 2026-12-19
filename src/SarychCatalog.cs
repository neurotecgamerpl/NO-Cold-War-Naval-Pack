using System;
using System.Collections.Generic;
using System.Linq;
using Mirage;
using UnityEngine;
using Object=UnityEngine.Object;

namespace ColdWarNaval {
internal static partial class Catalog {
    internal const string Sarych="cwnp_Sarych956",Moskit="cwnp_P270",BukRound="cwsp_BukRound";
    const float SarychLength=155.74f;

    // Publish the new pair last. A pre-Buk installation retains the other ships.
    private static void RegisterSarych(Encyclopedia e){
        if(e.ships.Any(s=>s && s.jsonKey==Sarych))return;
        var buk=e.missiles.FirstOrDefault(m=>m && m.jsonKey==BukRound && m.unitPrefab);
        if(!buk){
            Plugin.Log.LogWarning("Prj. 956 Sarych skipped. Install Cold War SAM Pack 1.4.0 with 9M38 (cwsp_BukRound).");
            return;
        }
        var allocated=new List<Object>();
        ShipDefinition ship=null;
        MissileDefinition round=null;
        GameObject vault=null;
        try{
            var donor=StockShip(e,SarychLength);
            var original=StockCruise(e);
            if(!donor || !original)throw new InvalidOperationException("Missing DDG or cruise prefab");
            if(e.missiles.Any(m=>m && m.jsonKey==Moskit))throw new InvalidOperationException("Duplicate "+Moskit);
            vault=new GameObject("Prj. 956 templates");vault.SetActive(false);Object.DontDestroyOnLoad(vault);
            var ids=new HashSet<int>(Resources.FindObjectsOfTypeAll<NetworkIdentity>().Select(n=>n.PrefabHash));
            ship=Clone(donor,Sarych,"Prj. 956 Sarych",vault.transform,ids,allocated);
            round=Clone(original,Moskit,"P-270 Moskit",vault.transform,ids,allocated);
            FitMoskit(round,allocated);
            FitSarych(ship,donor,round,buk,e,allocated);
            e.missiles.Add(round);e.ships.Add(ship);
            Plugin.Log.LogInfo("Registered Prj. 956 Sarych | 753 | hull="+donor.jsonKey+" | SAM="+buk.jsonKey+" 2x24 | P-270 Moskit x8");
        }catch(Exception ex){
            if(ship)e.ships.Remove(ship);
            if(round)e.missiles.Remove(round);
            if(vault)Object.Destroy(vault);
            foreach(var item in allocated)if(item)Object.Destroy(item);
            Plugin.Log.LogError("Prj. 956 Sarych registration failed. "+ex);
        }
    }

    private static void FitMoskit(MissileDefinition d,List<Object> allocated){
        var go=d.unitPrefab;var actor=go.GetComponent<Missile>();
        var card=Object.Instantiate(actor.GetWeaponInfo());allocated.Add(card);
        card.name="cwnp_MoskitInfo";card.shortName=d.code="P-270";card.weaponName=d.unitName;
        card.weaponPrefab=go;card.hideInDisplay=false;
        card.description=d.description="P-270 Moskit. Mach 2.35 over water, 10 m down to 7 m near the target. 200 kg TNT.";
        card.maxSpeed=CruiseCap(Moskit);card.blastDamage=MoskitPlayback.Effect;
        card.overHorizon=true;card.nuclear=false;
        var req=card.targetRequirements;req.minRange=NavalRanges.Minimum(Moskit);req.maxRange=Range;req.lineOfSight=false;card.targetRequirements=req;
        Fields.Set(actor,"info",card);Fields.Set(actor,"blastYield",card.blastDamage);
        var seeker=go.GetComponentInChildren<OpticalSeekerCruiseMissile>(true);
        Fields.Set(seeker,"altitudeTarget",MoskitPlayback.Cruise);
        Fields.Set(seeker,"tangibleDelay",Mathf.Max(.65f,Fields.Get<float>(seeker,"tangibleDelay")));
        ClearCruiseBonuses(seeker);
        GameMotors.Configure(actor,card.maxSpeed);
        Artwork.MaskStock(go);
        var visual=Artwork.PointAt(go.transform,"P-270 visual",Vector3.zero,Quaternion.identity);
        visual.gameObject.layer=go.layer;
        var pieces=Artwork.Install(visual,"moskit.mesh.gz");
        var pose=go.AddComponent<BazaltDisplay>();
        pose.visual=visual;pose.fins=pieces["Moskit fins"];
        var bounds=pieces["Moskit"].GetComponent<MeshFilter>().sharedMesh.bounds;
        bounds.Encapsulate(pose.fins.GetComponent<MeshFilter>().sharedMesh.bounds);
        d.length=bounds.size.z;d.width=bounds.size.x;d.height=bounds.size.y;
        pose.emergence=d.length+BazaltDisplay.StandOff;
        go.AddComponent<MoskitPlayback>().seeker=seeker;
    }

    private static void FitSarych(ShipDefinition d,ShipDefinition donor,MissileDefinition sea,MissileDefinition buk,
                                  Encyclopedia e,List<Object> allocated){
        var go=d.unitPrefab;var ship=go.GetComponent<Ship>();
        d.code="PRJ.956";d.shipType=ShipType.DDG;d.length=SarychLength;d.width=17.18f;d.height=36.964f;
        d.description="Guided missile destroyer. Two twin AK-130, four AK-630, eight P-270 Moskit and two 24-round 9M38 magazines. 12 s reload per launcher. Three simultaneous 9M38 targets per side.";
        var root=Artwork.PointAt(go.transform,"Sarych model datum",Vector3.up*PrepareHull(ship),Quaternion.identity);
        var art=Artwork.Install(root,"sarych.mesh.gz");
        Artwork.BindCompartments(ship,art);
        var ctrl=go.AddComponent<SarychController>();ctrl.ship=ship;
        ctrl.scanners=new[]{art["Main array"],art["Navigation array 0"],art["Navigation array 1"],art["Navigation array 2"]};
        ctrl.screws=new[]{art["Screw port"],art["Screw starboard"]};
        ctrl.faces=new Transform[SarychEyes.Count];
        for(int i=0;i<ctrl.faces.Length;i++){
            var face=art["Sarych eye "+i];
            face.SetParent(art[SarychEyes.Support(i)],true);
            ctrl.faces[i]=face;
        }
        var sensors=go.GetComponentsInChildren<Radar>(true);
        var sensor=sensors.OrderByDescending(r=>r.RadarParameters.maxRange).First();
        foreach(var other in sensors)if(other!=sensor)Object.DestroyImmediate(other);
        var head=ctrl.scanners[0];
        var scanner=Artwork.PointAt(head.parent,"Sarych scanner",head.localPosition,Quaternion.identity);
        Fields.Set(sensor,"attachedUnit",ship);Fields.Set(sensor,"scanner",scanner);
        Fields.Set(sensor,"part",head.GetComponentInParent<ShipPart>(true));
        Fields.Empty(sensor,"rotators");Fields.Set(sensor,"radarCone",0f);
        var rp=sensor.RadarParameters;
        rp.maxRange=Mathf.Max(rp.maxRange,buk.unitPrefab.GetComponent<Missile>().GetWeaponInfo().targetRequirements.maxRange);
        sensor.RadarParameters=rp;sensor.activated=true;ship.radar=sensor;ctrl.sensor=sensor;
        var template=StationTemplate(donor,e);
        ctrl.bank=SarychBank(root,ship,art,sea,template,sensor);
        ctrl.rails=new SarychRail[2];
        var mounts=new List<Turret>{ctrl.bank.director};
        var sound=StockSarychAudio(donor,e);
        for(int i=0;i<2;i++){
            ctrl.rails[i]=SarychArm(i,root,ship,art,buk,template,sensor);
            if(sound)BindSarychAudio(ctrl.rails[i].launcher,sound);
            mounts.Add(ctrl.rails[i].director);
        }
        mounts.AddRange(ShipWeapons.InstallGuns(ship,art,donor,e,sensor,template,allocated));
        ctrl.mounts=mounts.ToArray();
        for(int i=0;i<mounts.Count;i++)mounts[i].GetComponent<NativeMount>().displayOrder=i;
    }

    // The launcher component is created from scratch. Give each copy its own
    // native audio source so MissileLauncher.Fire handles timing and pitch.
    private static AudioSource StockSarychAudio(ShipDefinition donor,Encyclopedia catalog){
        if(GameManager.IsHeadless)return null;
        foreach(var def in new[]{donor}.Concat(catalog.ships).Distinct()){
            if(!def || !def.unitPrefab || !string.IsNullOrEmpty(def.WorkshopTag) ||
               (def.jsonKey!=null && def.jsonKey.StartsWith("cwnp_",StringComparison.Ordinal)))continue;
            foreach(var launcher in def.unitPrefab.GetComponentsInChildren<MissileLauncher>(true)){
                if(!launcher)continue;
                var sound=Fields.Get<AudioSource>(launcher,"launchSound");
                if(sound && sound.clip)return sound;
            }
        }
        // Some stock prefabs use only the actor's own startup sound.
        return null;
    }
    private static void BindSarychAudio(MissileLauncher launcher,AudioSource original){
        var copy=launcher.gameObject.AddComponent<AudioSource>();
        copy.playOnAwake=false;copy.loop=false;copy.clip=original.clip;
        copy.volume=original.volume;copy.outputAudioMixerGroup=original.outputAudioMixerGroup;
        copy.spatialBlend=original.spatialBlend;copy.dopplerLevel=original.dopplerLevel;
        copy.minDistance=original.minDistance;copy.maxDistance=original.maxDistance;
        copy.rolloffMode=original.rolloffMode;
        Fields.Set(launcher,"launchSound",copy);
    }
    private static MissileLauncher SarychSlot(GameObject go,Ship ship,MissileDefinition d,int capacity,Transform[] ports,float interval){
        var w=go.AddComponent<MissileLauncher>();
        w.attachedUnit=ship;w.missile=d;w.info=d.unitPrefab.GetComponent<Missile>().GetWeaponInfo();
        w.ammo=capacity;w.Rearmable=false;
        Fields.Set(w,"maxAmmo",capacity);Fields.Set(w,"launchTransforms",ports);
        Fields.Set(w,"currentCell",0);Fields.Set(w,"fireInterval",interval);
        Fields.Set(w,"ejectionVelocity",new Vector3(0,0,32f));
        return w;
    }
    private static LaunchBank SarychBank(Transform root,Ship ship,Dictionary<string,Transform> art,MissileDefinition d,Turret template,Radar radar){
        const int n=SarychController.Tubes;
        var node=Artwork.PointAt(root,"P-270 canisters",Vector3.zero,Quaternion.identity);
        var bank=node.gameObject.AddComponent<LaunchBank>();
        bank.surface=true;bank.front=new Transform[n];bank.ports=new Transform[n];bank.loaded=new Transform[n];
        bank.back=new Transform[0];bank.sections=new ShipPart[n];
        var panel=d.unitPrefab.GetComponentsInChildren<MeshFilter>(true).First(f=>f.sharedMesh && f.name=="Moskit");
        for(int i=0;i<n;i++){
            var rim=art["Moskit tube "+i];
            bank.front[i]=art["M hatch "+i];
            bank.sections[i]=rim.GetComponentInParent<ShipPart>(true);
            var angle=Quaternion.Euler(-15f,0f,0f);
            var offset=angle*Vector3.forward;
            bank.ports[i]=Artwork.PointAt(rim,"Moskit port "+i,offset*(d.length*.5f+BazaltDisplay.StandOff),angle);
            var display=Artwork.PointAt(rim,"Moskit display "+i,offset*(-d.length*.5f*.935f-.08f),angle);
            // Shorten the static insert to clear both end caps. The separate
            // animated model has the unscaled dimensions of the exported mesh.
            display.localScale=new Vector3(1f,1f,.935f);
            bank.loaded[i]=display;
            if(!GameManager.IsHeadless){
                display.gameObject.AddComponent<MeshFilter>().sharedMesh=panel.sharedMesh;
                display.gameObject.AddComponent<MeshRenderer>().sharedMaterials=panel.GetComponent<MeshRenderer>().sharedMaterials;
            }
        }
        bank.launcher=SarychSlot(node.gameObject,ship,d,n,bank.ports,.1f);
        var el=Artwork.PointAt(node,"Elevation",Vector3.zero,Quaternion.identity);
        bank.director=ShipWeapons.FitTurret(node.gameObject,ship,bank.launcher,el,template,radar,true,n,null);
        return bank;
    }

    private static SarychRail SarychArm(int i,Transform root,Ship ship,Dictionary<string,Transform> art,MissileDefinition d,Turret template,Radar radar){
        var plinth=art["Uragan base "+i];var mount=art["Uragan mount "+i];var arm=art["Uragan arm "+i];
        var node=Artwork.PointAt(root,"9M38 magazine "+i,root.InverseTransformPoint(mount.position),Quaternion.identity);
        var rail=node.gameObject.AddComponent<SarychRail>();
        rail.index=i;rail.part=plinth.GetComponentInParent<ShipPart>(true);
        rail.yaw=Artwork.PointAt(plinth,"9M38 azimuth "+i,plinth.InverseTransformPoint(mount.position),Quaternion.Euler(0,180f*i,0));
        rail.pitch=Artwork.PointAt(rail.yaw,"9M38 elevation "+i,rail.yaw.InverseTransformPoint(arm.position),Quaternion.identity);
        mount.SetParent(rail.yaw,true);arm.SetParent(rail.pitch,true);
        rail.doors=new Transform[2];
        for(int j=0;j<2;j++){
            var leaf=art["Uragan door "+i+" "+j];
            leaf.SetParent(mount,true);
            rail.doors[j]=leaf;
        }
        Vector3 seat=SarychReload.Seat;
        var port=Artwork.PointAt(rail.pitch,"9M38 port "+i,seat,Quaternion.identity);
        rail.display=Artwork.PointAt(rail.pitch,"Loaded 9M38 "+i,seat,Quaternion.identity);
        Artwork.DisplayRound(rail.display,d);
        rail.launcher=SarychSlot(node.gameObject,ship,d,SarychRail.Capacity,new[]{port},SarychRail.Reload);
        var el=Artwork.PointAt(node,"Elevation",Vector3.zero,Quaternion.identity);
        rail.director=ShipWeapons.FitTurret(node.gameObject,ship,rail.launcher,el,template,radar,false,SarychRail.Capacity,rail.part);
        Fields.Set(rail.director,"traverseRate",SarychYaw.Rate);
        return rail;
    }
}
}
