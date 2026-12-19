using System;
using System.Linq;
using Mono.Cecil;
class VerifyOrlan {
    static void Check(bool ok,string s){ if(!ok)throw new Exception(s); }
    static int CallAt(MethodDefinition m,string name){
        var call=m.Body.Instructions.First(x=>x.Operand is MethodReference && ((MethodReference)x.Operand).Name==name);
        return call.Offset;
    }
    static void Main(string[] a){
        using(var mod=ModuleDefinition.ReadModule(a[0]))
        using(var game=ModuleDefinition.ReadModule(a[1])){
            var gun=game.GetType("Gun");
            foreach(string k in new[]{"fireRate","fireInterval","bulletSelfDestruct"})
                Check(gun.Fields.Single(f=>f.Name==k).FieldType.FullName=="System.Single",k);
            var fixedStep=gun.Methods.Single(m=>m.Name=="FixedUpdate");
            foreach(string k in new[]{"fireRate","fireInterval"})
                Check(fixedStep.Body.Instructions.Any(x=>(x.Operand as FieldReference)?.Name==k),k+" unused");
            var config=mod.GetType("ColdWarNaval.ShipWeapons").Methods.Single(m=>m.Name=="InstallGuns");
            int copy=CallAt(config,"CopyGun"), cadence=CallAt(config,"ApplyCadence"), fitted=CallAt(config,"FitTurret");
            Check(copy<cadence && cadence<fitted,"setup order");
            Check(config.Body.Instructions.Any(i=>(i.Operand as MethodReference)?.FullName.Contains("Ak100Card::ApplyCadence")==true && i.Offset==cadence),"cadence");
            Check(config.Body.Instructions.Any(i=>(i.Operand as MethodReference)?.FullName.Contains("Ak100Card::Apply(")==true && i.Offset<copy),"card");
            Check(CallAt(mod.GetType("ColdWarNaval.DeckGunClearance").Methods.Single(m=>m.Name=="Clear"),"Allowed")>0,"game range guard");
            Check(CallAt(mod.GetType("ColdWarNaval.TicoSlotFilter").Methods.Single(m=>m.Name=="Prefix"),"Filter")>0,"game candidates");
            var card=mod.GetType("ColdWarNaval.Ak100Card");
            foreach(var pair in new[]{("Rpm",50f),("Interval",1.2f),("Minimum",100f),("Maximum",21000f),("MissileMaximum",5000f)}){
                Check((float)card.Fields.Single(f=>f.Name==pair.Item1).Constant==pair.Item2,pair.Item1);
            }
            Console.WriteLine("PASS: ORLAN-R02 compiled settings, NO 0.35 Gun timing fields, card, cadence after CopyGun and before FitTurret, candidate filter and final range check.");
        }
    }
}
