using UnityEngine;

namespace ColdWarNaval {
internal static class OrlanHull {
    internal const float Tolerance = 1.10f;

    // UnitPart.Awake and Repair reset hitPoints to 100. Scale the three native
    // tolerance divisors instead, so flood and damage cues retain their HP scale.
    // Called once after BindCompartments on the inactive Orlan template only.
    internal static void Strengthen(Ship ship){
        foreach(var part in ship.GetComponentsInChildren<UnitPart>(true)){
            if(!(part is ShipPart) && !(part is HullPlate))continue;
            var a=part.GetArmorProperties();
            if(a==null)continue;
            // Each new plate originally shares a profile with its compartment.
            // Replacing each reference keeps the donor intact and avoids stacking.
            Fields.Set(part,"armorProperties",new ArmorProperties{
                pierceArmor=a.pierceArmor,blastArmor=a.blastArmor,fireArmor=a.fireArmor,
                overpressureLimit=a.overpressureLimit,
                pierceTolerance=Mathf.Max(.01f,a.pierceTolerance)*Tolerance,
                blastTolerance=Mathf.Max(.01f,a.blastTolerance)*Tolerance,
                fireTolerance=Mathf.Max(.01f,a.fireTolerance)*Tolerance
            });
        }
    }
}
}
