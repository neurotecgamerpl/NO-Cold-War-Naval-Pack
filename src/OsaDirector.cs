using System.Collections.Generic;
using System.Reflection.Emit;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
// Each Osa station uses one native game radar. Its visible yaw and elevation pivots also carry the scanner.
public sealed class OsaDirector:MonoBehaviour {
    public Radar sensor,primary;
    public Ship owner;
    public Transform head,elevation;
    Quaternion restHead,restElevation;
    bool bound;
    internal static OsaDirector Install(int side,Ship ship,Dictionary<string,Transform> art,Radar primary){
        string suffix=side==0?"port":"starboard";
        var body=art["Pop base "+suffix];var head=art["Pop Group "+suffix];var tilt=art["Pop elevation "+suffix];
        head.SetParent(body,true);tilt.SetParent(head,true);
        var point=Artwork.PointAt(tilt,"Osa scanner "+suffix,Vector3.zero,Quaternion.Euler(0,180,0));
        var driver=point.gameObject.AddComponent<OsaDirector>();
        driver.owner=ship;driver.head=head;driver.elevation=tilt;driver.primary=primary;
        var radar=point.gameObject.AddComponent<Radar>();driver.sensor=radar;
        foreach(var key in new[]{"jamTolerance","checkInterval","alertCheckInterval","maxSpeed","magnification"}){
            var field=Fields.Find(primary,key);field.SetValue(radar,field.GetValue(primary));
        }
        Fields.Set(radar,"attachedUnit",ship);Fields.Set(radar,"part",body.GetComponentInParent<ShipPart>(true));
        Fields.Set(radar,"scanner",point);Fields.Empty(radar,"rotators");Fields.Set(radar,"shared",false);
        Fields.Set(radar,"radarCone",0f);Fields.Set(radar,"powerDraw",0f);
        var rp=primary.RadarParameters;rp.maxRange=10000f;radar.RadarParameters=rp;radar.activated=true;
        return driver;
    }
    internal void Point(float bearing,float height){
        if(!bound){restHead=head.localRotation;restElevation=elevation.localRotation;bound=true;}
        head.localRotation=Quaternion.RotateTowards(head.localRotation,restHead*Quaternion.AngleAxis(bearing+180f,Vector3.up),175f*Time.deltaTime);
        elevation.localRotation=Quaternion.RotateTowards(elevation.localRotation,restElevation*Quaternion.AngleAxis(height,Vector3.right),130f*Time.deltaTime);
    }
    internal bool Online(){return sensor && sensor.activated && sensor.IsOperational() && !sensor.IsJammed() && head.gameObject.activeInHierarchy && head.IsChildOf(owner.transform);}
}
[HarmonyPatch(typeof(Radar),"Awake")]
internal static class OsaPrimaryRadar {
    static void Postfix(Radar __instance){
        var d=__instance.GetComponent<OsaDirector>();
        if(d && d.owner && d.primary && d.owner.radar==__instance)d.owner.radar=d.primary;
    }
}
[HarmonyPatch(typeof(SARHSeeker),"Initialize")]
internal static class OsaSeekerSource {
    // At initialization the native seeker gets its source twice: first to find its owner, then to register with that radar.
    static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions){
        var field=AccessTools.Field(typeof(Unit),"radar");var get=AccessTools.Method(typeof(OsaSeekerSource),"ForRound");
        foreach(var ins in instructions){
            if(ins.opcode==OpCodes.Ldfld && Equals(ins.operand,field)){
                var seeker=new CodeInstruction(OpCodes.Ldarg_0);
                seeker.labels.AddRange(ins.labels);seeker.blocks.AddRange(ins.blocks);yield return seeker;
                yield return new CodeInstruction(OpCodes.Call,get);
            }else yield return ins;
        }
    }
    static TargetDetector ForRound(Unit unit,SARHSeeker seeker){
        var ship=unit as Ship;
        if(!LiveLoadout.IsCruiser(ship))return unit.radar;
        var round=seeker.GetComponentInParent<Missile>();
        if(!round || !round.definition)return unit.radar;
        var ctrl=ship.GetComponent<Cruiser>();
        if(round.definition.jsonKey==Catalog.Fort && ctrl && (ctrl.volna || ctrl.volna2))return ctrl.SourceFor(round);
        if(round.definition.jsonKey!=Catalog.Osa)return unit.radar;
        OsaMount nearest=null;float best=float.PositiveInfinity;
        if(ctrl && ctrl.osaMounts!=null)foreach(var m in ctrl.osaMounts){
            if(!m || !m.tracker)continue;
            float sq=(round.transform.position-m.cradle.position).sqrMagnitude;
            if(sq<best){nearest=m;best=sq;}
        }
        if(!nearest)return unit.radar;
        return nearest.tracker.sensor;
    }
}
}
