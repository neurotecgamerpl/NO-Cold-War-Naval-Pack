using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Object=UnityEngine.Object;

namespace ColdWarNaval {
internal static partial class Catalog {
    internal const string Bunker="cwnp_CG52", Boosted="cwnp_RIM66H_VLS";
    internal const string TomB="cwnp_RGM109B", TomC="cwnp_RGM109C";

    private static void ConfigureTomahawk(MissileDefinition item,List<Object> allocated){
        bool land=item.jsonKey==TomC;
        var go=item.unitPrefab;
        var actor=go.GetComponent<Missile>();
        var info=Object.Instantiate(actor.GetWeaponInfo());
        allocated.Add(info);
        info.name=item.jsonKey+"Info";
        info.shortName=item.code=land?"RGM-109C":"RGM-109B";
        info.weaponName=item.unitName;
        info.description=item.description=(land?"Ground vehicles and buildings only.":"Ships only.")+
            " 460 km, Mach 0.75, 30 m over water, 450 kg TNT.";
        info.weaponPrefab=go;
        info.hideInDisplay=false;
        info.overHorizon=true;
        info.nuclear=false;
        info.blastDamage=BunkerRules.Damage;
        info.maxSpeed=CruiseCap(item.jsonKey);
        info.effectiveness=new RoleIdentity{antiSurface=1f};
        var req=info.targetRequirements;
        req.minRange=NavalRanges.Minimum(item.jsonKey);
        req.maxRange=BunkerRules.MapRange;
        req.minAltitude=-100f;
        req.maxAltitude=float.MaxValue;
        req.minValue=0f;
        req.lineOfSight=false;
        info.targetRequirements=req;
        Fields.Set(actor,"info",info);
        Fields.Set(actor,"blastYield",info.blastDamage);
        var cruise=go.GetComponentInChildren<OpticalSeekerCruiseMissile>(true);
        Fields.Set(cruise,"altitudeTarget",BunkerRules.SeaHeight);
        Fields.Set(cruise,"tangibleDelay",Mathf.Max(.65f,Fields.Get<float>(cruise,"tangibleDelay")));
        ClearCruiseBonuses(cruise);
        // Preserve the registered game prefab and its startup callbacks.
        TomahawkPlayback.CopyPreset(actor,info.maxSpeed);
        Fields.Set(actor,"armorProperties",Cg52Balance.Profile(Fields.Get<ArmorProperties>(actor,"armorProperties")));
        go.AddComponent<TomahawkPlayback>();
        Artwork.MaskStock(go);
        var art=Artwork.Install(go.transform,land?"tomahawk-c.mesh.gz":"tomahawk-b.mesh.gz");
        var display=go.AddComponent<TomahawkWings>();
        display.port=art["Wing port"];
        display.starboard=art["Wing starboard"];
        display.showAfter=Mathf.Max(0f,Fields.Get<float>(cruise,"finDelay"));
        var bounds=art["Tomahawk"].GetComponent<MeshFilter>().sharedMesh.bounds;
        foreach(var wing in new[]{display.port,display.starboard}){
            var surface=wing.GetComponent<MeshFilter>().sharedMesh.bounds;
            surface.center+=wing.localPosition;
            bounds.Encapsulate(surface);
        }
        var size=bounds.size;
        item.length=size.z;item.width=size.x;item.height=size.y;
    }

    private static void InstallBunkerDeck(Ship ship,Ticonderoga controller,Dictionary<string,Transform> art,
                                          List<Turret> turrets,Turret template,Radar main,
                                          MissileDefinition standard,MissileDefinition land,MissileDefinition sea){
        var items=new[]{standard,land,sea};
        var lids=controller.vlsLids=new Transform[BunkerRules.Cells*2];
        var up=Quaternion.LookRotation(Vector3.up,Vector3.back);
        for(int slot=0;slot<BunkerRules.Groups;slot++){
            int bank=slot%2;
            var surface=art["VLS bank "+bank];
            var part=surface.GetComponentInParent<ShipPart>(true);
            var item=items[slot/2];
            string id="CG-52 "+(bank==0?"fore ":"aft ")+item.code;
            var marker=Artwork.PointAt(surface,id,Vector3.zero,Quaternion.identity);
            var axis=Artwork.PointAt(marker,"Display axis",Vector3.zero,Quaternion.identity);
            int capacity=BunkerRules.Capacity(slot);
            var ports=new Transform[capacity];
            for(int j=0;j<capacity;j++){
                int cell=BunkerRules.Lid(slot,j);
                if(lids[cell])throw new InvalidOperationException("Duplicate CG-52 lid "+cell);
                var lid=art["VLS lid "+cell];
                // The socket stays on the deck even when the visible lid moves.
                lid.SetParent(surface,true);
                var pivot=Artwork.PointAt(surface,"Hinge "+cell,lid.localPosition,lid.localRotation);
                lid.SetParent(pivot,true);
                lid.localPosition=Vector3.zero;
                lid.localRotation=Quaternion.identity;
                lids[cell]=lid;
                ports[j]=Artwork.PointAt(pivot,"VLS socket "+cell,new Vector3(0,.08f,.40f),up);
            }
            var turret=AddMagazine(ship,item,marker,axis,ports,capacity,template,main,part,true);
            Fields.Set(turret,"aimSolver",new AimSolver());
            turrets.Add(turret);
        }
        if(lids.Any(t=>!t))throw new InvalidOperationException("Incomplete CG-52 deck");
    }
}
}
