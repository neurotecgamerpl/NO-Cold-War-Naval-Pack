using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Object=UnityEngine.Object;

namespace ColdWarNaval {
internal static class ShipWeapons {
    internal static Turret FitTurret(GameObject host,Ship ship,Weapon weapon,Transform elevation,Turret template,
                                    Radar radar,bool datalink,int ammo,ShipPart part){
        var slot=new WeaponStation(ship,false,false,false,false);
        slot.Weapons.Add(weapon);slot.WeaponInfo=weapon.info;slot.Ammo=slot.FullAmmo=ammo;
        weapon.attachedUnit=ship;weapon.SetWeaponStation(slot);
        var marker=host.AddComponent<NativeMount>();marker.weapon=weapon;marker.capacity=ammo;marker.owner=ship;
        var turret=host.AddComponent<Turret>();
        foreach(var name in new[]{"traverseRate","traverseRange","elevationRate","minElevation","maxElevation",
                "targetAssessmentInterval","aimSolver","lockTime","armorTierOptimism"}){
            var field=Fields.Find(template,name);field.SetValue(turret,field.GetValue(template));
        }
        Fields.Set(turret,"attachedUnit",ship);
        Fields.Set(turret,"weaponStations",new[]{slot});
        Fields.Set(turret,"aimSafetyWeapon",weapon);
        Fields.Set(turret,"elevationTransform",elevation);
        Fields.Set(turret,"criticalParts",part?new UnitPart[]{part}:new UnitPart[0]);
        Fields.Empty(turret,"firingCones");
        var mode=Fields.Find(turret,"targetAcquisitionMode");
        mode.SetValue(turret,Enum.Parse(mode.FieldType,datalink?"datalink":"assignedTargetDetectors"));
        Fields.Set(turret,"targetDetectors",new List<TargetDetector>{radar});
        Fields.Set(turret,"firesWithoutAiming",weapon is MissileLauncher);
        Fields.Set(turret,"newTargetSearchAfterFire",false);
        return turret;
    }

    private sealed class GunDonor {
        public Gun gun;
        public Turret turret;
    }

