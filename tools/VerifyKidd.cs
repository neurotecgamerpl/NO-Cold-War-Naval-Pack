using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Run against the installed game assemblies and the finished embedded plugin.
internal static class VerifyKidd {
    private static void Check(bool success, string detail) {
        if (!success) throw new InvalidDataException(detail);
    }
    private static MethodDefinition Method(ModuleDefinition module,string type,string name) {
        return module.GetType(type).Methods.Single(m=>m.Name==name);
    }
    private static void HasCall(MethodDefinition caller,string type,string name) {
        Check(caller.Body.Instructions.Select(i=>i.Operand as MethodReference)
                  .Any(m=>m!=null && m.DeclaringType.Name==type && m.Name==name),
              caller.FullName+" no longer calls "+type+"."+name);
    }
    private static string Text(BinaryReader r) {
        return Encoding.UTF8.GetString(r.ReadBytes(r.ReadInt32()));
    }
    private static void VerifyModel(ModuleDefinition mod) {
        var mesh=(EmbeddedResource)mod.Resources.Single(r=>r.Name=="kidd.mesh.gz");
        var nodes=new HashSet<string>();
        var swatches=new HashSet<int>();
        using(var compressed=mesh.GetResourceStream())
        using(var gzip=new GZipStream(compressed,CompressionMode.Decompress))
        using(var r=new BinaryReader(gzip)) {
            Check(new string(r.ReadChars(4))=="TC01","Kidd mesh type");
            int count=r.ReadInt32();
            for(int i=0;i<count;i++) {
                Check(swatches.Add(r.ReadInt32()),"duplicate material");
                string texture=Text(r);
                if(texture.Length>0)Check(mod.Resources.Any(a=>a.Name==texture),"missing coating "+texture);
                r.ReadBoolean();
            }
            int parts=r.ReadInt32();
            for(int i=0;i<parts;i++) {
                string name=Text(r);
                Check(nodes.Add(name),"duplicate node "+name);
                r.ReadSingle();r.ReadSingle();r.ReadSingle();
                int groups=r.ReadInt32();
                for(int j=0;j<groups;j++) {
                    Check(swatches.Contains(r.ReadInt32()),name+" texture id");
                    int size=checked(r.ReadInt32()*96);
                    Check(size>0 && r.ReadBytes(size).Length==size,name+" truncated mesh");
                }
            }
            Check(gzip.ReadByte()==-1,"unparsed mesh data");
        }
        var required=new List<string>{"Air search","Navigation low","Screw port","Screw starboard"};
        for(int i=0;i<2;i++) {
            foreach(var prefix in new[]{"Rail pedestal ","Rail pair ","Dish base ","Dish "})required.Add(prefix+i);
            for(int j=0;j<2;j++) {
                required.Add("Standard display "+i+" "+j);
                required.Add("Rail door "+i+" "+j);
            }
        }
        for(int i=0;i<8;i++)required.Add("Canister "+i);
        for(int i=0;i<4;i++){required.Add("Gun mount "+i);required.Add("Gun elevation "+i);}
        foreach(var side in new[]{"port","starboard"})
            for(int i=0;i<12;i++){
                required.Add("Hull "+side+" "+i.ToString("D2"));
                required.Add("Plate collider "+side+" "+i.ToString("D2"));
            }
        foreach(string name in required)Check(nodes.Contains(name),"missing prefab lookup "+name);
        Console.WriteLine("PASS: "+nodes.Count+" embedded DDG-993 meshes; "+required.Count+" factory/compartment anchor names and all material resources.");
    }
    private static void Main(string[] args) {
        using(var mod=ModuleDefinition.ReadModule(args[0]))
        using(var game=ModuleDefinition.ReadModule(args[1])) {
            VerifyModel(mod);
            const string catalog="ColdWarNaval.Catalog", controller="ColdWarNaval.Ticonderoga";
            var m=Method(mod,catalog,"Prefix");
            HasCall(m,"Catalog","RegisterKidd");
            HasCall(Method(mod,catalog,"RegisterKidd"),"Catalog","FitKidd");
            var fit=Method(mod,catalog,"FitKidd");
            foreach(string stage in new[]{"InstallKiddRail","InstallKiddDeckBank"})HasCall(fit,"Catalog",stage);
            HasCall(fit,"ShipWeapons","InstallGuns");
            HasCall(fit,"Artwork","BindCompartments");
            foreach(string stage in new[]{"InstallKiddRail","InstallKiddDeckBank"})
                HasCall(Method(mod,catalog,stage),"Catalog","AddMagazine");
            HasCall(Method(mod,catalog,"AddMagazine"),"ShipWeapons","FitTurret");

            var fire=Method(game,"MissileLauncher","Fire");
            HasCall(fire,"Spawner","SpawnMissile");
            HasCall(Method(mod,"ColdWarNaval.MissileCreated","Postfix"),"Ticonderoga","Created");
            HasCall(Method(mod,controller,"Created"),"Ticonderoga","KiddCreated");
            HasCall(Method(mod,"ColdWarNaval.KiddFire","Prefix"),"Ticonderoga","KiddCanFire");
            HasCall(Method(mod,"ColdWarNaval.KiddFire","Finalizer"),"Ticonderoga","KiddEndRim");
            HasCall(Method(mod,"ColdWarNaval.KiddChooseTarget","Prefix"),"Ticonderoga","FilterKidd");
            HasCall(Method(mod,"ColdWarNaval.RemoteDoorCue","Prefix"),"Ticonderoga","ReceiveKidd");
            HasCall(Method(game,"Unit","SingleRemoteFire"),"Unit","RpcSingleRemoteFire");
            var sync=game.GetType("Unit").Methods.Single(v=>v.Name.StartsWith("UserCode_RpcSyncAmmoCount_"));
            var stores=new HashSet<string>(sync.Body.Instructions.Where(i=>i.OpCode==OpCodes.Stfld)
                .Select(i=>((FieldReference)i.Operand).FullName));
            Check(stores.Contains("System.Int32 WeaponStation::Ammo") && stores.Contains("System.Int32 Weapon::ammo"),
                  "native remote station counters");
            Console.WriteLine("PASS: real NO factory, independent station creation, target/commit hooks, synchronous spawn dispatch and native remote ammo/cue API.");
        }
    }
}
