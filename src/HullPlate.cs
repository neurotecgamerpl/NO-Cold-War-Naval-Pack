using UnityEngine;

namespace ColdWarNaval {
// A registered, non-buoyant game damageable. The parent ShipPart still owns flooding and ship breakup.
public sealed class HullPlate:UnitPart {
    internal static HullPlate Install(Transform panel,ShipPart compartment,Ship owner,Collider donor){
        var mesh=panel.GetComponent<MeshFilter>().sharedMesh;
        panel.gameObject.layer=donor?donor.gameObject.layer:compartment.gameObject.layer;
        var collider=panel.gameObject.AddComponent<MeshCollider>();
        collider.convex=true;collider.sharedMesh=mesh;
        if(donor)collider.sharedMaterial=donor.sharedMaterial;
        var plate=panel.gameObject.AddComponent<HullPlate>();
        plate.parentUnit=owner;plate.bounds=mesh.bounds;
        plate.mass=0;plate.centerOfMass=panel;plate.structuralThreshold=float.MinValue;
        plate.integrityThreshold=float.MinValue;plate.damageMaterial=new DamageMaterial();
        plate.armorProperties=compartment.GetArmorProperties();
        plate.disintegrateObjects=new GameObject[0];
        return plate;
    }
}
}
