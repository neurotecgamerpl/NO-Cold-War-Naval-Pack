using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;

internal static class VerifyPack {
    static void Check(bool ok, string issue) { if (!ok) throw new InvalidDataException(issue); }
    static string TypeName(TypeReference v){return v.FullName.TrimEnd('&');}
    static TypeReference Field(TypeDefinition td,string name) {
        while(td != null) {
            var f=td.Fields.FirstOrDefault(x=>x.Name==name);
            if(f!=null)return f.FieldType;
            td=td.BaseType==null?null:td.BaseType.Resolve();
        }
        throw new InvalidDataException("Unresolved injected field "+name);
    }
    static int ValidatePatch(TypeDefinition type, CustomAttribute a, ModuleDefinition game) {
        MethodDefinition target;
        if (a.ConstructorArguments.Count==0 && type.Name=="RemoteDoorCue") {
            target=game.GetType("Unit").Methods.Single(m=>m.Name.StartsWith("UserCode_RpcSingleRemoteFire_",StringComparison.Ordinal));
        } else {
            var ca=a.ConstructorArguments;
            Check(ca.Count>=2,"Unrecognized target format on "+type.FullName);
            var decl=(TypeReference)ca[0].Value;
            var name=(string)ca[1].Value;
            var matches=decl.Resolve().Methods.Where(m=>m.Name==name);
            if(ca.Count>2) {
                var wanted=((CustomAttributeArgument[])ca[2].Value).Select(arg=>((TypeReference)arg.Value).FullName);
                matches=matches.Where(m=>m.Parameters.Select(z=>z.ParameterType.FullName).SequenceEqual(wanted));
            }
            var options=matches.ToArray();
            Check(options.Length==1,"Unresolved or ambiguous "+decl.FullName+"."+name+" on "+type.Name+" ("+options.Length+" matches)");
            target=options[0];
        }
        var names=new[]{"Prefix","Postfix","Transpiler","Finalizer"};
        var handlers=type.Methods.Where(m=>names.Contains(m.Name) || m.CustomAttributes.Any(z=>names.Any(n=>z.AttributeType.Name=="Harmony"+n))).ToArray();
        Check(handlers.Length>0, "No patch methods on "+type.FullName);
        int nChecked=0;
        var states=new HashSet<string>();
        foreach(var h in handlers) {
            Check(h.IsStatic,"Non-static patch "+h.FullName);
            foreach(var p in h.Parameters) {
                TypeReference expected=null;
                string name=p.Name;
                if(name=="__state"){states.Add(TypeName(p.ParameterType));continue;}
                if(name=="__instance")expected=target.DeclaringType;
                else if(name=="__result")expected=target.ReturnType;
                else if(name=="__runOriginal") expected=type.Module.TypeSystem.Boolean;
                else if(name.StartsWith("___")) expected=Field(target.DeclaringType,name.Substring(3));
                else if(name.StartsWith("__")){
                    int index;
                    if(int.TryParse(name.Substring(2),out index)) expected=target.Parameters[index].ParameterType;
                }else if(h.Name!="Transpiler"){
                    var named=target.Parameters.FirstOrDefault(v=>v.Name==name);
                    Check(named!=null,"Missing named parameter "+p.Name+" on "+target.FullName);
                    expected=named.ParameterType;
                }
                if(expected!=null){
                    Check(TypeName(expected)==TypeName(p.ParameterType),h.FullName+" parameter "+name+" expected "+TypeName(expected)+" found "+TypeName(p.ParameterType));
                    nChecked++;
                }
            }
        }
        Check(states.Count<=1,"Mismatched state types on "+type.FullName);
        return nChecked;
    }
    static void VerifyResources(ModuleDefinition module, string dir) {
        var files=Directory.GetFiles(dir).ToDictionary(k=>Path.GetFileName(k));
        int count=files.Count;long total=0;
        foreach(var r in module.Resources) {
            Check(files.ContainsKey(r.Name),"Unexpected resource "+r.Name);
            Check(r is EmbeddedResource, "Not embedded: "+r.Name);
            var bytes=((EmbeddedResource)r).GetResourceData();
            Check(bytes.Length>0 && bytes.SequenceEqual(File.ReadAllBytes(files[r.Name])),"Different resource "+r.Name);
            total+=bytes.Length;
            files.Remove(r.Name);
        }
        Check(files.Count==0,"Missing resources "+string.Join(",",files.Keys));
        Console.WriteLine("PASS: "+count+" embedded resources match source byte for byte ("+total+" bytes).");
    }
    static void Main(string[] args) {
        var res=new DefaultAssemblyResolver();
        res.AddSearchDirectory(args[2]);
        res.AddSearchDirectory(args[3]);
        var rp=new ReaderParameters {AssemblyResolver=res};
        using(var mod=ModuleDefinition.ReadModule(args[0],rp)){
            var game=res.Resolve(mod.AssemblyReferences.Single(z=>z.Name=="Assembly-CSharp")).MainModule;
            Check(game.Mvid==Guid.Parse("69548525-910b-4727-8778-bcce0119502d"),"Wrong game library "+game.Mvid);
            var plugin=mod.GetType("ColdWarNaval.Plugin").CustomAttributes.Single(a=>a.AttributeType.Name=="BepInPlugin");
            string version=(string)plugin.ConstructorArguments[2].Value;
            Check(mod.Assembly.Name.Name=="ColdWarNavalPack" && mod.Assembly.Name.Version.ToString(3)==version,"Assembly / plugin version mismatch");
            Console.WriteLine("PASS: "+mod.Assembly.Name.FullName+" / BepInEx "+version+" / game MVID "+game.Mvid);
            VerifyResources(mod,args[1]);
            int np=0,nargs=0;
            foreach(var t in mod.GetTypes()) foreach(var ca in t.CustomAttributes.Where(c=>c.AttributeType.FullName=="HarmonyLib.HarmonyPatch")){
                nargs+=ValidatePatch(t,ca,game); np++;
            }
            Check(np>=31,"Fewer Harmony targets than baseline");
            Console.WriteLine("PASS: "+np+" declarative Harmony patches and "+nargs+" injected arguments matched against game metadata. Dynamic CWSP hook excluded.");
        }
    }
}
