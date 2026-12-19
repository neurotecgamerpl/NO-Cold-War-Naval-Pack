using System;
using System.Collections;
using System.Reflection;
using UnityEngine;

namespace ColdWarNaval {
// Keep the component tree, effect references, event subscriptions and stage
// order of the stock game prefab. Never pass these two clones to GameMotors.
public sealed class TomahawkPlayback:MonoBehaviour {
    private static readonly MethodInfo clone=typeof(object).GetMethod("MemberwiseClone",BindingFlags.NonPublic|BindingFlags.Instance);
    private static readonly WaitForFixedUpdate tick=new WaitForFixedUpdate();
    private Missile actor;
    private double distance;
    internal PersistentID lastFortEvent;
    internal static void CopyPreset(Missile actor,float cardSpeed){
        var source=Fields.Get<Array>(actor,"motors");
        var result=(Array)source.Clone();
        int last=-1;
        for(int i=0;i<source.Length;i++){
            object value=source.GetValue(i);
            if(value==null)continue;
            var copy=clone.Invoke(value,null);
            result.SetValue(copy,i);
            if(Fields.Get<float>(copy,"fuelMass")>0f)last=i;
        }
        if(last<0)throw new InvalidOperationException("Missing cruise preset on "+actor.name);
        // Keep the 1.3.0 map budget on the final entry only. Do not synthesise
        // a second stage or reset fields on a live Unity component.
        var cruise=result.GetValue(last);
        Fields.Set(cruise,"burnTime",Mathf.Max(2100f,Fields.Get<float>(cruise,"burnTime")));
        Fields.Set(cruise,"topSpeed",cardSpeed);
        Fields.Set(actor,"motors",result);
    }
    internal void OnEnable(){
        actor=GetComponent<Missile>();
        distance=0;
        StartCoroutine(Observe());
    }
    internal void OnDisable(){StopAllCoroutines();actor=null;distance=0;}
    private IEnumerator Observe(){
        while(actor){
            yield return tick;
            Step();
        }
    }
    internal void Step(){
        if(!actor || actor.disabled || !actor.LocalSim || !actor.rb || actor.rb.isKinematic)return;
        var velocity=actor.rb.linearVelocity;
        distance+=new Vector2(velocity.x,velocity.z).magnitude*Time.fixedDeltaTime;
        if(distance>=BunkerRules.MapRange){
            actor.Detonate(velocity,false,false);
            actor=null;
            return;
        }
        // Leave startup to Nuclear Option. Only apply the requested upper
        // limit to a game object already exceeding it. No minimum speed.
        if(actor.boosterIsAttached)return;
        float cap=BunkerRules.Mach*LevelInfo.GetSpeedOfSound(Mathf.Max(0,actor.transform.position.y-Datum.LocalSeaY));
        if(cap<=0 || velocity.sqrMagnitude<=cap*cap)return;
        actor.rb.linearVelocity=Vector3.ClampMagnitude(velocity,cap);
        actor.speed=cap;
    }
}

// These are two MeshRenderer children. The simulation root and stock effect
// objects retain their original transforms, including on pooled instances.
public sealed class TomahawkWings:MonoBehaviour {
    public Transform port,starboard;
    public float showAfter;
    private Missile actor;
    private bool finished;
    internal void OnEnable(){
        actor=GetComponent<Missile>();
        finished=GameManager.IsHeadless;
        if(!finished)Pose(0f);
    }
    internal void OnDisable(){Pose(1f);actor=null;finished=true;}
    internal void LateUpdate(){
        if(finished || !actor || actor.disabled)return;
        float t=Mathf.Clamp01((actor.timeSinceSpawn-showAfter)/.55f);
        Pose(t*t*(3f-2f*t));
        if(t>=1f)finished=true;
    }
    private void Pose(float amount){
        float angle=86f*(1f-amount);
        if(port)port.localRotation=Quaternion.AngleAxis(-angle,Vector3.up);
        if(starboard)starboard.localRotation=Quaternion.AngleAxis(angle,Vector3.up);
    }
}
}
