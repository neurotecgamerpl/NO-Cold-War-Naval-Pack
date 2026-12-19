using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace ColdWarNaval {
internal static partial class Artwork {
    private static void Check(bool ok,string msg){if(!ok)throw new Exception(msg);}
    private static void Compare(Mesh a,Mesh b,bool uv){
        Check(a.vertices.SequenceEqual(b.vertices),a.name+" positions");
        Check(a.normals.SequenceEqual(b.normals),a.name+" normals");
        Check(a.groups.Count==b.groups.Count&&a.groups.Zip(b.groups,(x,y)=>x.SequenceEqual(y)).All(x=>x),a.name+" indices");
        if(uv)Check(a.uv.SequenceEqual(b.uv),a.name+" uvs");
    }
    private static void CheckInstall(string path,List<Piece> list) {
        var root=new GameObject("Root").transform;
        var installed=Install(root,path);
        Check(installed.Count==list.Count,path+" installed length");
        foreach(var p in list){
            var t=installed[p.Name];
            Check(t.parent==root&&t.localPosition.Equals(p.Pivot),p.Name+" location");
            Check(t.GetComponent<MeshFilter>().sharedMesh==p.Mesh,p.Name+" mesh");
            var r=t.GetComponent<MeshRenderer>();
            if(GameManager.IsHeadless||p.Name.StartsWith("Plate collider "))Check(!r,p.Name+" unneeded renderer");
            else Check(r&&r.sharedMaterials==p.Materials,p.Name+" renderer");
        }
    }
    public static void Main(string[] args){
        const string a="atlant.mesh.gz",s="sarych.mesh.gz",t="atlant-twin.mesh.gz";
        string[] names={"Gun mount 0","Gun elevation 0","AK-130 foundation"};
        GameManager.IsHeadless=args[0]=="headless";
        if(args[1]=="sarych")Load(s);
        var atlant=Load(a);var sarych=Load(s);var patch=Load(t);
        Check(atlant.Count==190&&sarych.Count==165&&patch.Count==3,"piece counts");
        Check(files.Count==3&&Mesh.allocations==355,"only final meshes built");
        var at=atlant.ToDictionary(p=>p.Name);
        var sa=sarych.ToDictionary(p=>p.Name);
        var tc=patch.ToDictionary(p=>p.Name);
        foreach(var name in names){
            Check(ReferenceEquals(at[name],tc[name]),name+" not direct replacement");
            var donor=sa[name=="AK-130 foundation"?name+" 0":name];
            if(name!="AK-130 foundation")Compare(at[name].Mesh,donor.Mesh,true);
            if(!GameManager.IsHeadless){
                var tex=at[name].Materials.Single().map;
                Check(tex.name=="sarych-7.png"&&tex==donor.Materials.Single().map,name+" texture");
            }
        }
        var delta=at[names[0]].Pivot-sa[names[0]].Pivot;
        Check((delta-(at[names[1]].Pivot-sa[names[1]].Pivot)).sqrMagnitude<1e-8,"pivot offset");
        for(int i=0;i<5;i++){
            Check(ReferenceEquals(Load(a),atlant)&&ReferenceEquals(Load(s),sarych)&&ReferenceEquals(Load(t),patch),"cache identity");
            CheckInstall(a,atlant);CheckInstall(s,sarych);
            Check(atlant.Count==190&&sarych.Count==165&&files.Count==3&&Mesh.allocations==355,"duplicate pieces");
        }
        // CWN2 declares five images, Sarych TC01 four (including
        // its own fracture.png). Overlay reuses existing sarych-7.png.
        Check(Texture2D.allocations==(GameManager.IsHeadless?0:9),"texture count "+Texture2D.allocations);
        // Same CWN2 as an unpatched resource alias. This route uses a different UV scale.
        var old=Load("base.mesh.gz");
        Check(atlant.Select(p=>p.Name).SequenceEqual(old.Select(p=>p.Name)),"CWN2 order");
        int retained=0;
        foreach(var p in old){
            var replacement=at[p.Name];
            if(tc.ContainsKey(p.Name)){
                Check(!replacement.Mesh.vertices.SequenceEqual(p.Mesh.vertices),p.Name+" still uses CWN2");
                if(p.Name==names[0])Check(replacement.Pivot.Equals(p.Pivot),"Atlant mount attachment");
            }else{
                Check(replacement.Pivot.Equals(p.Pivot),p.Name+" base location");
                Compare(replacement.Mesh,p.Mesh,false);
                retained++;
            }
        }
        Check(retained==187,"retained CWN2");
        Console.WriteLine("PASS {0} {1}-first: 190 Atlant, 165 Sarych, 3 exact TC01 replacements, 187 preserved CWN2 meshes, correct order, 5 repeat loads and installs with no duplicates, 355 total live meshes, {2} textures before baseline read.",args[0],args[1],Texture2D.allocations);
    }
}
}
