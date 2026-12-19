using System.Collections.Generic;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
// Uses the visible ship mesh, including its waterline offset and any detached compartments.
public sealed class DeckGunClearance:MonoBehaviour {
    public Ship ship;
    public Transform barrel;
    public Transform[] muzzles;
    public MeshFilter[] hull;
    public int side;
    public bool mk45;
    public bool ak100;
    internal Unit target;
    internal static bool Solid(string name){
        return name.StartsWith("Hull ") || name.StartsWith("VLS bank ") || name.StartsWith("Sarych structure ") || name.StartsWith("Moskit tube ") || name.StartsWith("Orlan structure ") || name.StartsWith("Tico structure ") || name.StartsWith("Kidd structure ") || name.StartsWith("Bazalt tube ") || name=="Aft mast" || name=="Fore mast" ||
            name=="Bridge" || name=="Uptakes" || name=="Hangar" || name=="Fore battery" || name=="Forecastle";
    }
    sealed class Skin {
        internal Vector3[] points;
        internal int[] triangles;
    }
    static readonly Dictionary<Mesh,Skin> skins=new Dictionary<Mesh,Skin>();
    static Skin Read(Mesh mesh){
        Skin skin;if(skins.TryGetValue(mesh,out skin))return skin;
        skin=new Skin{points=mesh.vertices};
        var faces=mesh.triangles;var solid=new List<int>();
        // Subpixel fittings and rope are excluded. Retain the facets of plating and deck machinery.
        for(int i=0;i<faces.Length;i+=3){
            var a=skin.points[faces[i]];var b=skin.points[faces[i+1]];var c=skin.points[faces[i+2]];
            if(Vector3.Cross(b-a,c-a).sqrMagnitude<.025f)continue;
            solid.Add(faces[i]);solid.Add(faces[i+1]);solid.Add(faces[i+2]);
        }
        skin.triangles=solid.ToArray();skins.Add(mesh,skin);return skin;
    }
    internal static bool Intersects(Vector3 origin,Vector3 path,Vector3 a,Vector3 b,Vector3 c){
        var ab=b-a;var ac=c-a;var p=Vector3.Cross(path,ac);float det=Vector3.Dot(ab,p);
        if(Mathf.Abs(det)<.00001f)return false;
        var offset=origin-a;float u=Vector3.Dot(offset,p)/det;if(u<0 || u>1)return false;
        var q=Vector3.Cross(offset,ab);float v=Vector3.Dot(path,q)/det;if(v<0 || u+v>1)return false;
        float t=Vector3.Dot(ac,q)/det;return t>=0 && t<=1;
    }
    internal static bool InSector(int side,float barrelX,float targetX){
        return side==0 || (side*barrelX>=0 && side*targetX>=0);
    }
    internal bool Clear(Unit aim){
        if(!ship || !barrel || ship.disabled)return false;
        var frame=ship.transform;
        var forward=barrel.forward;var dest=aim?aim.transform.position-barrel.position:forward;
        if(ak100 && !Ak100Card.Allowed(aim,dest.sqrMagnitude))return false;
        if(mk45 && aim && !Mk45Card.Allowed(aim,dest.sqrMagnitude,Mk45Card.MaxRange(ship)))return false;
        if(!InSector(side,frame.InverseTransformDirection(forward).x,frame.InverseTransformDirection(dest).x))return false;
        float distance=aim?Mathf.Min(200f,dest.magnitude):200f;
        foreach(var muzzle in muzzles){
            var start=muzzle.position;var end=start+muzzle.forward*distance;
            if(!PathClear(frame,hull,start,end))return false;
        }
        return true;
    }
    internal static bool PathClear(Transform frame,MeshFilter[] hull,Vector3 start,Vector3 end){
        foreach(var filter in hull){
            if(!filter || !filter.gameObject.activeInHierarchy || !filter.transform.IsChildOf(frame))continue;
            var mesh=filter.sharedMesh;if(!mesh)continue;
            var t=filter.transform;var o=t.InverseTransformPoint(start);var d=t.InverseTransformPoint(end)-o;
            float entry;if(!mesh.bounds.IntersectRay(new Ray(o,d),out entry) || entry>d.magnitude)continue;
            var skin=Read(mesh);var faces=skin.triangles;var pts=skin.points;
            for(int j=0;j<faces.Length;j+=3)
                if(Intersects(o,d,pts[faces[j]],pts[faces[j+1]],pts[faces[j+2]]))return false;
        }
        return true;
    }

}
[HarmonyPatch(typeof(Gun),"ShotSound")]
internal static class AtlantHeadlessGunSound {
    static bool Prefix(Gun __instance){return !GameManager.IsHeadless || !LiveLoadout.IsPackShip(__instance.attachedUnit);}
}
[HarmonyPatch(typeof(Gun),"Fire")]
internal static class AtlantGunTrigger {
    static bool Prefix(Gun __instance,Unit __1,ref Unit ___proximityFuseTarget){
        if(!LiveLoadout.IsPackShip(__instance.attachedUnit))return true;
        var guard=__instance.GetComponent<DeckGunClearance>();
        if(!guard || !guard.ship.LocalSim)return true;
        guard.target=__1;
        // The turret path passes the target to Gun.Fire directly. Do not
        // carry the previous air unit into a surface or untargeted event.
        if(guard.mk45)___proximityFuseTarget=Mk45Card.AirTarget(__1);
        return guard.Clear(__1);
    }
}
[HarmonyPatch(typeof(Gun),"FixedUpdate")]
internal static class AtlantGunBurst {
    static void Prefix(Gun __instance,ref int ___ticksSinceTriggerPull){
        if(___ticksSinceTriggerPull>=2 || !LiveLoadout.IsPackShip(__instance.attachedUnit))return;
        var g=__instance.GetComponent<DeckGunClearance>();
        if(g && g.ship.LocalSim && !g.Clear(g.target))___ticksSinceTriggerPull=2;
    }
}
}
