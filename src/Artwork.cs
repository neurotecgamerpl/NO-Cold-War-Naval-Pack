using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using Object=UnityEngine.Object;

namespace ColdWarNaval {
internal static partial class Artwork {
    private static Shader LitShader(){
        var shader=Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Universal Render Pipeline/Simple Lit") ?? Shader.Find("Standard");
        if(!shader)throw new InvalidOperationException("No supported lit shader");
        return shader;
    }
    private sealed class Piece {
        internal string Name;
        internal Vector3 Pivot;
        internal Mesh Mesh;
        internal Material[] Materials;
    }
    private static readonly Dictionary<string,List<Piece>> files=new Dictionary<string,List<Piece>>();
    private static Texture2D twinPaint;
    private static Texture2D Coating(string file){
        if(file=="sarych-7.png" && twinPaint)return twinPaint;
        using(var input=typeof(Artwork).Assembly.GetManifestResourceStream(file))
        using(var data=new MemoryStream()){
            input.CopyTo(data);
            var tex=new Texture2D(2,2,TextureFormat.RGB24,true);
            if(!ImageConversion.LoadImage(tex,data.ToArray(),true))throw new InvalidDataException(file);
            tex.name=file;tex.wrapMode=TextureWrapMode.Repeat;tex.filterMode=FilterMode.Trilinear;tex.anisoLevel=4;
            if(file=="sarych-7.png")twinPaint=tex;
            return tex;
        }
    }
    private static Texture2D plating,deck,fracture,walk,hull;
    private static readonly Dictionary<Mesh,int[]> outerPlating=new Dictionary<Mesh,int[]>();
    internal static int[] ImpactTriangles(Mesh mesh){
        int[] skin;
        return outerPlating.TryGetValue(mesh,out skin)?skin:mesh.triangles;
    }
    private const int fractureSwatch=23, longitudinalFractureSwatch=24;
    private static Vector3 Point(BinaryReader r){return new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());}
    private static List<Piece> Load(string file){
        List<Piece> cached;
        if(files.TryGetValue(file,out cached))return cached;
        var list=new List<Piece>();
        using(var stream=typeof(Artwork).Assembly.GetManifestResourceStream(file))
        using(var zip=new GZipStream(stream,CompressionMode.Decompress))
        using(var r=new BinaryReader(zip)){
            var header=new string(r.ReadChars(4));
            if(header=="TC01"){
                var textured=ReadTextured(r);
                files.Add(file,textured);
                return textured;
            }
            if(header!="CWN2")throw new InvalidDataException(file);
            var palette=new Material[r.ReadInt32()];
            Shader shader=null;
            if(!GameManager.IsHeadless){
                shader=LitShader();
                if(!plating)plating=Coating("plating.png");
                if(!deck)deck=Coating("deck.png");
                if(file=="atlant.mesh.gz"){
                    if(!fracture)fracture=Coating("fracture.png");
                    if(!walk)walk=Coating("atlant-walk.png");
                    if(!hull)hull=Coating("atlant-hull.png");
                }
            }
            bool ship=file=="atlant.mesh.gz";
            var sides=ship?new Material[palette.Length]:null;
            for(int i=0;i<palette.Length;i++){
                Color c=new Color32(r.ReadByte(),r.ReadByte(),r.ReadByte(),255);
                if(shader){
                    var m=new Material(shader);m.name="CWNP paint "+i;
                    if(m.HasProperty("_BaseColor"))m.SetColor("_BaseColor",c);
                    if(m.HasProperty("_Color"))m.SetColor("_Color",c);
                    if(m.HasProperty("_Smoothness"))m.SetFloat("_Smoothness",i==8?.54f:.23f);
                    var tex=(i==fractureSwatch || i==longitudinalFractureSwatch)?fracture:
                        (i==3 || i==21)?deck:i==16?walk:
                        (i<=7 || i==12 || i==13 || i==22 || (!ship && i==10))?plating:null;
                    if(tex){
                        if(m.HasProperty("_BaseMap"))m.SetTexture("_BaseMap",tex);
                        if(m.HasProperty("_MainTex"))m.SetTexture("_MainTex",tex);
                    }
                    palette[i]=m;
                    if(ship && (i==0 || i==5 || i==6)){
                        var side=new Material(m);
                        side.name="Atlant hull "+i;
                        if(side.HasProperty("_BaseMap"))side.SetTexture("_BaseMap",hull);
                        if(side.HasProperty("_MainTex"))side.SetTexture("_MainTex",hull);
                        sides[i]=side;
                    }
                }
            }
            // Replace the three original Atlant pieces in place so the deck,
            // attachment order and compartment bindings keep their identifiers.
            var overlay=ship?Load("atlant-twin.mesh.gz").ToDictionary(piece=>piece.Name):null;
            if(ship && (overlay.Count!=3 || !overlay.ContainsKey("AK-130 foundation")
                || !overlay.ContainsKey("Gun mount 0") || !overlay.ContainsKey("Gun elevation 0")))
                throw new InvalidDataException("Invalid Atlant artwork");
            int count=r.ReadInt32();
            for(int i=0;i<count;i++){
                var p=new Piece();p.Name=new string(r.ReadChars(r.ReadInt32()));p.Pivot=Point(r);
                int sets=r.ReadInt32();
                Piece replacement;
                if(ship && overlay.TryGetValue(p.Name,out replacement)){
                    for(int s=0;s<sets;s++){
                        r.ReadInt32(); // old palette index
                        int triangles=r.ReadInt32();
                        int size=checked(triangles*(r.ReadBoolean()?72:48));
                        if(r.ReadBytes(size).Length!=size)throw new EndOfStreamException();
                    }
                    list.Add(replacement);
                    overlay.Remove(p.Name);
                    continue;
                }
                var groups=new int[sets][];p.Materials=new Material[sets];
                var vertices=new List<Vector3>();var normals=new List<Vector3>();var uv=new List<Vector2>();
                var skin=p.Name.StartsWith("Hull ",StringComparison.Ordinal) && !GameManager.IsHeadless?new List<int>():null;
                for(int s=0;s<sets;s++){
                    int swatch=r.ReadInt32();
                    bool hullSide=skin!=null && ship && sides[swatch]!=null;
                    p.Materials[s]=hullSide?sides[swatch]:palette[swatch];
                    int tris=r.ReadInt32();bool smooth=r.ReadBoolean();var indices=new int[3*tris];
                    for(int t=0;t<tris;t++){
                        Vector3 normal=Point(r);
                        for(int k=0;k<3;k++){
                            indices[t*3+k]=vertices.Count;
                            var pos=Point(r);vertices.Add(pos);normals.Add(normal);
                            var q=(pos+p.Pivot)/(file=="atlant.mesh.gz"?9f:2.1f);
                            float ax=Mathf.Abs(normal.x),ay=Mathf.Abs(normal.y),az=Mathf.Abs(normal.z);
                            if(hullSide){
                                var local=pos+p.Pivot;
                                uv.Add(new Vector2((local.z+94f)/188f,(local.y+10f)/24f));
                            }else if(swatch==fractureSwatch || swatch==longitudinalFractureSwatch){
                                var local=pos+p.Pivot;
                                float horizontal=swatch==longitudinalFractureSwatch?local.z:local.x;
                                float offset=p.Pivot.z*.071f;
                                uv.Add(new Vector2(horizontal/7f+offset,local.y/8f+offset*.63f));
                            }else uv.Add(ay>=ax && ay>=az?new Vector2(q.z,q.x):ax>=az?new Vector2(q.z,q.y):new Vector2(q.x,q.y));
                        }
                        if(smooth){
                            normals[normals.Count-2]=Point(r);
                            normals[normals.Count-1]=Point(r);
                        }
                    }
                    groups[s]=indices;
                    if(skin!=null && swatch!=fractureSwatch && swatch!=longitudinalFractureSwatch)skin.AddRange(indices);
                }
                var mesh=new Mesh();mesh.name=p.Name;
                if(vertices.Count>65535)mesh.indexFormat=IndexFormat.UInt32;
                mesh.SetVertices(vertices);mesh.SetNormals(normals);mesh.SetUVs(0,uv);mesh.subMeshCount=sets;
                for(int s=0;s<sets;s++)mesh.SetTriangles(groups[s],s,false);
                mesh.RecalculateBounds();p.Mesh=mesh;list.Add(p);
                if(skin!=null)outerPlating.Add(mesh,skin.ToArray());
            }
            if(ship && overlay.Count!=0)throw new InvalidDataException("Missing Atlant attachment");
        }
        files.Add(file,list);return list;
    }
    internal static Dictionary<string,Transform> Install(Transform root,string file){
        var items=new Dictionary<string,Transform>();
        foreach(var p in Load(file)){
            var go=new GameObject(p.Name);go.layer=root.gameObject.layer;
            var t=go.transform;t.SetParent(root,false);t.localPosition=p.Pivot;
            go.AddComponent<MeshFilter>().sharedMesh=p.Mesh;
            if(!GameManager.IsHeadless && !p.Name.StartsWith("Plate collider "))go.AddComponent<MeshRenderer>().sharedMaterials=p.Materials;
            items.Add(p.Name,t);
        }
        return items;
    }
    // Share visual assets directly with the projectile prefab. Rail displays get
    // neither projectile scripts, network identities nor flight effects.
    internal static void DisplayRound(Transform display,MissileDefinition definition){
        if(GameManager.IsHeadless)return;
        var root=definition.unitPrefab.transform;
        var copies=new Dictionary<Transform,Transform>{{root,display}};
        int count=0;
        foreach(var renderer in root.GetComponentsInChildren<MeshRenderer>(true)){
            if(!renderer.enabled || renderer.forceRenderingOff)continue;
            // Do not display all three Buk LODs on top of one another.
            if(definition.jsonKey==Catalog.BukRound && renderer.transform.name!="Buk_Round")continue;
            var filter=renderer.GetComponent<MeshFilter>();
            if(!filter || !filter.sharedMesh)continue;
            var dest=DisplayNode(renderer.transform,copies);
            if(!dest)continue;
            dest.gameObject.AddComponent<MeshFilter>().sharedMesh=filter.sharedMesh;
            var copy=dest.gameObject.AddComponent<MeshRenderer>();
            copy.sharedMaterials=renderer.sharedMaterials;
            copy.shadowCastingMode=renderer.shadowCastingMode;
            copy.receiveShadows=renderer.receiveShadows;
            count++;
        }
        if(count==0)Plugin.Log.LogWarning("No visible CWSP projectile mesh for naval display: "+definition.jsonKey);
    }
    private static Transform DisplayNode(Transform source,Dictionary<Transform,Transform> copies){
        Transform result;
        if(copies.TryGetValue(source,out result))return result;
        if(!source.gameObject.activeSelf || !source.parent)return null;
        var parent=DisplayNode(source.parent,copies);
        if(!parent)return null;
        result=PointAt(parent,source.name,source.localPosition,source.localRotation);
        result.gameObject.layer=parent.gameObject.layer;
        result.localScale=source.localScale;
        copies.Add(source,result);
        return result;
    }
    internal static void MaskStock(GameObject go){
        var mask=go.AddComponent<StockDisplayMask>();
        mask.stock=go.GetComponentsInChildren<Renderer>(true)
            .Where(r=>r is MeshRenderer || r is SkinnedMeshRenderer).ToArray();
        mask.Apply();
    }
    internal static Transform PointAt(Transform parent,string name,Vector3 position,Quaternion rotation){
        var t=new GameObject(name).transform;t.SetParent(parent,false);t.localPosition=position;t.localRotation=rotation;return t;
    }
    private sealed class Region {
        internal ShipPart part;
        internal Collider collider;
        internal Bounds bounds;
    }
    // Prefabs in the inactive template holder have empty Collider.bounds.
    // Calculate clone-local bounds from the original collider data instead.
    internal static Bounds Convert(Bounds source,Matrix4x4 toLocal){
        var b=new Bounds(toLocal.MultiplyPoint3x4(source.center),Vector3.zero);
        for(int i=0;i<8;i++){
            Vector3 sign=new Vector3((i&1)==0?-1:1,(i&2)==0?-1:1,(i&4)==0?-1:1);
            b.Encapsulate(toLocal.MultiplyPoint3x4(source.center+Vector3.Scale(sign,source.extents)));
        }
        return b;
    }
    internal static float RestWaterline(Ship ship){
        // Use the same compartment heights and fluid densities as WaterJob_Math.
        // This is a one-time artwork offset. The ship still pitches, rolls and sinks.
        var root=ship.transform;
        var parts=ship.GetComponentsInChildren<ShipPart>(true);
        var heights=new List<float>();var centres=new List<float>();var volumes=new List<float>();
        foreach(var part in parts){
            float height=Fields.Get<float>(part,"height"), volume=part.GetDisplacement();
            if(height<=0 || volume<=0)continue;
            var point=Fields.Get<Transform>(part,"forceTransform");
            centres.Add(root.InverseTransformPoint((point?point:part.transform).position).y);
            heights.Add(height);volumes.Add(volume);
        }
        if(heights.Count==0)return 0;
        var rootPart=ship.GetComponent<ShipPart>();
        var body=ship.GetComponent<Rigidbody>();
        float mass=rootPart?ship.GetComponentsInChildren<UnitPart>(true)
            .Where(p=>p.gameObject.activeSelf).Sum(p=>Fields.Get<float>(p,"mass")):(body?body.mass:0);
        float total=volumes.Sum();
        if(mass<=total*1.2f || mass>=total*1000f)return 0;
        float lo=centres.Select((c,i)=>c-heights[i]*.5f).Min();
        float hi=centres.Select((c,i)=>c+heights[i]*.5f).Max();
        for(int step=0;step<24;step++){
            float y=(lo+hi)*.5f,supported=0;
            for(int i=0;i<heights.Count;i++)
                supported+=volumes[i]*Mathf.Lerp(1.2f,1000f,.5f+(y-centres[i])/heights[i]);
            if(supported<mass)lo=y;else hi=y;
        }
        return (lo+hi)*.5f;
    }
    internal static void BindCompartments(Ship ship,Dictionary<string,Transform> items){
        Transform root=ship.transform;
        var regions=new List<Region>();
        foreach(var p in root.GetComponentsInChildren<ShipPart>(true)){
            int previousCount=regions.Count;
            foreach(var c in p.GetComponentsInChildren<Collider>(true)){
                if(c.isTrigger || c.GetComponentInParent<ShipPart>(true)!=p)continue;
                Bounds b;
                var box=c as BoxCollider;var mesh=c as MeshCollider;var sphere=c as SphereCollider;
                if(box)b=new Bounds(box.center,box.size);
                else if(mesh && mesh.sharedMesh)b=mesh.sharedMesh.bounds;
                else if(sphere)b=new Bounds(sphere.center,Vector3.one*sphere.radius*2);
                else continue;
                regions.Add(new Region{part=p,collider=c,bounds=Convert(b,root.worldToLocalMatrix*c.transform.localToWorldMatrix)});
            }
            if(regions.Count==previousCount){
                Bounds native=Fields.Get<Bounds>(p,"bounds");
                if(native.size.sqrMagnitude>.001f)
                    regions.Add(new Region{part=p,bounds=Convert(native,root.worldToLocalMatrix*p.transform.localToWorldMatrix)});
            }
        }
        if(regions.Count==0)throw new InvalidOperationException("No native ship damage collider regions");
        var assigned=new Dictionary<ShipPart,List<Renderer>>();
        foreach(var entry in items){
            if(entry.Key.StartsWith("Plate collider "))continue;
            var t=entry.Value;
            var b=Convert(t.GetComponent<MeshFilter>().sharedMesh.bounds, root.worldToLocalMatrix*t.localToWorldMatrix);
            string key=entry.Key;
            string attachment=null;
            if(key.StartsWith("VLS lid "))attachment="VLS bank "+(int.Parse(key.Substring(8))/BunkerRules.Cells);
            else if(key.StartsWith("Rail pair "))attachment="Rail pedestal "+key.Substring(10);
            else if(key.StartsWith("Standard display ") || key.StartsWith("Rail door "))attachment="Rail pedestal "+key.Split(' ')[2];
            else if(key.StartsWith("Tico structure Plinth "))attachment="Rail pedestal "+key.Substring(key.LastIndexOf(' ')+1);
            else if(key.StartsWith("Dish ") && !key.StartsWith("Dish base "))attachment="Dish base "+key.Substring(5);
            else if(key.StartsWith("Osa ") && !key.StartsWith("Osa rim "))
                attachment="Osa rim "+key.Substring(key.LastIndexOf(' ')+1);
            else if(key.StartsWith("G hatch ") || (key.StartsWith("Load ") && items.ContainsKey("Granit cell 0")))
                attachment="Granit cell "+key.Substring(key.LastIndexOf(' ')+1);
            else if(key.StartsWith("B hatch ") || key.StartsWith("B rear ") || key.StartsWith("Load "))
                attachment="Bazalt tube "+key.Substring(key.LastIndexOf(' ')+1);
            else if(key.StartsWith("F hatch "))
                attachment="Fort drum "+key.Substring(key.LastIndexOf(' ')+1);
            else if(key.StartsWith("M hatch "))attachment="Moskit tube "+key.Substring(8);
            else if(key.StartsWith("Uragan door "))attachment="Uragan base "+key.Split(' ')[2];
            else if(key.StartsWith("Sarych eye "))attachment=SarychEyes.Support(int.Parse(key.Substring(11)));
            else if(key.StartsWith("Uragan mount ") || key.StartsWith("Uragan arm "))
                attachment="Uragan base "+key.Substring(key.LastIndexOf(' ')+1);
            else if(key.StartsWith("AK-130 foundation ") || key.StartsWith("Gun elevation ") || key.StartsWith("AK-630 foundation "))
                attachment="Gun mount "+key.Substring(key.LastIndexOf(' ')+1);
            else if(key.StartsWith("Pop elevation ") || key.StartsWith("Pop Group "))
                attachment="Pop base "+key.Substring(key.LastIndexOf(' ')+1);
            else if(key=="Top Dome foundation 2")attachment="Top Dome 2";
            else if(key=="Top Dome foundation")attachment="Top Dome";
            else if(key=="AK-130 foundation")
                attachment="Gun mount 0";
            if(attachment!=null){
                // Keep both lids, the visible round and the port on the same
                // damage part as their own tube, including after a hull break.
                var mount=items[attachment];
                b=Convert(mount.GetComponent<MeshFilter>().sharedMesh.bounds,root.worldToLocalMatrix*mount.localToWorldMatrix);
            }
            Vector3 center=b.center;
            var region=regions.OrderBy(r=>r.bounds.SqrDistance(center)).ThenBy(r=>(r.bounds.center-center).sqrMagnitude).First();
            t.SetParent(region.part.transform,true);
            var renderer=t.GetComponent<MeshRenderer>();
            if(key.StartsWith("Hull ")){
                var collision=items["Plate collider "+key.Substring(5)];
                collision.SetParent(region.part.transform,true);
                var plate=HullPlate.Install(collision,region.part,ship,region.collider);
                t.SetParent(plate.transform,true);
                if(renderer){var finish=plate.gameObject.AddComponent<DamageFinish>();finish.part=plate;finish.surfaces=new Renderer[]{renderer};}
            }else if(renderer){
                List<Renderer> list;
                if(!assigned.TryGetValue(region.part,out list))assigned.Add(region.part,list=new List<Renderer>());
                list.Add(renderer);
            }
            var objects=Fields.Get<GameObject[]>(region.part,"disintegrateObjects") ?? new GameObject[0];
            Fields.Set(region.part,"disintegrateObjects",objects.Concat(new[]{t.gameObject}).ToArray());
        }
        foreach(var pair in assigned){
            var finish=pair.Key.gameObject.AddComponent<DamageFinish>();
            finish.part=pair.Key;finish.surfaces=pair.Value.OrderByDescending(r=>r.GetComponent<MeshFilter>().sharedMesh.bounds.size.sqrMagnitude).Take(3).ToArray();
        }
    }
}
}
