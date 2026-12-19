using System.Collections.Generic;
using UnityEngine;

namespace ColdWarNaval {
// The two Orlan slots share a HUD card. Each Gun keeps its own native clock.
internal static class Ak100Card {
    internal const string Title="AK-100 100 mm", Asset="cwnp_"+Title;
    internal const float Rpm=50f, Interval=60f/Rpm;
    internal const float Minimum=100f, Maximum=21000f, MissileMaximum=5000f;

    internal static void Apply(WeaponInfo card,WeaponInfo light){
        card.name=Asset;
        card.description="AK-100 100 mm. 50 RPM per turret (100 RPM combined). Range 100 m to 21 km, up to 5 km against missiles.";
        card.fireInterval=Interval;
        var limits=card.targetRequirements;
        limits.minRange=Minimum;
        limits.maxRange=Maximum;
        limits.maxSpeed=Mathf.Max(limits.maxSpeed,light.targetRequirements.maxSpeed);
        limits.maxAltitude=Mathf.Max(limits.maxAltitude,light.targetRequirements.maxAltitude);
        card.targetRequirements=limits;
        var roles=card.effectiveness;
        roles.antiMissile=1f;
        card.effectiveness=roles;
    }

    internal static void ApplyCadence(Gun gun){
        if(!LiveLoadout.IsOrlan(gun.attachedUnit) || !gun.info || gun.info.name!=Asset)return;
        Fields.Set(gun,"fireRate",Rpm);
        Fields.Set(gun,"fireInterval",Interval);
        gun.info.fireInterval=Interval;
    }

    internal static bool Allowed(Unit item,float distanceSquared){
        if(!item || item.disabled)return false;
        float max=item is Missile?MissileMaximum:Maximum;
        return distanceSquared>=Minimum*Minimum && distanceSquared<=max*max;
    }

    // Keep the game ordering on each turret's own list. Use the same origin
    // in the candidate pass and the final check, including on a moving ship.
    internal static void Filter(Turret turret,List<Unit> items){
        if(items==null || items.Count==0)return;
        var mount=turret.GetComponent<NativeMount>();
        var gun=mount?mount.weapon as Gun:null;
        if(!gun || !gun.info || gun.info.name!=Asset)return;
        var guard=gun.GetComponent<DeckGunClearance>();
        var origin=guard && guard.barrel?guard.barrel.position:turret.transform.position;
        int keep=0;
        for(int i=0;i<items.Count;i++){
            Unit item=items[i];
            if(item && Allowed(item,(item.transform.position-origin).sqrMagnitude))items[keep++]=item;
        }
        if(keep<items.Count)items.RemoveRange(keep,items.Count-keep);
    }
}
}
