using System;
using System.Linq;
using System.Reflection;
using UnityEngine;
using Object=UnityEngine.Object;

namespace ColdWarNaval {
internal static class GameMotors {
    static readonly MethodInfo copy=typeof(object).GetMethod("MemberwiseClone",BindingFlags.NonPublic|BindingFlags.Instance);
    internal static void Configure(Missile m,float speed,float minDuration=950f){
        // Use the same two-stage timeline on ship-launched templates with and without a separate VLS booster.
        var extra=m.GetComponentsInChildren<VLSBooster>(true);
        var original=Fields.Get<Array>(m,"motors");
        var powered=original.Cast<object>().Where(s=>s!=null && Fields.Get<float>(s,"fuelMass")>0f).ToArray();
        if(powered.Length==0)throw new InvalidOperationException("Missing native projectile motor on "+m.name);
        const int count=2;
        var motors=Array.CreateInstance(original.GetType().GetElementType(),count);
        float total=powered.Sum(s=>Fields.Get<float>(s,"fuelMass"));
        float boost=powered.Length>1?Fields.Get<float>(powered[0],"fuelMass"):total*.20f;
        for(int i=0;i<count;i++){
            object donor=i==0?powered[0]:powered[powered.Length-1];
            object stage=copy.Invoke(donor,null);
            Fields.Set(stage,"burnTime",i==0?6f:Mathf.Max(minDuration,Fields.Get<float>(donor,"burnTime")));
            Fields.Set(stage,"fuelMass",i==0?boost:total-boost);
            Fields.Set(stage,"burnRate",0f);Fields.Set(stage,"delayTimer",0f);Fields.Set(stage,"activated",false);
            Fields.Set(stage,"topSpeed",speed);
            if(i==1 && powered.Length==1)Fields.Set(stage,"startupSource",null);
            if(i==0 && extra.Length>0){
                foreach(var field in new[]{"particleSystems","trailEmitters","audioSources","lights"}){
                    var visual=Fields.Get<Array>(extra[0],field);
                    if(visual!=null && visual.Length>0 && Fields.Find(stage,field).FieldType.IsInstanceOfType(visual))Fields.Set(stage,field,visual);
                }
            }
            motors.SetValue(stage,i);
        }
        foreach(var b in extra)Object.DestroyImmediate(b);
        m.boosterIsAttached=false;Fields.Set(m,"motors",motors);
    }
}
}
