using System.Collections.Generic;
using System.Reflection.Emit;
using HarmonyLib;

namespace ColdWarNaval {
[HarmonyPatch(typeof(Laser),"FixedUpdate")]
internal static class BazaltLaser {
    // Scale only the damage from the game's laser hit callback on a P-500.
    // Other damage sources can call the same interface directly.
    internal static void Apply(IDamageable receiver,float pierce,float blast,float amountAffected,float heat,float impact,PersistentID dealer){
        var missile=receiver as Missile;
        if(missile && missile.definition && missile.definition.jsonKey==Catalog.Bazalt){
            blast*=.5f;
            heat*=.5f;
        }
        receiver.TakeDamage(pierce,blast,amountAffected,heat,impact,dealer);
    }
    static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions){
        var take=AccessTools.Method(typeof(IDamageable),"TakeDamage");
        var apply=AccessTools.Method(typeof(BazaltLaser),"Apply");
        foreach(var instruction in instructions){
            if(instruction.opcode==OpCodes.Callvirt && Equals(instruction.operand,take)){
                instruction.opcode=OpCodes.Call;
                instruction.operand=apply;
            }
            yield return instruction;
        }
    }
}
}
