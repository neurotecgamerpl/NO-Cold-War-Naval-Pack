using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using UnityEngine;
using Object=UnityEngine.Object;

namespace ColdWarNaval {
// These are game assets. The two definitions own independent WeaponInfo and
// effect timelines. The original CWSP and stock objects must remain shared as-is.
internal static class TicoAssets {
    private const float Loaded=707f, Empty=350f;

    internal static void Configure(MissileDefinition item,bool standard,List<Object> allocated){
        bool vls=item.jsonKey==Catalog.Boosted;
        var go=item.unitPrefab;
        var actor=go.GetComponent<Missile>();
        var info=Object.Instantiate(actor.GetWeaponInfo());
        allocated.Add(info);
        info.name=item.jsonKey+"Info";
        info.shortName=item.code=standard?"RIM-66H":"RGM-84D";
        info.weaponName=item.unitName;
        info.description=item.description=vls?"CG-52 vertical launch, boosted":standard?"CG-47 twin-rail magazine":"RGM-84D. Ships only. Minimum range 2 km.";
        info.weaponPrefab=go;
        info.hideInDisplay=false;
        info.nuclear=false;
        info.blastDamage=standard?60f:225f;
        info.maxSpeed=GamePace.MaxMach(standard)*LevelInfo.GetSpeedOfSound(0);
        Fields.Set(actor,"info",info);
        Fields.Set(actor,"blastYield",info.blastDamage);
        Artwork.MaskStock(go);
        var mesh=Artwork.Install(go.transform,vls?"standard-vls.mesh.gz":standard?"standard.mesh.gz":"harpoon.mesh.gz");
        var size=mesh[standard?"Standard":"Harpoon"].GetComponent<MeshFilter>().sharedMesh.bounds.size;
        item.length=size.z;
        if(vls){
            var bounds=mesh["Standard"].GetComponent<MeshFilter>().sharedMesh.bounds;
            bounds.Encapsulate(mesh["Booster"].GetComponent<MeshFilter>().sharedMesh.bounds);
            item.length=bounds.size.z;
        }
        item.width=size.x;
        item.height=size.y;
        if(standard){
            var req=info.targetRequirements;
            req.maxRange=TicoRoster.MaxMapRange;
            req.minAltitude=0f;
            info.targetRequirements=req;
            item.mass=info.massPerRound=Loaded;
            Fields.Set(actor,"mass",Loaded);
            Fields.Set(item,"cachedMass",null);
            // The cloned CWSP skin has its own update component. Keep the pack's
            // MapArc and FlightSmoke, and give this item only one pace timeline.
            foreach(var component in go.GetComponents<MonoBehaviour>()){
                if(!component)continue;
                switch(component.GetType().FullName){
                    case "S75Pack.GameFlight": Object.DestroyImmediate(component); break;
                    case "S75Pack.PackBurnMass": Fields.Set(component,"dryMass",Empty); break;
                    case "S75Pack.FlightSmoke":
                        Fields.Set(component,"singleTail",size.z*.5f);
                        Fields.Set(component,"singleBurn",GamePace.Duration);
                        Fields.Set(component,"ignitionDelay",0f);
                        break;
                }
            }
            if(vls){
                var booster=go.GetComponentInChildren<VLSBooster>(true);
                // Keep the game component and bind the separate mesh to its disposable visual node.
                if(booster && booster.transform!=go.transform){
                    mesh["Booster"].SetParent(booster.transform,true);
                    Plugin.Log.LogInfo("CG-52 RIM-66H | native VLS booster");
                }else{
                    // Some CWSP builds supply the initial stage without a separate Unity object.
                    go.AddComponent<BunkerBoosterDisplay>().tail=mesh["Booster"];
                    Plugin.Log.LogInfo("CG-52 RIM-66H | pack booster intro");
                }
            }else foreach(var extra in go.GetComponentsInChildren<VLSBooster>(true))Object.DestroyImmediate(extra);
            actor.boosterIsAttached=false;
            SetTimeline(actor,info.maxSpeed,size.z*.5f);
        }else{
            var req=info.targetRequirements;
            req.minRange=NavalRanges.Minimum(item.jsonKey);
            info.targetRequirements=req;
            info.effectiveness=new RoleIdentity{antiSurface=1f};
            var cruise=go.GetComponentInChildren<OpticalSeekerCruiseMissile>(true);
            Fields.Set(cruise,"altitudeTarget",GamePace.WaterOffset);
            Fields.Set(cruise,"tangibleDelay",Mathf.Max(.65f,Fields.Get<float>(cruise,"tangibleDelay")));
            Catalog.ClearCruiseBonuses(cruise);
        }
        var pace=go.AddComponent<GamePace>();
        pace.standard=standard;
        pace.boostedIntro=vls && go.GetComponent<BunkerBoosterDisplay>()!=null;
    }

    private static void SetTimeline(Missile actor,float speed,float tail){
        var original=Fields.Get<Array>(actor,"motors");
        var template=original.Cast<object>().Last(s=>s!=null && Fields.Get<float>(s,"fuelMass")>0f);
        var copy=AccessTools.Method(typeof(object),"MemberwiseClone");
        var frames=Array.CreateInstance(original.GetType().GetElementType(),2);
        for(int i=0;i<2;i++){
            var frame=copy.Invoke(template,null);
            float seconds=i==0?GamePace.Intro:GamePace.Duration-GamePace.Intro;
            Fields.Set(frame,"burnTime",seconds);
            Fields.Set(frame,"fuelMass",(Loaded-Empty)*seconds/GamePace.Duration);
            Fields.Set(frame,"topSpeed",speed);
            Fields.Set(frame,"burnRate",0f);
            Fields.Set(frame,"activated",false);
            Fields.Set(frame,"delayTimer",0f);
            if(i==1)Fields.Set(frame,"startupSource",null);
            frames.SetValue(frame,i);
        }
        var effects=Fields.Get<ParticleSystem[]>(template,"particleSystems");
        if(effects!=null)foreach(var effect in effects){
            if(effect && effect.transform.IsChildOf(actor.transform))effect.transform.localPosition=Vector3.back*tail;
        }
        Fields.Set(actor,"motors",frames);
    }

    // Opt into the existing map animation by definition key. It is intentionally
    // owned by CWSP, so its transition distance and curve have one source.
    internal static void AttachMapAnimation(Harmony harmony){
        try{
            var rules=AccessTools.TypeByName("S75Pack.Rules");
            var method=rules==null?null:AccessTools.Method(rules,"HasMapArc",new[]{typeof(Unit)});
            if(method==null || method.ReturnType!=typeof(bool)){
                Plugin.Log.LogWarning("CWSP map animation unavailable for CG-47 and CG-52.");
                return;
            }
            harmony.Patch(method,postfix:new HarmonyMethod(typeof(TicoAssets),nameof(IncludeStandard)));
        }catch(Exception e){
            Plugin.Log.LogWarning("Ticonderoga-class map animation: "+e.Message);
        }
    }
    private static void IncludeStandard(Unit __0,ref bool __result){
        if(!__result && __0 && __0.definition && (__0.definition.jsonKey==Catalog.Standard || __0.definition.jsonKey==Catalog.Boosted))__result=true;
    }
}
}
