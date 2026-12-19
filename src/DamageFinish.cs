using System;
using System.Collections.Generic;
using System.IO;
using HarmonyLib;
using UnityEngine;
using UnityEngine.Rendering;
using Random=System.Random;

namespace ColdWarNaval {
public sealed class DamageFinish:MonoBehaviour {
    public UnitPart part;
    public Renderer[] surfaces;
    readonly List<GameObject> marks=new List<GameObject>();
    int applied=-1;
    void OnEnable(){if(part){part.onApplyDamage+=Paint;Refresh();}}
    void OnDisable(){if(part)part.onApplyDamage-=Paint;}
    void Paint(UnitPart.OnApplyDamage hit){Apply(hit.hitPoints);}
    internal void Refresh(){if(part)Apply(part.hitPoints);}
    void Apply(float hp){
        if(GameManager.IsHeadless || surfaces==null || surfaces.Length==0)return;
        int count=hp>=100?0:hp>65?1:hp>30?2:4;
        if(count==applied)return;
        for(int i=marks.Count;i<count;i++){
            var surface=surfaces[i%surfaces.Length];
            marks.Add(surface?ImpactDecals.Place(surface,i):null);
        }
        for(int i=0;i<marks.Count;i++)if(marks[i])marks[i].SetActive(i<count);
        applied=count;
    }
}
internal static class ImpactDecals {
    static readonly Material[] paint=new Material[4];
    // Geometry belongs to the source mesh. All instances share the projection for a given section.
    static readonly Dictionary<Mesh,Mesh[]> projections=new Dictionary<Mesh,Mesh[]>();
    static int Seed(string name,int index){
        unchecked{int hash=23+index*7919;foreach(char c in name)hash=hash*31+c;return hash;}
    }
    static Material Paint(int index,Material receiver){
        if(paint[index])return paint[index];
        var tex=new Texture2D(2,2,TextureFormat.RGBA32,true);
        using(var input=typeof(ImpactDecals).Assembly.GetManifestResourceStream("impact-"+index+".png"))
        using(var buf=new MemoryStream()){input.CopyTo(buf);ImageConversion.LoadImage(tex,buf.ToArray(),true);}
        tex.wrapMode=TextureWrapMode.Clamp;tex.filterMode=FilterMode.Trilinear;
        // A transparent unlit pass is composited over the game's volumetric fog.
        // Cutouts use the same lit shader as the plating and contribute opaque depth.
        var m=new Material(receiver.shader){name="CWNP local impact "+index};
        foreach(var property in new[]{"_BaseMap","_MainTex"})if(m.HasProperty(property))m.SetTexture(property,tex);
        if(m.HasProperty("_Surface"))m.SetFloat("_Surface",0f);
        if(m.HasProperty("_Mode"))m.SetFloat("_Mode",1f);
        if(m.HasProperty("_AlphaClip"))m.SetFloat("_AlphaClip",1f);
        if(m.HasProperty("_Cutoff"))m.SetFloat("_Cutoff",.18f);
        if(m.HasProperty("_Smoothness"))m.SetFloat("_Smoothness",.15f);
        if(m.HasProperty("_SrcBlend"))m.SetInt("_SrcBlend",(int)BlendMode.One);
        if(m.HasProperty("_DstBlend"))m.SetInt("_DstBlend",(int)BlendMode.Zero);
        if(m.HasProperty("_ZWrite"))m.SetInt("_ZWrite",1);
        m.SetOverrideTag("RenderType","TransparentCutout");
        m.EnableKeyword("_ALPHATEST_ON");
        m.renderQueue=(int)RenderQueue.AlphaTest;
        paint[index]=m;return m;
    }
    internal static GameObject Place(Renderer surface,int index){
        var filter=surface.GetComponent<MeshFilter>();if(!filter || !filter.sharedMesh || !surface.sharedMaterial)return null;
        var mesh=filter.sharedMesh;Mesh[] variants;
        if(!projections.TryGetValue(mesh,out variants)){variants=new Mesh[4];projections.Add(mesh,variants);}
        if(!variants[index])variants[index]=Project(mesh,index);
        if(!variants[index])return null;
        var go=new GameObject("Local impact");go.layer=surface.gameObject.layer;go.transform.SetParent(surface.transform,false);
        go.AddComponent<MeshFilter>().sharedMesh=variants[index];var renderer=go.AddComponent<MeshRenderer>();
        renderer.sharedMaterial=Paint((Seed(mesh.name,index)&int.MaxValue)%4,surface.sharedMaterial);
        renderer.shadowCastingMode=ShadowCastingMode.Off;renderer.receiveShadows=surface.receiveShadows;return go;
    }
    static Mesh Project(Mesh mesh,int index){
        var rng=new Random(Seed(mesh.name,index));var pts=mesh.vertices;var tri=Artwork.ImpactTriangles(mesh);var sourceNormals=mesh.normals;
        int chosen=-1;float total=0;bool hull=mesh.name.StartsWith("Hull ");
        float side=mesh.name.StartsWith("Hull port")?-1f:1f;
        Vector3 normal=Vector3.up;
        for(int i=0;i<tri.Length;i+=3){
            var a=pts[tri[i]];var b=pts[tri[i+1]];var c=pts[tri[i+2]];
            var cross=Vector3.Cross(b-a,c-a);float weight=cross.magnitude;
            if(weight<.02f)continue;
            var n=cross/weight;
            if(hull && (side*n.x<.42f || (a.y+b.y+c.y)/3f<-.9f))continue;
            if(!hull && n.y<-.3f)continue;
            total+=weight;if(rng.NextDouble()*total<weight){chosen=i;normal=n;}
        }
        if(chosen<0)return null;
        float u=(float)rng.NextDouble(),v=(float)rng.NextDouble();if(u+v>1){u=1-u;v=1-v;}
        var anchor=pts[tri[chosen]]*(1-u-v)+pts[tri[chosen+1]]*u+pts[tri[chosen+2]]*v;
        float radius=(hull?2.45f:Mathf.Min(1.7f,mesh.bounds.extents.magnitude*.38f))*(.31f+.69f*(float)rng.NextDouble());
        var axis=Vector3.Cross(normal,Mathf.Abs(normal.y)>.9f?Vector3.right:Vector3.up).normalized;
        axis=Quaternion.AngleAxis((float)rng.NextDouble()*360f,normal)*axis;
        var other=Vector3.Cross(normal,axis);var normals=new List<Vector3>();var positions=new List<Vector3>();var uv=new List<Vector2>();var indices=new List<int>();
        for(int i=0;i<tri.Length;i+=3){
            var a=pts[tri[i]];var b=pts[tri[i+1]];var c=pts[tri[i+2]];
            var n=Vector3.Cross(b-a,c-a).normalized;if(Vector3.Dot(n,normal)<.65f)continue;
            var bounds=new Bounds(a,Vector3.zero);bounds.Encapsulate(b);bounds.Encapsulate(c);
            if(bounds.SqrDistance(anchor)>radius*radius*2)continue;
            float depth=Vector3.Dot(n,anchor-a);if(Mathf.Abs(depth)>radius*.23f)continue;
            for(int j=0;j<3;j++){
                var p=pts[tri[i+j]];var d=p-anchor;
                normals.Add(sourceNormals.Length==pts.Length?sourceNormals[tri[i+j]]:n);
                indices.Add(positions.Count);positions.Add(p+n*(.016f+index*.002f));
                uv.Add(new Vector2(.5f+Vector3.Dot(d,axis)/(2*radius),.5f+Vector3.Dot(d,other)/(2*radius)));
            }
        }
        if(positions.Count==0)return null;
        var overlay=new Mesh{name="Impact "+index+" "+mesh.name};overlay.SetVertices(positions);overlay.SetNormals(normals);overlay.SetUVs(0,uv);
        overlay.SetTriangles(indices,0);overlay.RecalculateBounds();return overlay;
    }
}
[HarmonyPatch(typeof(UnitPart),"Repair")]
internal static class ResetAtlantCoating {
    static void Postfix(UnitPart __instance){var f=__instance.GetComponent<DamageFinish>();if(f)f.Refresh();}
}
}
