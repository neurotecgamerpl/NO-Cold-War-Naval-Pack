using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

namespace ColdWarNaval {
// This format keeps authored UV seams and per-corner normals. TC01 meshes use
// the same Piece cache, compartment assignment and repair path as CWN2 meshes.
internal static partial class Artwork {
    private static string Text(BinaryReader r){
        return Encoding.UTF8.GetString(r.ReadBytes(r.ReadInt32()));
    }

    private static Material Surface(Shader shader,string texture,bool cutout){
        if(!shader || string.IsNullOrEmpty(texture))return null;
        var tex=Coating(texture);
        var m=new Material(shader){name="CWNP "+texture};
        if(m.HasProperty("_BaseMap"))m.SetTexture("_BaseMap",tex);
        if(m.HasProperty("_MainTex"))m.SetTexture("_MainTex",tex);
        if(m.HasProperty("_Smoothness"))m.SetFloat("_Smoothness",.19f);
        if(cutout){
            if(m.HasProperty("_Cull"))m.SetInt("_Cull",(int)CullMode.Off);
            if(m.HasProperty("_Mode"))m.SetFloat("_Mode",1f);
            if(m.HasProperty("_AlphaClip"))m.SetFloat("_AlphaClip",1f);
            if(m.HasProperty("_Cutoff"))m.SetFloat("_Cutoff",.32f);
            if(m.HasProperty("_ZWrite"))m.SetInt("_ZWrite",1);
            m.SetOverrideTag("RenderType","TransparentCutout");
            m.EnableKeyword("_ALPHATEST_ON");
            m.renderQueue=(int)RenderQueue.AlphaTest;
        }
        return m;
    }

    private static List<Piece> ReadTextured(BinaryReader r){
        var set=new Dictionary<int,Material>();
        var shader=GameManager.IsHeadless?null:LitShader();
        int count=r.ReadInt32();
        for(int i=0;i<count;i++){
            int id=r.ReadInt32();
            set.Add(id,Surface(shader,Text(r),r.ReadBoolean()));
        }
        var result=new List<Piece>();
        int nodes=r.ReadInt32();
        for(int i=0;i<nodes;i++){
            var piece=new Piece{Name=Text(r),Pivot=Point(r)};
            int n=r.ReadInt32();
            piece.Materials=new Material[n];
            var triangles=new int[n][];
            var vertices=new List<Vector3>();
            var normals=new List<Vector3>();
            var uv=new List<Vector2>();
            var skin=piece.Name.StartsWith("Hull ",StringComparison.Ordinal) && shader?new List<int>():null;
            for(int j=0;j<n;j++){
                int material=r.ReadInt32();
                piece.Materials[j]=set[material];
                int corners=checked(3*r.ReadInt32());
                int[] indices=triangles[j]=new int[corners];
                for(int k=0;k<corners;k++){
                    indices[k]=vertices.Count;
                    vertices.Add(Point(r));
                    normals.Add(Point(r));
                    uv.Add(new Vector2(r.ReadSingle(),r.ReadSingle()));
                }
                if(skin!=null && material==1)skin.AddRange(indices);
            }
            var mesh=new Mesh{name=piece.Name};
            if(vertices.Count>65535)mesh.indexFormat=IndexFormat.UInt32;
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.SetUVs(0,uv);
            mesh.subMeshCount=n;
            for(int s=0;s<n;s++)mesh.SetTriangles(triangles[s],s,false);
            mesh.RecalculateBounds();
            piece.Mesh=mesh;
            result.Add(piece);
            if(skin!=null)outerPlating.Add(mesh,skin.ToArray());
        }
        return result;
    }
}
}
