using UnityEngine;

namespace ColdWarNaval {
// ShipInfo is in km/h (the 0.35 encyclopedia divides by 3.6), while
// Rigidbody.linearVelocity is in m/s. See docs/SHIP_SPEEDS.md for sources.
public sealed class FleetSpeed : MonoBehaviour {
    public Ship vessel;
    public float maxMetresPerSecond;

    internal static float Knots(string key){
        switch(key){
            case Catalog.Atlant:
            case Catalog.Tico:
            case Catalog.Bunker: return 32.5f;
            case Catalog.Orlan: return 31f;
            case Catalog.Sarych: return 32.7f;
            case Catalog.Kidd: return 30f;
            default: return 0f;
        }
    }

    // Called once on the pack's inactive template. Live ships inherit its
    // serialized data. The original ShipInfo object may be shared by stock units.
    internal static void Install(Ship owner){
        var def=owner.definition as ShipDefinition;
        if(!def || owner.GetComponent<FleetSpeed>())return;
        float kmh=Knots(def.jsonKey)*1.852f;
        if(kmh<=0f)return;
        var old=def.shipInfo;
        def.shipInfo=new ShipInfo{mass=old!=null?old.mass:0f,topSpeed=kmh};
        // A slower donor may run out of thrust before reaching the new cap.
        // Scale the donor's forward thrust using a quadratic drag estimate.
        // Keep steering, reverse input, damage and the AI throttle under NO control.
        if(old!=null && old.topSpeed>0f && old.topSpeed<kmh){
            float scale=kmh/old.topSpeed;
            foreach(var drive in owner.GetComponentsInChildren<ShipPropulsion>(true)){
                float thrust=Fields.Get<float>(drive,"thrust");
                Fields.Set(drive,"thrust",thrust*scale*scale);
            }
        }
        var governor=owner.gameObject.AddComponent<FleetSpeed>();
        governor.vessel=owner;
        governor.maxMetresPerSecond=kmh/3.6f;
    }

    internal void FixedUpdate(){
        if(!vessel || !vessel.LocalSim || vessel.disabled || maxMetresPerSecond<=0f)return;
        var body=vessel.rb;
        if(!body || body.isKinematic)return;
        var v=body.linearVelocity;
        var planar=new Vector3(v.x,0f,v.z);
        if(planar.sqrMagnitude<=maxMetresPerSecond*maxMetresPerSecond)return;
        var capped=planar*(maxMetresPerSecond/planar.magnitude);
        capped.y=v.y;
        body.linearVelocity=capped;
    }
}
}
