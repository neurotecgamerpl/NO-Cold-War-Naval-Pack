using System;
using System.Collections.Generic;
using System.Linq;
using Mirage;
using UnityEngine;
using Object=UnityEngine.Object;

namespace ColdWarNaval {
internal static partial class Catalog {
    internal const string Tico="cwnp_CG47",Standard="cwnp_RIM66H",Harpoon="cwnp_RGM84D";
    private const float TicoLength=172.8216f;

    // Publish only after every asset is valid. A missing optional template must
    // not undo registration of the other ship, or leave partial encyclopedia rows.
    private static void RegisterTiconderoga(Encyclopedia catalog,bool bunker=false){
        string key=bunker?Bunker:Tico;
        string label=bunker?"CG-52":"CG-47";
        string title=bunker?"USS Bunker Hill CG-52":"USS Ticonderoga CG-47";
        string airKey=bunker?Boosted:Standard,seaKey=bunker?TomB:Harpoon;
        if(catalog.ships.Any(s=>s && s.jsonKey==key))return;
        var allocated=new List<Object>();
        GameObject vault=null;
        ShipDefinition ship=null;
        MissileDefinition standard=null,seaRound=null,land=null;
        try{
            var hull=StockShip(catalog,TicoLength);
            var air=catalog.missiles.FirstOrDefault(m=>m && m.jsonKey==Fort && m.unitPrefab);
            var cruise=StockCruise(catalog,bunker);
            if(!hull || !air || !cruise)throw new InvalidOperationException(label+" needs a naval hull, CWSP 5V55R and a stock cruise prefab.");
            if(catalog.missiles.Any(m=>m && (m.jsonKey==airKey || m.jsonKey==seaKey || (bunker && m.jsonKey==TomC))))
                throw new InvalidOperationException(label+" catalog key already registered.");
            vault=new GameObject(label+" templates");
            vault.SetActive(false);
            Object.DontDestroyOnLoad(vault);
            var ids=new HashSet<int>(Resources.FindObjectsOfTypeAll<NetworkIdentity>().Select(n=>n.PrefabHash));
            ship=Clone(hull,key,title,vault.transform,ids,allocated);
            standard=Clone(air,airKey,bunker?"RIM-66H (VLS)":"RIM-66H",vault.transform,ids,allocated);
            seaRound=Clone(cruise,seaKey,bunker?"RGM-109B Tomahawk":"RGM-84D Harpoon",vault.transform,ids,allocated);
            TicoAssets.Configure(standard,true,allocated);
            if(bunker){
                land=Clone(cruise,TomC,"RGM-109C Tomahawk",vault.transform,ids,allocated);
                ConfigureTomahawk(land,allocated);
                ConfigureTomahawk(seaRound,allocated);
                Plugin.Log.LogInfo("CG-52 RGM-109 | native startup | prefab="+cruise.jsonKey+
                    " | VLSBooster="+(cruise.unitPrefab.GetComponentInChildren<VLSBooster>(true)!=null));
            }else TicoAssets.Configure(seaRound,false,allocated);
            FitTiconderoga(ship,hull,standard,seaRound,catalog,allocated,land);
            if(land)catalog.missiles.Add(land);
            catalog.missiles.Add(standard);
            catalog.missiles.Add(seaRound);
            catalog.ships.Add(ship);
            Plugin.Log.LogInfo("Registered "+title+" | hull="+hull.jsonKey+" | SAM="+air.jsonKey+" | AShM="+cruise.jsonKey+
                               (bunker?" | VLS=2x61":" | rail pose=TICO-R01"));
        }catch(Exception ex){
            if(ship)catalog.ships.Remove(ship);
            if(land)catalog.missiles.Remove(land);
            if(standard)catalog.missiles.Remove(standard);
            if(seaRound)catalog.missiles.Remove(seaRound);
            if(vault)Object.Destroy(vault);
            foreach(var item in allocated)if(item)Object.Destroy(item);
            Plugin.Log.LogError(label+" registration failed. "+ex);
        }
    }

