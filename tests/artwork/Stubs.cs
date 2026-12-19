using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace UnityEngine.Rendering {
 public enum IndexFormat {UInt16,UInt32}
 public enum CullMode {Off}
 public enum RenderQueue {AlphaTest}
}
namespace UnityEngine {
 public class Object {
   public string name;
   public static implicit operator bool(Object o){return o!=null;}
 }
 public struct Vector3:IEquatable<Vector3> {
   public float x,y,z;
   public Vector3(float x,float y,float z){this.x=x;this.y=y;this.z=z;}
   public bool Equals(Vector3 v){return x==v.x&&y==v.y&&z==v.z;}
   public static Vector3 zero, one=new Vector3(1,1,1);
   public float sqrMagnitude {get{return x*x+y*y+z*z;}}
   public static Vector3 Scale(Vector3 a,Vector3 b){return new Vector3(a.x*b.x,a.y*b.y,a.z*b.z);}
   public static Vector3 operator +(Vector3 a,Vector3 b){return new Vector3(a.x+b.x,a.y+b.y,a.z+b.z);}
   public static Vector3 operator -(Vector3 a,Vector3 b){return new Vector3(a.x-b.x,a.y-b.y,a.z-b.z);}
   public static Vector3 operator *(Vector3 a,float b){return new Vector3(a.x*b,a.y*b,a.z*b);}
   public static Vector3 operator /(Vector3 a,float b){return new Vector3(a.x/b,a.y/b,a.z/b);}
 }
 public struct Vector2:IEquatable<Vector2>{
   public float x,y;
   public Vector2(float x,float y){this.x=x;this.y=y;}
   public bool Equals(Vector2 v){return x==v.x&&y==v.y;}
 }
 public static class Mathf{
   public static float Abs(float x){return Math.Abs(x);}
   public static float Lerp(float a,float b,float t){throw new NotSupportedException();}
 }
 public class Mesh:Object{
   public static int allocations;
   public Mesh(){allocations++;}
   public Rendering.IndexFormat indexFormat;
   public Bounds bounds;
   public int subMeshCount;
   public List<Vector3> vertices,normals;
   public List<Vector2> uv;
   public List<int[]> groups=new List<int[]>();
   public int[] triangles {get{return groups.SelectMany(x=>x).ToArray();}}
   public void SetVertices(List<Vector3> v){vertices=v;}
   public void SetNormals(List<Vector3> n){normals=n;}
   public void SetUVs(int idx,List<Vector2> u){if(idx!=0)throw new ArgumentException();uv=u;}
   public void SetTriangles(int[] a,int i,bool b){if(i!=groups.Count||a.Length%3!=0)throw new ArgumentException();groups.Add(a);}
   public void RecalculateBounds(){
     int n=vertices.Count;
     if(uv.Count!=n||normals.Count!=n||groups.Count!=subMeshCount||groups.Sum(g=>g.Length)!=n) throw new Exception(name+" missing corners");
     if(n>65535&&indexFormat!=Rendering.IndexFormat.UInt32)throw new Exception(name+" index width");
   }
 }
 public class Shader:Object{public static Shader Find(string name){if(GameManager.IsHeadless)throw new Exception("headless shader");return new Shader();}}
 public struct Color{}
 public struct Color32{public Color32(byte a,byte b,byte c,byte d){}public static implicit operator Color(Color32 c){return new Color();}}
 public enum TextureFormat{RGB24}
 public enum TextureWrapMode{Repeat}
 public enum FilterMode{Trilinear}
 public class Texture2D:Object{
   public TextureWrapMode wrapMode;public FilterMode filterMode;public int anisoLevel;
   public static int allocations;
   public Texture2D(int a,int b,TextureFormat c,bool d){if(GameManager.IsHeadless)throw new Exception("headless texture");allocations++;}
 }
 public class ImageConversion{public static bool LoadImage(Texture2D t,byte[] buf,bool remove){return buf.Length>8&&buf[0]==0x89&&buf[1]=='P'&&buf[2]=='N'&&buf[3]=='G';}}
 public class Material:Object{
   public int renderQueue;
   public Texture2D map;
   public Material(Shader sh){if(GameManager.IsHeadless)throw new Exception("headless material");}
   public Material(Material m){map=m.map;}
   public bool HasProperty(string p){return true;}
   public void SetTexture(string p,Texture2D t){map=t;}
   public void SetColor(string p,Color c){}
   public void SetFloat(string p,float v){}
   public void SetInt(string p,int i){}
   public void SetOverrideTag(string p,string v){}
   public void EnableKeyword(string p){}
 }
 public class GameObject:Object{
   public bool activeSelf=true;public int layer;public Transform transform;
   public GameObject(string n){name=n;transform=new Transform{name=n,gameObject=this};}
   public List<Component> components=new List<Component>();
   public T AddComponent<T>() where T:Component,new(){var v=new T{gameObject=this};components.Add(v);return v;}
   public T[] GetComponentsInChildren<T>(bool active){throw new NotSupportedException();}
 }
 public class Component:Object{
   public GameObject gameObject;public Transform transform{get{return gameObject.transform;}}
   public T GetComponent<T>(){return gameObject.components.OfType<T>().SingleOrDefault();}
   public T[] GetComponentsInChildren<T>(bool active){throw new NotSupportedException();}
   public T GetComponentInParent<T>(bool active){throw new NotSupportedException();}
 }
 public class Transform:Component{
   public Transform parent;
   public Vector3 position,localScale,localPosition;
   public Quaternion localRotation;
   public Matrix4x4 worldToLocalMatrix,localToWorldMatrix;
   public void SetParent(Transform t,bool keep){parent=t;}
   public Vector3 InverseTransformPoint(Vector3 v){throw new NotSupportedException();}
 }
 public class MeshFilter:Component{public Mesh sharedMesh;}
 public class Renderer:Component{public bool enabled,forceRenderingOff,receiveShadows;public int shadowCastingMode;public Material[] sharedMaterials;}
 public class MeshRenderer:Renderer{}
 public class SkinnedMeshRenderer:Renderer{}
 public struct Quaternion{}
 public struct Matrix4x4{
   public Vector3 MultiplyPoint3x4(Vector3 v){throw new NotSupportedException();}
   public static Matrix4x4 operator*(Matrix4x4 a,Matrix4x4 b){throw new NotSupportedException();}
 }
 public struct Bounds{
   public Vector3 size,center,extents;
   public Bounds(Vector3 c,Vector3 s){center=c;size=s;extents=s*.5f;}
   public void Encapsulate(Vector3 v){throw new NotSupportedException();}
   public float SqrDistance(Vector3 v){throw new NotSupportedException();}
 }
 public class Rigidbody:Component{public float mass;}
 public class Collider:Component{public bool isTrigger;}
 public class SphereCollider:Collider{public Vector3 center;public float radius;}
 public class MeshCollider:Collider{public Mesh sharedMesh;}
 public class BoxCollider:Collider{public Vector3 center,size;}
}
public static class GameManager{public static bool IsHeadless=true;}
public class Ship:Component{}
public class UnitPart:Component{}
public class ShipPart:UnitPart{public float GetDisplacement(){throw new NotSupportedException();}}
public class HullPlate:ShipPart{public static HullPlate Install(Transform t,ShipPart p,Ship s,Collider c){throw new NotSupportedException();}}
public class DamageFinish:Component{public Renderer[] surfaces;public ShipPart part;}
public class MissileDefinition{public GameObject unitPrefab;public string jsonKey;}
public class Catalog{public const string BukRound="";}
public class LogStub{public void LogWarning(string s){throw new NotSupportedException();}}
public static class Plugin{public static LogStub Log;}
public class StockDisplayMask:Component{public Renderer[] stock;public void Apply(){throw new NotSupportedException();}}
public static class Fields{
 public static T Get<T>(object p,string n){throw new NotSupportedException();}
 public static void Set(object p,string n,object v){throw new NotSupportedException();}
}
public static class BunkerRules{public const int Cells=1;}
public static class SarychEyes{public static string Support(int i){throw new NotSupportedException();}}
