using System;
using System.Collections.Generic;
using System.Reflection;
namespace UnityEngine {
 public class Object {public bool destroyed;public static void DestroyImmediate(Object o){o.destroyed=true;}public string name;public static implicit operator bool(Object x){return x!=null;}}
 public class GameObject {public bool activeSelf{get{return activeInHierarchy;}}public T GetComponent<T>() where T:class{return children.Find(o=>o is T) as T;}public GameObject(){}public GameObject(string n){transform=new Transform();} public Transform transform;public readonly List<Object> children=new List<Object>();
 public T AddComponent<T>() where T:MonoBehaviour,new(){var c=new T();c.gameObject=this;children.Add(c);return c;}
 public bool activeInHierarchy=true;public void SetActive(bool a){activeInHierarchy=a;}}
 public class WaitForFixedUpdate{}
 public class WaitForSeconds{public WaitForSeconds(float seconds){}}
 public class MonoBehaviour:Object {public void StopAllCoroutines(){}public void StartCoroutine(System.Collections.IEnumerator task){}public GameObject gameObject=new GameObject(); public Transform transform;
 public T[] GetComponentsInChildren<T>(bool inactive) where T:class{return gameObject.children.FindAll(o=>o is T).ConvertAll(o=>o as T).ToArray();}
 public T GetComponentInChildren<T>(bool inactive) where T:class{return GetComponent<T>();}
 public T GetComponent<T>() where T:class{return this as T ?? gameObject.children.Find(o=>o is T) as T;}}
 public class Transform:Object {public Ship owner;public Transform parent;public Vector3 position,localPosition,forward=Vector3.forward,right=new Vector3(1,0,0),up=Vector3.up;public bool IsChildOf(Transform t){return this==t || parent==t;}
 public Vector3 localScale=Vector3.one;
 public Quaternion rotation;
 public Vector3 TransformPoint(Vector3 v){return position+v;}
 public Vector3 InverseTransformPoint(Vector3 v){return v-position;}public void SetParent(Transform t,bool keep){} public T GetComponentInParent<T>(bool inactive) where T:class{return owner as T;}public T GetComponent<T>() where T:class{return gameObject.children.Find(o=>o is T) as T;}public Quaternion localRotation;public GameObject gameObject=new GameObject();
 public T GetComponentInParent<T>() where T:class{return owner as T;}public Vector3 InverseTransformDirection(Vector3 v){return v;}}
 public struct Vector3 {
 public static Vector3 one{get{return new Vector3(1,1,1);}}
 public static Vector3 Lerp(Vector3 a,Vector3 b,float t){return a+(b-a)*t;}
 public static Vector3 ClampMagnitude(Vector3 v,float max){return v.magnitude>max?v*(max/v.magnitude):v;}public float x,y,z;public float magnitude{get{return (float)Math.Sqrt(sqrMagnitude);}}
 public static Vector3 Cross(Vector3 a,Vector3 b){return new Vector3(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
 public static float Dot(Vector3 a,Vector3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}public Vector3(float x,float y,float z){this.x=x;this.y=y;this.z=z;}
 public static Vector3 operator*(Vector3 a,float t){return new Vector3(a.x*t,a.y*t,a.z*t);}
 public static Vector3 operator+(Vector3 a,Vector3 b){return new Vector3(a.x+b.x,a.y+b.y,a.z+b.z);}
 public static Vector3 back{get{return new Vector3(0,0,-1);}}public static Vector3 up{get{return new Vector3(0,1,0);}}public static Vector3 right{get{return new Vector3(1,0,0);}}public static Vector3 forward{get{return new Vector3(0,0,1);}}public static Vector3 zero{get{return new Vector3();}}public static Vector3 operator-(Vector3 a,Vector3 b){return new Vector3{x=a.x-b.x,y=a.y-b.y,z=a.z-b.z};}public float sqrMagnitude{get{return x*x+y*y+z*z;}}}
 public struct Quaternion {
 public static Quaternion Slerp(Quaternion a,Quaternion b,float t){return new Quaternion{angle=a.angle+(b.angle-a.angle)*t};}
 public static Quaternion identity{get{return new Quaternion();}}public static Quaternion Euler(float x,float y,float z){return new Quaternion();}public float angle;public static Quaternion AngleAxis(float a,Vector3 axis){return new Quaternion{angle=a};}public static Quaternion operator*(Quaternion a,Quaternion b){return new Quaternion{angle=a.angle+b.angle};}public static Quaternion RotateTowards(Quaternion a,Quaternion b,float t){return b;}}
 public struct Vector2{public float x,y;public Vector2(float x,float y){this.x=x;this.y=y;}public float magnitude{get{return (float)Math.Sqrt(x*x+y*y);}}}
 public static class Mathf {public static float Min(float a,float b){return Math.Min(a,b);}public static float Abs(float x){return Math.Abs(x);}public static float Max(float x,float y){return Math.Max(x,y);}
 public static float Clamp(float x,float lo,float hi){return Math.Max(lo,Math.Min(hi,x));}
 public static float InverseLerp(float l,float h,float x){return Clamp01((x-l)/(h-l));}
 public static float SmoothStep(float l,float h,float x){return l+(h-l)*x*x*(3-2*x);}
 public static int RoundToInt(float x){return (int)Math.Round(x);}public static float Repeat(float x,float n){return (x%n+n)%n;}
 public static float DeltaAngle(float x,float y){return Repeat(y-x+180,360)-180;}public const float Rad2Deg=57.3f;public static float Clamp01(float x){return Math.Max(0,Math.Min(1,x));}public static float Atan2(float a,float b){return (float)Math.Atan2(a,b);}}
 public static class Time {public static float timeSinceLevelLoad{get{return time;}}public static float time,fixedDeltaTime=.02f,deltaTime=.02f,timeScale=1;}
 public class ParticleSystem:MonoBehaviour{}
 public enum AudioRolloffMode{Linear,Logarithmic}
 public class AudioSource:MonoBehaviour{ public AudioRolloffMode rolloffMode; public bool playOnAwake;public float pitch,spatialBlend,dopplerLevel,minDistance,maxDistance;public static Dictionary<string,float> distances=new Dictionary<string,float>(); public static List<string> plays=new List<string>();public void PlayOneShot(AudioClip c){plays.Add(c.name);distances[c.name]=maxDistance;} }
 public class AudioClip:Object{public static AudioClip Create(string n,int count,int ch,int rate,bool stream){return new AudioClip{name=n};} public void SetData(float[] f,int at){} }
 public struct Ray{public Ray(Vector3 p,Vector3 d){}}
 public struct Bounds{public bool IntersectRay(Ray ray,out float enter){enter=0;return true;}}
 public class Mesh:Object{public Vector3[] vertices;public int[] triangles;public Bounds bounds;}
 public class MeshFilter:MonoBehaviour{public Mesh sharedMesh;}
 public class Rigidbody:Object {public bool isKinematic;public Vector3 linearVelocity,position;}
}
namespace HarmonyLib {public class HarmonyBefore:Attribute{public HarmonyBefore(string name){}}public class CodeInstruction{public System.Reflection.Emit.OpCode opcode;public object operand;}public class HarmonyPatch:Attribute{public HarmonyPatch(){}public HarmonyPatch(Type a,string b){}public HarmonyPatch(Type a,string b,Type[] c){}}public static class AccessTools{public static MethodInfo Method(Type t,string n){return t.GetMethod(n,BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public);}
 public static List<MethodInfo> GetDeclaredMethods(Type t){return new List<MethodInfo>(t.GetMethods());}}}
public class Spawner{}public struct GlobalPosition{public float x;}public static class GameManager{public static bool IsHeadless;}public static class Datum{public static float LocalSeaY;}
public class Definition:UnityEngine.Object{public string jsonKey,code;}public enum ShipType{PB,LC,FFL,FFG,LFD,DDG,LHA,CV} public class ShipInfo {public float topSpeed,mass;}
public class ShipPropulsion:UnityEngine.MonoBehaviour {public float thrust;}
public class ShipDefinition:Definition{public ShipType shipType;public ShipInfo shipInfo;} public class MissileDefinition:Definition{public UnityEngine.GameObject unitPrefab;}
public struct PersistentID {public int id;public bool IsValid{get{return id>0;}}public static bool operator!=(PersistentID a,PersistentID b){return a.id!=b.id;}public static bool operator==(PersistentID a,PersistentID b){return a.id==b.id;}public override int GetHashCode(){return id;}public override bool Equals(object o){return o is PersistentID && ((PersistentID)o).id==id;}}
public class FactionHQ:UnityEngine.Object {public List<TrackingInfo> known=new List<TrackingInfo>();public bool TryGetKnownPosition(Unit t,out GlobalPosition p){p=default(GlobalPosition);if(!IsTargetPositionAccurate(t,0))return false;p=t.GlobalPosition();return true;}public bool IsTargetPositionAccurate(Unit t,float r){return known.Exists(k=>k.unit==t);}public void GetTargetsWithinRange(List<TrackingInfo> l,UnityEngine.Transform t,float r,bool los){l.Clear();l.AddRange(known);}}
public class TrackingInfo {public Unit unit;public bool TryGetUnit(out Unit t){t=unit;return t!=null;}}
public class Unit:UnityEngine.MonoBehaviour {
 public List<UnitPart> partLookup=new List<UnitPart>(); public bool indestructible;
 public Radar radar;public GlobalPosition GlobalPosition(){return new GlobalPosition{x=transform.position.x};}
 public Unit(){transform=new UnityEngine.Transform();}
 public bool IsServer=true,LocalSim=true,disabled;public Definition definition=new Definition();public FactionHQ NetworkHQ;public PersistentID persistentID;public UnityEngine.Rigidbody rb=new UnityEngine.Rigidbody();public List<WeaponStation> weaponStations=new List<WeaponStation>();public List<int> cues=new List<int>();public void SingleRemoteFire(byte s,int a){cues.Add(a);}public void RegisterWeaponStation(WeaponStation w){w.OwnerUnit=this;weaponStations.Add(w);}}
public class Ship:Unit{public event Action onInitialize;public void Initialize(){if(onInitialize!=null)onInitialize();}}
public class GroundVehicle:Unit{}public class Building:Unit{}public class Aircraft:Unit{}public class VLSBooster:UnityEngine.MonoBehaviour{public object[] particleSystems,trailEmitters,audioSources,lights;}
public class MockMotor {public float fuelMass,burnTime,topSpeed,burnRate,delayTimer;public bool activated;public object startupSource;public object[] particleSystems,trailEmitters,audioSources,lights;}
public class SARHSeeker{}
public class OpticalSeekerCruiseMissile:UnityEngine.MonoBehaviour {
 public float altitudeTarget; public UnityEngine.Vector3 terrainClearVector;
 public Unit targetUnit;public FactionHQ targetHQAtLaunch;public GlobalPosition knownPos,aimPos;
}
public class Laser{}
public interface IDamageable{Unit GetUnit();void TakeDamage(float a,float b,float c,float d,float e,PersistentID dealer);}
public class Missile:Unit,IDamageable{public Unit GetUnit(){return this;}public PersistentID ownerID;public int removed;public void Detonate(UnityEngine.Vector3 v,bool a,bool b){removed++;}public float speed;public bool engineOn=true;public bool EngineOn(){return engineOn;}
 public Unit owner;public GlobalPosition lastAim; public int setAimCount;
 public float blast,heat;
 public void TakeDamage(float a,float b,float c,float d,float e,PersistentID dealer){blast=b;heat=d;}
 public void SetAimpoint(GlobalPosition p,UnityEngine.Vector3 v){lastAim=p;setAimCount++;}
 public void SetTarget(Unit t){targetID=t.persistentID;}public MockMotor[] motors;public bool boosterIsAttached;public Info GetWeaponInfo(){return new Info();}public float timeSinceSpawn;public PersistentID targetID;}
public class ShipPart:UnityEngine.MonoBehaviour{public Unit parentUnit;public bool detached;public bool IsDetached(){return detached;}}
public struct Req{public float maxSpeed,minRange,maxRange,minAltitude,maxAltitude;}public class Info:WeaponInfo{public string shortName;}
public class Weapon:UnityEngine.MonoBehaviour {
 public int ammo;public Unit attachedUnit;public Info info=new Info();public WeaponStation assignedSlot;
 public void AttachToUnit(Unit u){attachedUnit=u;}public void SetWeaponStation(WeaponStation w){assignedSlot=w;}
}
public class Turret:UnityEngine.MonoBehaviour {
 public Unit owner;public int nativeStarts;public float traverseAngle=0f,elevationAngle=-90f;public Unit selected;public Unit GetTarget(){return selected;}
 public Unit GetAttachedUnit(){return owner;}
 private void Turret_OnInitialize(){
  var flags=BindingFlags.Static|BindingFlags.NonPublic;
  object[] args={this,null};
  var patch=typeof(ColdWarNaval.AtlantTurretInitialization);
  bool run=(bool)patch.GetMethod("Prefix",flags).Invoke(null,args);
  if(run)nativeStarts++;
  patch.GetMethod("Postfix",flags).Invoke(null,new object[]{this,args[1],run});
 }
 public WeaponStation[] slots;public WeaponStation[] GetWeaponStations(){return slots;}
}
public class WeaponStation {
 public Unit OwnerUnit;
 public WeaponStation(Unit o,bool a,bool b,bool c,bool d){OwnerUnit=o;Number=(byte)o.weaponStations.Count;}
 public List<Weapon> Weapons=new List<Weapon>(); public List<Turret> Turrets=new List<Turret>();
 public byte AssignTurret(Turret t){Turrets.Add(t);return (byte)(Turrets.Count-1);}
 public Info WeaponInfo;public int Ammo,FullAmmo;public byte Number;
}
public class Gun:Weapon{public float fireRate,fireInterval;} public class BulletSim{} public class WeaponInfo:UnityEngine.Object{public float fireInterval;public string description; public Req targetRequirements; public RoleIdentity effectiveness;}
public struct RoleIdentity {public float antiAir,antiMissile,antiSurface,antiRadar;}
public class MissileLauncher:Weapon {public MissileDefinition missile;public bool Rearmable;public int currentCell;public string key;public List<int> fired=new List<int>();public List<Missile> rounds=new List<Missile>();public Action<Missile,Unit> record;
 public void Fire(Unit o,Unit t,UnityEngine.Vector3 v,WeaponStation w,GlobalPosition p){if(ammo<=0)throw new Exception("Dry fire");ammo--;w.Ammo=ammo;fired.Add(currentCell);var m=new Missile{definition=new Definition{jsonKey=key},targetID=t.persistentID};rounds.Add(m);if(record!=null) record(m,t);}
}
public class Radar:UnityEngine.MonoBehaviour {public Unit attached;public Unit GetAttachedUnit(){return attached;}public bool activated=true,jammed;public List<Unit> detectedTargets=new List<Unit>();public List<Missile> guidedMissiles=new List<Missile>();public bool IsJammed(){return jammed;}public bool IsOperational(){return true;}public event Action<Unit> onDetectTarget;public void Detect(Unit t){if(onDetectTarget!=null)onDetectTarget(t);}}
public class DamageEffects{}
public class ArmorProperties {public float pierceArmor,blastArmor,fireArmor,pierceTolerance,blastTolerance,fireTolerance,overpressureLimit;}
public class PersistentUnit {public Definition definition;}
public class Hangar:UnityEngine.MonoBehaviour{public Unit attachedUnit;public UnitPart criticalPart;}
public class UnitPart:UnityEngine.MonoBehaviour,IDamageable {
 public Unit parentUnit;public bool criticalPart;public float hitPoints=100;public int applied;public PersistentID credited;
 public Unit GetUnit(){return parentUnit;}
 public void TakeDamage(float a,float b,float c,float d,float e,PersistentID dealer){
  if(parentUnit.indestructible || !parentUnit.IsServer)return;
  credited=dealer;hitPoints-=e;applied++;
  if(criticalPart && hitPoints<=0)parentUnit.disabled=true;
 }
}
public static class UnitRegistry{
 public static readonly List<Unit> allUnits=new List<Unit>();
 public static readonly Dictionary<PersistentID,PersistentUnit> entries=new Dictionary<PersistentID,PersistentUnit>();
 public static bool TryGetPersistentUnit(PersistentID key,out PersistentUnit u){return entries.TryGetValue(key,out u);}
 public static readonly Dictionary<string,Unit> named=new Dictionary<string,Unit>();
 public static bool TryGetUnit(string name,out Unit unit,bool disabled){return named.TryGetValue(name,out unit);}
 public static bool TryGetUnit(PersistentID id,out Unit unit){foreach(var u in named.Values){if(u.persistentID==id){unit=u;return true;}}unit=null;return false;}
}
namespace ColdWarNaval {internal static class Plugin{public static class Log{public static void LogDebug(string message){}public static void LogInfo(string message){}public static void LogError(string message){throw new Exception(message);}}}
 internal static class Catalog{public const string Kidd="cwnp_DDG993";public const string Sarych="cwnp_Sarych956",BukRound="cwsp_BukRound",Moskit="cwnp_P270";public const string Bunker="cwnp_CG52",Boosted="cwnp_RIM66H_VLS",TomB="cwnp_RGM109B",TomC="cwnp_RGM109C";public const float Range=500000f;public const string Orlan="cwnp_Orlan1144",Granit="cwnp_P700",Tico="cwnp_CG47",Standard="cwnp_RIM66H",Harpoon="cwnp_RGM84D",Atlant="cwnp_Atlant1164",Bazalt="cwnp_P500",Fort="cwsp_FiveV55R",Osa="cwsp_OsaRound";}
 internal static class Fields{public static FieldInfo Find(object x,string k){return x.GetType().GetField(k);}public static T Get<T>(object x,string k){return (T)x.GetType().GetField(k).GetValue(x);}public static void Set(object x,string k,object v){x.GetType().GetField(k).SetValue(x,v);}}}

namespace ColdWarNaval{
 public class OsaDirector:UnityEngine.MonoBehaviour {
  public UnityEngine.Transform head=new UnityEngine.Transform{parent=new UnityEngine.Transform()};public Radar sensor=new Radar();
  public float bearing,height;public bool live=true;
  public static OsaDirector Install(int side,Ship s,Dictionary<string,UnityEngine.Transform> a,Radar r){return new OsaDirector();}
  public bool Online(){return live;}public void Point(float h,float e){bearing=h;height=e;}
 }
 internal static class Artwork{
  public static UnityEngine.Transform PointAt(UnityEngine.Transform p,string n,UnityEngine.Vector3 v,UnityEngine.Quaternion q){return new UnityEngine.Transform{localPosition=v,localRotation=q};}
  public static void DisplayRound(UnityEngine.Transform display,MissileDefinition round){}
 }
 internal static class ShipWeapons{public static Turret FitTurret(UnityEngine.GameObject g,Ship u,Weapon w,UnityEngine.Transform e,Turret t,Radar r,bool d,int n,ShipPart p){return t;}}
}

public class Encyclopedia{}

public static class LevelInfo {public static float GetSpeedOfSound(float value){return 340f;}}
namespace ColdWarNaval {
 internal static class AtlantSpawn {public static bool PrepareDrive(Ship s){return true;}}
}