    private static void FitTiconderoga(ShipDefinition def,ShipDefinition donor,MissileDefinition standard,
                                      MissileDefinition seaRound,Encyclopedia catalog,List<Object> allocated,MissileDefinition land=null){
        var go=def.unitPrefab;
        var ship=go.GetComponent<Ship>();
        bool bunker=def.jsonKey==Bunker;
        def.code=bunker?"CG-52":"CG-47";
        def.description=bunker?"Two 61-cell VLS banks. 90 RIM-66H with booster, 12 RGM-109C, 20 RGM-109B, two Mk 45 127 mm and two Phalanx CIWS.":"Guided missile cruiser. Two twin-arm mounts with 44 RIM-66H each, eight RGM-84D Harpoons, two 127 mm guns and two 20 mm CIWS.";
        def.length=TicoLength;
        def.width=16.764f;
        def.height=50.8f;
        // The boot stripe of the new loft is centered at Y = 0.85 m.
        float level=PrepareHull(ship)-.85f;
        var datum=Artwork.PointAt(go.transform,def.code+" datum",Vector3.up*level,Quaternion.identity);
        var art=Artwork.Install(datum,bunker?"bunker.mesh.gz":"tico.mesh.gz");
        Artwork.BindCompartments(ship,art);
        var controller=go.AddComponent<Ticonderoga>();
        controller.ship=ship;
        controller.scanners=new[]{art["Air search"],art["Navigation low"],art["Navigation high"]};
        controller.screws=new[]{art["Screw port"],art["Screw starboard"]};
        controller.dishes=new Transform[4];
        for(int i=0;i<controller.dishes.Length;i++){
            var dish=art["Dish base "+i];
            art["Dish "+i].SetParent(dish,true);
            controller.dishes[i]=dish;
        }
        var sensors=go.GetComponentsInChildren<Radar>(true);
        var main=sensors.OrderByDescending(r=>r.RadarParameters.maxRange).First();
        foreach(var sensor in sensors)if(sensor!=main)Object.DestroyImmediate(sensor);
        var antenna=controller.scanners[0];
        var scanner=Artwork.PointAt(antenna.parent,def.code+" scanner",antenna.localPosition,Quaternion.identity);
        Fields.Set(main,"attachedUnit",ship);
        Fields.Set(main,"scanner",scanner);
        Fields.Set(main,"part",antenna.GetComponentInParent<ShipPart>(true));
        Fields.Empty(main,"rotators");
        Fields.Set(main,"radarCone",0f);
        var parameters=main.RadarParameters;
        parameters.maxRange=Mathf.Max(parameters.maxRange,TicoRoster.MaxMapRange);
        main.RadarParameters=parameters;
        main.activated=true;
        controller.sensor=main;
        ship.radar=main;

        var template=StationTemplate(donor,catalog);
        var turrets=new List<Turret>();
        if(bunker){
            InstallBunkerDeck(ship,controller,art,turrets,template,main,standard,land,seaRound);
        }else{
            InstallTicoDeck(ship,controller,art,turrets,template,main,standard,seaRound);
        }
        turrets.AddRange(ShipWeapons.InstallGuns(ship,art,donor,catalog,main,template,allocated,true));
        controller.mounts=turrets.ToArray();
        for(int i=0;i<turrets.Count;i++)turrets[i].GetComponent<NativeMount>().displayOrder=i;
    }

