using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
class CheckLinks{
  static void Expect(bool b,string text){if(!b)throw new Exception(text);}
  static string Value(ModuleDefinition mod,string t,string f){return (string)mod.GetType(t).Fields.Single(x=>x.Name==f).Constant;}
  static void Main(string[] args){
    var resolver=new DefaultAssemblyResolver();resolver.AddSearchDirectory(args[3]);resolver.AddSearchDirectory(Path.GetDirectoryName(Path.GetFullPath(args[0])));var options=new ReaderParameters {AssemblyResolver=resolver};
    using(var no=ModuleDefinition.ReadModule(args[0],options))
    using(var naval=ModuleDefinition.ReadModule(args[1],options))
    using(var sam=ModuleDefinition.ReadModule(args[2],options)){
      var plugin=sam.Types.SelectMany(t=>t.CustomAttributes).Single(a=>a.AttributeType.Name=="BepInPlugin");
      var dep=naval.GetType("ColdWarNaval.Plugin").CustomAttributes.Single(a=>a.AttributeType.Name=="BepInDependency");
      Expect((string)dep.ConstructorArguments[0].Value==(string)plugin.ConstructorArguments[0].Value,"plugin");
      var v=(string)plugin.ConstructorArguments[2].Value;
      Expect(Value(sam,"S75Pack.CatalogKeys","FiveV55R")==Value(naval,"ColdWarNaval.Catalog","Fort"),"5V");
      Expect(Value(sam,"S75Pack.CatalogKeys","OsaRound")==Value(naval,"ColdWarNaval.Catalog","Osa"),"Osa");
      Expect(Value(sam,"S75Pack.CatalogKeys","BukRound")==Value(naval,"ColdWarNaval.Catalog","BukRound"),"9M38");
      var ma=sam.GetType("S75Pack.Rules").Methods.Single(m=>m.Name=="HasMapArc");
      Expect(ma.IsStatic && ma.Parameters.Single().ParameterType.FullName=="Unit" && ma.ReturnType.FullName=="System.Boolean","arc");
      foreach(var p in new[]{"FlightSmoke.singleBurn","FlightSmoke.singleTail","FlightSmoke.ignitionDelay","PackBurnMass.dryMass"}){
        string[] f=p.Split('.');
        Expect(sam.GetType("S75Pack."+f[0]).Fields.Single(field=>field.Name==f[1]).FieldType.FullName=="System.Single",p);
      }
      var keys=new[]{"Tico","Bunker","Standard","Boosted","TomB","TomC","Harpoon","Orlan","Atlant","Bazalt","Granit","Sarych","Moskit","Kidd"};
      var names=keys.Select(k=>Value(naval,"ColdWarNaval.Catalog",k)).ToArray();
      Expect(names.Distinct().Count()==keys.Length,"duplication");
      foreach(var p in new[]{"ShipDefinition.shipInfo","ShipInfo.topSpeed","ShipPropulsion.thrust","MissileLauncher.launchSound","MissileDefinition.cachedMass","OpticalSeekerCruiseMissile.altitudeTarget","OpticalSeekerCruiseMissile.tangibleDelay","MissileLauncher.launchTransforms","MissileLauncher.currentCell","MissileLauncher.maxAmmo","MissileLauncher.ejectionVelocity","Turret.aimSolver","Turret.potentialTargets"}){
        var f=p.Split('.');
        Expect(no.GetType(f[0]).Fields.Any(field=>field.Name==f[1]),p);
      }
      Console.WriteLine("PASS: CWSP "+v+" dependency GUID, catalogue keys, HasMapArc signature, four component fields, 9M38 key, "+keys.Length+" unique CWNP keys and game fields.");
    }
  }
}
