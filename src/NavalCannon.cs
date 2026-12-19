using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
// Shared display text, distinct per-hull settings. Both clones are present
// in the same catalogue, so never cache a global current ship or range.
internal static class Mk45Card {
    internal const string Title="Mk 45 127 mm";
    internal const string TicoAsset="cwnp_CG47_Mk45";
    internal const float Rpm=20f,Interval=60f/Rpm;
    internal static void ApplyRate(Gun clone){
        // CopyGun has already copied the donor. Keep both game fields in sync
        // whether Awake runs on this object or on the later mission clone.
        Fields.Set(clone,"fireRate",Rpm);
        Fields.Set(clone,"fireInterval",Interval);
    }
    internal const float MissileRange=5000f;
    // Keep the particle anchor at the end of the TC01 artwork.
    internal static float VisualLength(Unit ship){return LiveLoadout.IsBunker(ship)?7.874f:6.858f;}
    internal const float MinRange=100f,TicoRange=23000f,BunkerRange=36000f;
    internal static bool UsesTicoProfile(Unit owner){
        return LiveLoadout.IsTico(owner) || LiveLoadout.IsKidd(owner);
    }
    internal static float MaxRange(Unit owner){
        return UsesTicoProfile(owner)?TicoRange:BunkerRange;
    }
    internal static void Apply(WeaponInfo card,WeaponInfo airCard,Unit owner){
        float range=MaxRange(owner);
        if(UsesTicoProfile(owner))card.name=TicoAsset;
        card.fireInterval=Interval;
        card.description="Mk 45 127 mm. "+Rpm+" RPM per mount. Range 100 m to "+(int)(range/1000f)+" km. Missile targets up to 5 km.";
        var limits=card.targetRequirements;
        limits.minRange=MinRange;
        limits.maxRange=range;
        limits.maxAltitude=Mathf.Max(limits.maxAltitude,airCard.targetRequirements.maxAltitude);
        limits.maxSpeed=Mathf.Max(limits.maxSpeed,airCard.targetRequirements.maxSpeed);
        card.targetRequirements=limits;
        var roles=card.effectiveness;
        roles.antiAir=1f;
        roles.antiMissile=1f;
        card.effectiveness=roles;
    }
    internal static bool InRange(float distanceSquared,float max){
        return distanceSquared>=MinRange*MinRange && distanceSquared<=max*max;
    }
    internal static bool Allowed(Unit item,float distanceSquared,float max){
        return item && !item.disabled && InRange(distanceSquared,item is Missile?MissileRange:max);
    }
    // Preserve native priority order and only edit this turret's scratch list.
    internal static void Filter(Vector3 origin,System.Collections.Generic.List<Unit> items,float max){
        if(items==null)return;
        int n=0;
        for(int i=0;i<items.Count;i++){
            var item=items[i];
            if(item && Allowed(item,(item.transform.position-origin).sqrMagnitude,max))
                items[n++]=item;
        }
        if(n<items.Count)items.RemoveRange(n,items.Count-n);
    }
    // Called after the DDG-993 host/owner check. Its additional rail slots
    // change the display order, so recognize the fitted gun by its card.
    internal static bool FilterKidd(Turret turret,System.Collections.Generic.List<Unit> items){
        var mount=turret.GetComponent<NativeMount>();
        if(!mount || !(mount.weapon is Gun) || !mount.weapon.info || mount.weapon.info.name!=TicoAsset)return false;
        Filter(turret.transform.position,items,TicoRange);
        return true;
    }
    internal static Unit AirTarget(Unit target){
        return target && !target.disabled && (target is Aircraft || target is Missile)?target:null;
    }
}
public sealed class NavalCannon:MonoBehaviour {
    internal const float Range=23000f,Rpm=70f,MaxLife=120f;
    public Transform[] barrels;
    public ParticleSystem[] flashes;
    int next;
    readonly Transform[] selectedBarrel=new Transform[1];
    readonly ParticleSystem[] selectedFlash=new ParticleSystem[1];
    internal void Select(ref Transform[] muzzles,ref ParticleSystem[] particles){
        selectedBarrel[0]=barrels[next];muzzles=selectedBarrel;
        if(flashes.Length==2){selectedFlash[0]=flashes[next];particles=selectedFlash;}
        next=1-next;
    }
}
// The native gun emits one projectile for EVERY transform in its muzzle array on each tick.
// Both local and replicated single shots enter SpawnBullet.
[HarmonyPatch(typeof(Gun),"SpawnBullet")]
internal static class AlternateNavalBarrel {
    static void Prefix(Gun __instance,ref Transform[] ___muzzles,ref ParticleSystem[] ___muzzleParticles){
        if(__instance.info && __instance.info.name=="cwnp_AK-130"){
            var cannon=__instance.GetComponent<NavalCannon>();
            if(cannon)cannon.Select(ref ___muzzles,ref ___muzzleParticles);
        }
    }
}
[HarmonyPatch(typeof(BulletSim),"AddBullet")]
internal static class NavalShellRange {
    static void Prefix(WeaponInfo ___weaponInfo,Vector3 __1,ref float __3){
        if(!___weaponInfo)return;
        var key=___weaponInfo.name;
        if(key=="cwnp_AK-130" || key==Mk45Card.TicoAsset || key==Ak100Card.Asset){
            float horizontal=new Vector2(__1.x,__1.z).magnitude;
            float range=key==Ak100Card.Asset?Ak100Card.Maximum:
                key==Mk45Card.TicoAsset?Mk45Card.TicoRange:NavalCannon.Range;
            __3=Mathf.Min(NavalCannon.MaxLife,range/Mathf.Max(1f,horizontal));
        }
    }
}
}
