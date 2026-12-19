using System.Collections.Generic;
using UnityEngine;
using HarmonyLib;

namespace ColdWarNaval {
internal static partial class Catalog {
    internal const string Orlan="cwnp_Orlan1144", Granit="cwnp_P700";
    private const float OrlanLength=251f;
    internal static float CruiseCap(string key){
        return (BunkerRules.Tomahawk(key)?BunkerRules.Mach:key==Moskit?MoskitPlayback.Mach:key==Granit?1.6f:2f)*LevelInfo.GetSpeedOfSound(0f);
    }

    private static void FitOrlan(Cruiser controller,Dictionary<string,Transform> pieces){
        controller.dome2=pieces["Top Dome 2"];
        controller.screws=new[]{pieces["Screw port"],pieces["Screw starboard"]};
        var ship=controller.ship;
        var first=controller.volna;
        var node=Artwork.PointAt(controller.dome2,"Orlan secondary",Vector3.up*3.8f,Quaternion.identity);
        var second=node.gameObject.AddComponent<Radar>();
        foreach(var name in new[]{"jamTolerance","checkInterval","alertCheckInterval","maxSpeed","magnification"}){
            var field=Fields.Find(first,name);
            field.SetValue(second,field.GetValue(first));
        }
        Fields.Set(second,"attachedUnit",ship);
        Fields.Set(second,"part",controller.dome2.GetComponentInParent<ShipPart>(true));
        Fields.Set(second,"scanner",node);
        Fields.Empty(second,"rotators");
        Fields.Set(second,"shared",false);
        Fields.Set(second,"radarCone",0f);
        Fields.Set(second,"powerDraw",0f);
        second.RadarParameters=first.RadarParameters;
        second.activated=true;
        controller.volna2=second;
        var link=node.gameObject.AddComponent<SecondaryDisplay>();
        link.controller=controller;
    }
}
public sealed class SecondaryDisplay:MonoBehaviour {
    public Cruiser controller;
    [HarmonyPatch(typeof(Radar),"Awake")]
    internal static class PreservePrimary {
        static void Postfix(Radar __instance){
            var link=__instance.GetComponent<SecondaryDisplay>();
            if(link && link.controller && link.controller.ship && link.controller.volna &&
               link.controller.ship.radar==__instance)link.controller.ship.radar=link.controller.volna;
        }
    }
}
}