    internal static Turret[] InstallGuns(Ship ship,Dictionary<string,Transform> art,ShipDefinition hull,
                                     Encyclopedia catalog,Radar radar,Turret fallback,List<Object> allocated,bool tico=false,bool orlan=false){
        bool sarych=LiveLoadout.IsSarych(ship);
        string prefix=LiveLoadout.IsKidd(ship)?"DDG-993":LiveLoadout.IsBunker(ship)?"CG-52":"CG-47";
        var candidates=new List<GunDonor>();
        foreach(var def in new[]{hull}.Concat(catalog.ships).Distinct()){
            if(!def || !def.unitPrefab || def.jsonKey==Catalog.Atlant || def.jsonKey==Catalog.Bunker || def.jsonKey==Catalog.Tico || def.jsonKey==Catalog.Kidd || def.jsonKey==Catalog.Orlan || def.jsonKey==Catalog.Sarych || !string.IsNullOrEmpty(def.WorkshopTag))continue;
            var slotOwners=new Dictionary<Gun,Turret>();
            foreach(var turret in def.unitPrefab.GetComponentsInChildren<Turret>(true)){
                foreach(var slot in turret.GetWeaponStations() ?? new WeaponStation[0]){
                    if(slot==null || slot.Weapons==null)continue;
                    foreach(var gun in slot.Weapons.OfType<Gun>())if(gun)slotOwners[gun]=turret;
                }
            }
            foreach(var gun in def.unitPrefab.GetComponentsInChildren<Gun>(true)){
                if(!gun.info || gun.info.energy || gun.info.nuclear || gun.info.muzzleVelocity<=0f)continue;
                Turret turret;
                if(!slotOwners.TryGetValue(gun,out turret))turret=gun.GetComponentInParent<Turret>(true) ?? fallback;
                candidates.Add(new GunDonor{gun=gun,turret=turret});
            }
        }
        if(candidates.Count==0)throw new InvalidOperationException("No conventional naval Gun asset in the game catalog");
        var large=candidates.OrderByDescending(c=>c.gun.info.massPerRound).First();
        // The native MBT's ordinary 130 mm Gun supplies the shell, impact effects and HUD data.
        var ground=catalog.vehicles.Where(d=>d && d.unitPrefab && string.IsNullOrEmpty(d.WorkshopTag))
            .SelectMany(d=>d.unitPrefab.GetComponentsInChildren<Gun>(true).Select(g=>new {vehicle=d.jsonKey,gun=g}))
            .Where(item=>item.gun && item.gun.info && !item.gun.info.energy && !item.gun.info.nuclear &&
                !Fields.Get<MissileDefinition>(item.gun,"guidedProjectile"));
        var ordinary=ground.Select(d=>new {d.gun,priority=ShellPreference(d.vehicle,d.gun.info)})
            .Where(d=>d.priority>0).OrderByDescending(d=>d.priority).ThenByDescending(d=>d.gun.info.massPerRound)
            .Select(d=>d.gun).FirstOrDefault();
        if(!ordinary)throw new InvalidOperationException("No stock conventional tank or artillery shell found.");
        var small=candidates.Where(c=>!Fields.Get<MissileDefinition>(c.gun,"guidedProjectile"))
            .OrderByDescending(c=>Fields.Get<float>(c.gun,"fireRate")).First();
        var heavyInfo=Info(ordinary,tico?Mk45Card.Title:orlan?Ak100Card.Title:"AK-130",allocated);
        var lightInfo=Info(small.gun,tico?"20 mm CIWS":"AK-630",allocated);
        heavyInfo.targetRequirements=large.gun.info.targetRequirements;heavyInfo.effectiveness=large.gun.info.effectiveness;
        bool ticoGunProfile=tico && Mk45Card.UsesTicoProfile(ship);
        if(tico)Mk45Card.Apply(heavyInfo,lightInfo,ship);
        if(orlan){
            // Nuclear Option uses WeaponInfo for a conventional round. Keep a
            // separate, lighter game profile without editing the shared asset.
            Ak100Card.Apply(heavyInfo,lightInfo);
            heavyInfo.massPerRound*=.75f;
            heavyInfo.pierceDamage*=.75f;
            heavyInfo.blastDamage*=.75f;
            lightInfo.description="Prj. 1144 AK-630";
        }
        if(!tico && !orlan){
            var requirements=heavyInfo.targetRequirements;requirements.maxRange=NavalCannon.Range;heavyInfo.targetRequirements=requirements;
            heavyInfo.fireInterval=60f/NavalCannon.Rpm;
        }
        // Use the existing naval BulletSim profile. Each card sets its own range.
        if(!tico || ticoGunProfile){
            heavyInfo.muzzleVelocity=Mathf.Max(650f,heavyInfo.muzzleVelocity);
            heavyInfo.maxSpeed=heavyInfo.muzzleVelocity;heavyInfo.gravMult=1f;heavyInfo.dragCoef=0f;
        }
        var obstructionMeshes=art.Where(pair=>DeckGunClearance.Solid(pair.Key)).Select(pair=>pair.Value.GetComponent<MeshFilter>()).ToArray();
        var mounts=new Turret[sarych?6:tico?4:orlan?10:7];
        for(int i=0;i<mounts.Length;i++){
            bool heavy=i==0 || ((tico || orlan || sarych) && i==1);
            var donor=heavy?large:small;var info=heavy?heavyInfo:lightInfo;
            var yaw=art["Gun mount "+i];var pitch=art["Gun elevation "+i];
            var part=yaw.GetComponentInParent<ShipPart>(true);
            var fixedBase=Artwork.PointAt(yaw.parent,"Gun foundation "+i,yaw.localPosition,yaw.localRotation);
            int side=(orlan || sarych)?(heavy?0:i%2==0?-1:1):tico?(heavy?0:i==2?-1:1):(i<3?0:i%2==1?-1:1);
            Vector3[] tips=null;
            if(orlan || sarych){
                float heading=heavy?(sarych && i==0?0f:180f):side*90f;
                fixedBase.localRotation*=Quaternion.AngleAxis(heading,Vector3.up);
                var ring=Artwork.PointAt(fixedBase,"Gun mount "+i,Vector3.zero,Quaternion.identity);
                var axis=Artwork.PointAt(ring,"AK elevation "+i,ring.InverseTransformPoint(pitch.position),Quaternion.identity);
                yaw.name=(sarych?"Sarych":"Orlan")+" turret cover "+i;
                yaw.SetParent(ring,true);pitch.SetParent(axis,true);
                yaw=ring;pitch=axis;
                tips=sarych && heavy?new[]{new Vector3(-.475f,0,6.41f),new Vector3(.475f,0,6.41f)}
                    :new[]{Vector3.forward*(heavy?6.10f:1.62f)};
            }else if(tico){
                // The four source meshes are posed in ship coordinates. Native
                // turrets expect all local forward axes to coincide with +Z.
                float heading=i==1?180f:side*90f;
                fixedBase.localRotation*=Quaternion.AngleAxis(heading,Vector3.up);
                var ring=Artwork.PointAt(fixedBase,prefix+" mount "+i,Vector3.zero,Quaternion.identity);
                var axis=Artwork.PointAt(ring,prefix+" elevation "+i,Vector3.zero,Quaternion.identity);
                yaw.SetParent(ring,true);
                pitch.SetParent(axis,true);
                yaw=ring;pitch=axis;
                tips=new[]{Vector3.forward*(heavy?Mk45Card.VisualLength(ship):1.604f)};
            }else{
                yaw.SetParent(fixedBase,true);pitch.SetParent(yaw,true);
                if(i>=3)fixedBase.localRotation*=Quaternion.AngleAxis(side*90f,Vector3.up);
            }
            var gun=CopyGun(donor.gun,heavy?ordinary:small.gun,ship,pitch,info,heavy,tips,tico && !heavy);
            var guard=gun.gameObject.AddComponent<DeckGunClearance>();
            guard.ship=ship;guard.barrel=pitch;guard.side=side;
            guard.ak100=orlan && heavy;
            if(guard.ak100){
                Ak100Card.ApplyCadence(gun);
                Fields.Set(gun,"bulletSelfDestruct",NavalCannon.MaxLife);
            }
            guard.mk45=tico && heavy;
            if(guard.mk45){
                Mk45Card.ApplyRate(gun);
                // Use the built-in game option and the existing naval lifetime
                // budget instead of inheriting the tank prefab's short timeout.
                Fields.Set(gun,"proximityTimer",true);
                Fields.Set(gun,"bulletSelfDestruct",NavalCannon.MaxLife);
            }
            guard.muzzles=Fields.Get<Transform[]>(gun,"muzzles");
            guard.hull=obstructionMeshes;
            mounts[i]=FitTurret(yaw.gameObject,ship,gun,pitch,donor.turret,radar,heavy,gun.ammo,part);
            if(heavy && (!tico || ticoGunProfile)){
                var solver=new AimSolver();
                Fields.Set(solver,"artillery",true);
                Fields.Set(solver,"allowHighTrajectory",false);
                Fields.Set(solver,"artilleryDragCoef",0f);
                Fields.Set(mounts[i],"aimSolver",solver);
                Fields.Set(mounts[i],"maxElevation",Mathf.Max(45f,Fields.Get<float>(mounts[i],"maxElevation")));
            }
        }
        Plugin.Log.LogInfo((sarych?"Sarych":tico?prefix:orlan?"Orlan":"Atlant")+" gun assets | "+heavyInfo.shortName+"="+ordinary.info.weaponName+" | "+lightInfo.shortName+"="+small.gun.info.weaponName+
                           (ticoGunProfile?" | Mk 45 "+Mk45Card.Rpm+" RPM":"")+
                           (orlan?" | ORLAN-R02 | AK-100 2 x "+Ak100Card.Rpm+" RPM":""));
        return mounts;
    }
    private static int ShellPreference(string vehicle,WeaponInfo info){
        string label=(info.weaponName+" "+info.shortName).Replace(" ","").ToLowerInvariant();
        if(label.Contains("rail") || label.Contains("coil") || label.Contains("gauss"))return 0;
        bool tank=vehicle=="MBT" || vehicle=="MBT1";
        if(label.Contains("130mmcannon"))return tank?4:3;
        if(tank && info.gravMult>0f)return 2;
        return vehicle=="HLT-MArt" && info.gravMult>0f?1:0;
    }
    private static WeaponInfo Info(Gun original,string name,List<Object> allocated){
        var info=Object.Instantiate(original.info);allocated.Add(info);
        info.name="cwnp_"+name;info.shortName=info.weaponName=name;info.hideInDisplay=false;return info;
    }
    private static Gun CopyGun(Gun source,Gun shell,Ship ship,Transform pitch,WeaponInfo info,bool heavy,Vector3[] single,bool phalanx){
        var host=Artwork.PointAt(pitch,info.shortName+" gun",Vector3.zero,Quaternion.identity).gameObject;
        var sound=source.GetComponent<AudioSource>();
        for(int i=0;i<(heavy?1:2);i++){
            var copy=host.AddComponent<AudioSource>();copy.playOnAwake=false;copy.spatialBlend=1;
            copy.minDistance=sound?sound.minDistance:20f;copy.maxDistance=sound?sound.maxDistance:2000f;
            if(sound){copy.rolloffMode=sound.rolloffMode;copy.outputAudioMixerGroup=sound.outputAudioMixerGroup;}
            if(phalanx){
                // Keep both voices prominent in freecam. Leave the far cutoff
                // and the player's mixer group unchanged.
                copy.priority=80;
                copy.minDistance=Mathf.Max(copy.minDistance,Mathf.Min(65f,copy.maxDistance*.4f));
            }
        }
        var gun=host.AddComponent<Gun>();
        foreach(var name in new[]{"fireRate","reloadTime","ForceServerAuthority","volume","magazineCapacity","magazines"}){
            var field=Fields.Find(source,name);field.SetValue(gun,field.GetValue(source));
        }
        foreach(var name in new[]{"tracerColor","tracerRatio","tracerSize","guidedProjectile","bulletSelfDestruct","bulletSpread",
            "proximityTimer","impactEffectGround","impactEffectArmor","impactEffectWater","impactEffectConcrete","selfDestructEffect"}){
            var field=Fields.Find(shell,name);field.SetValue(gun,field.GetValue(shell));
        }
        Fields.Set(gun,"fireSounds",heavy?new[]{NavalAudio.Heavy.Clip}:new AudioClip[0]);
        // Gun.Awake writes its volume to both AudioSources. The dedicated
        // CG-47 mix leaves headroom for the overlapping attack and loop.
        if(phalanx)Fields.Set(gun,"volume",1f);
        Fields.Set(gun,"fireStart",heavy?null:(phalanx?NavalAudio.PhalanxStart:NavalAudio.BurstStart).Clip);
        Fields.Set(gun,"fireSustained",heavy?null:(phalanx?NavalAudio.PhalanxLoop:NavalAudio.BurstLoop).Clip);
        Fields.Set(gun,"fireEnd",heavy?null:(phalanx?NavalAudio.PhalanxEnd:NavalAudio.BurstEnd).Clip);
        Fields.Set(gun,"pitch",1f);Fields.Set(gun,"pitchVariation",0f);Fields.Set(gun,"modifyPitch",false);
        Fields.Set(gun,"startLoaded",true);
        var tips=single ?? (heavy?new[]{new Vector3(-.48f,0,6.42f),new Vector3(.48f,0,6.42f)}:new[]{new Vector3(0,0,1.52f)});
        var muzzles=tips.Select((p,i)=>Artwork.PointAt(pitch,"Muzzle "+i,p,Quaternion.identity)).ToArray();
        Fields.Set(gun,"muzzles",muzzles);
        var flashes=Fields.Get<ParticleSystem[]>(shell,"muzzleParticles");
        var flash=flashes==null?null:flashes.FirstOrDefault(e=>e && e.GetComponentsInChildren<Component>(true)
            .All(c=>c is Transform || c is ParticleSystem || c is Renderer));
        var effects=new List<ParticleSystem>();
        if(flash)foreach(var muzzle in muzzles){
            var copy=Object.Instantiate(flash,muzzle,false);copy.transform.localPosition=Vector3.zero;
            copy.transform.localRotation=Quaternion.identity;effects.Add(copy);
        }
        Fields.Set(gun,"muzzleParticles",effects.ToArray());
        if(heavy && tips.Length==1){
            Fields.Set(gun,"fireRate",Fields.Get<float>(shell,"fireRate"));
        }
        if(heavy && tips.Length==2){
            var pair=host.AddComponent<NavalCannon>();pair.barrels=muzzles;pair.flashes=effects.ToArray();
            Fields.Set(gun,"fireRate",NavalCannon.Rpm);
            Fields.Set(gun,"volume",1f);
            Fields.Set(gun,"bulletSelfDestruct",NavalCannon.MaxLife);
        }
        Fields.Set(gun,"velocityInherit",ship.GetComponent<Rigidbody>());
        int capacity=Math.Max(1,Fields.Get<int>(source,"magazineCapacity"));
        int total=capacity*(1+Math.Max(0,Fields.Get<int>(gun,"magazines")));
        // Keep the stock ammunition budget, without introducing the donor railgun recharge between rounds.
        Fields.Set(gun,"magazineCapacity",heavy?total:capacity);
        if(heavy)Fields.Set(gun,"magazines",0);
        gun.info=info;gun.attachedUnit=ship;gun.Rearmable=source.Rearmable;gun.ammo=total;
        return gun;
    }
}
}