    private static void InstallTicoDeck(Ship ship,Ticonderoga controller,Dictionary<string,Transform> art,
                                       List<Turret> turrets,Turret template,Radar main,
                                       MissileDefinition standard,MissileDefinition seaRound){
        controller.displays=new Transform[4];
        controller.doors=new Transform[4];
        controller.axles=new Transform[2];
        controller.railFrames=new Transform[2];
        for(int i=0;i<2;i++){
            var yaw=art["Rail pedestal "+i];
            var pair=art["Rail pair "+i];
            var part=yaw.GetComponentInParent<ShipPart>(true);
            var baseFrame=Artwork.PointAt(yaw.parent,"CG-47 pedestal "+i,yaw.localPosition,
                yaw.localRotation*Quaternion.Euler(0,i==0?0:180,0));
            var ring=Artwork.PointAt(baseFrame,"CG-47 rail "+i,Vector3.zero,Quaternion.identity);
            yaw.SetParent(ring,true);
            // NO reads its own pivot back every physics tick. Keep a sibling
            // for the mesh, its two props and the corresponding spawn sockets.
            var up=Quaternion.Euler(-90,0,0);
            var native=Artwork.PointAt(ring,"CG-47 native pitch",Vector3.zero,up);
            var axle=Artwork.PointAt(ring,"Rail elevation",Vector3.zero,up);
            pair.SetParent(axle,true);
            controller.axles[i]=native;
            controller.railFrames[i]=axle;
            var ports=new Transform[2];
            for(int j=0;j<2;j++){
                var display=art["Standard display "+i+" "+j];
                display.SetParent(axle,true);
                var seat=Artwork.PointAt(axle,"Display rest "+j,display.localPosition,Quaternion.identity);
                display.SetParent(seat,true);
                display.localPosition=Vector3.zero;
                controller.displays[2*i+j]=display;
                // The native launcher hides port objects. Sockets never follow the cosmetic lift.
                ports[j]=Artwork.PointAt(axle,"Rail socket "+j,seat.localPosition,Quaternion.identity);
                var door=art["Rail door "+i+" "+j];
                var guide=Artwork.PointAt(door.parent,"Door rest "+i+" "+j,door.localPosition,door.localRotation);
                door.SetParent(guide,true);
                door.localPosition=Vector3.zero;
                controller.doors[2*i+j]=door;
            }
            var turret=AddMagazine(ship,standard,ring,native,ports,TicoRoster.Magazine,template,main,part,false);
            turrets.Add(turret);
        }
        var rack=art["Canister 0"];
        var bank=Artwork.PointAt(rack.parent,"CG-47 canisters",rack.localPosition,rack.localRotation);
        var mounts=new Transform[TicoRoster.Canisters];
        for(int i=0;i<mounts.Length;i++){
            var tube=art["Canister "+i];
            // Use the axis of each textured cylinder as the pose of its game effect.
            var bounds=tube.GetComponent<MeshFilter>().sharedMesh.bounds;
            var direction=new Vector3(i<4?1:-1,.7f,0).normalized;
            mounts[i]=Artwork.PointAt(tube,"Canister socket "+i,bounds.center,Quaternion.LookRotation(direction));
        }
        var axis=Artwork.PointAt(bank,"CG-47 rack elevation",Vector3.zero,Quaternion.identity);
        turrets.Add(AddMagazine(ship,seaRound,bank,axis,mounts,mounts.Length,template,main,rack.GetComponentInParent<ShipPart>(true),true));
    }

    private static Turret AddMagazine(Ship ship,MissileDefinition item,Transform anchor,Transform axis,
                                      Transform[] sockets,int count,Turret template,Radar radar,ShipPart part,bool fixedRack){
        var launcher=anchor.gameObject.AddComponent<MissileLauncher>();
        launcher.attachedUnit=ship;
        launcher.missile=item;
        launcher.info=item.unitPrefab.GetComponent<Missile>().GetWeaponInfo();
        launcher.ammo=count;
        launcher.Rearmable=false;
        Fields.Set(launcher,"launchTransforms",sockets);
        Fields.Set(launcher,"currentCell",0);
        Fields.Set(launcher,"maxAmmo",count);
        Fields.Set(launcher,"fireInterval",Mathf.Max(1f,launcher.info.fireInterval));
        Fields.Set(launcher,"ejectionVelocity",Vector3.forward*24f);
        // Use the game's published unit list. Detector callbacks can run before
        // the frame's queued detections have been delivered in NO 0.35.
        var turret=ShipWeapons.FitTurret(anchor.gameObject,ship,launcher,axis,template,radar,true,count,part);
        Fields.Set(turret,"newTargetSearchAfterFire",true);
        if(!fixedRack){
            // This instance must not share mutable animation state with a donor.
            Fields.Set(turret,"aimSolver",new AimSolver());
            if(Fields.Get<float>(turret,"targetAssessmentInterval")<=0f)
                Fields.Set(turret,"targetAssessmentInterval",2f);
            Fields.Set(turret,"traverseRate",Mark26Animation.YawRate);
            Fields.Set(turret,"elevationRate",Mark26Animation.PitchRate);
            Fields.Set(turret,"traverseRange",360f);
            Fields.Set(turret,"minElevation",Mark26Animation.Lowest);
            Fields.Set(turret,"maxElevation",Mark26Animation.Highest);
            Fields.Set(turret,"firesWithoutAiming",false);
        }
        return turret;
    }
}
}
