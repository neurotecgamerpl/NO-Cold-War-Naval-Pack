using System.Collections;
using UnityEngine;

namespace ColdWarNaval {
public sealed class GamePace:MonoBehaviour {
    public bool standard,boostedIntro;
    internal const float Intro=6f,Duration=36f;
    internal const float WaterOffset=3f;
    private Missile actor;
    internal static float MaxMach(bool air){return air?3.5f:.85f;}
    // Piecewise game-clock keyframes. The template owns movement direction,
    // map animation and the unpowered phase.
    internal static float Keyframe(float age){
        if(age<=Intro)return 2f*Mathf.Clamp01(age/Intro);
        return 2f+1.5f*Mathf.Clamp01((age-Intro)/15f);
    }
    // Optional CG-52 intro for game prefabs without a stock VLSBooster.
    // It eases into the existing second keyframe. The CG-47 remains linear.
    internal static float IntroFrame(float age){
        if(age>=Intro)return Keyframe(age);
        float t=Mathf.Clamp01(age/Intro);
        return 2f*t*(2f-t);
    }
    private static readonly WaitForFixedUpdate tick=new WaitForFixedUpdate();
    private void OnEnable(){actor=GetComponent<Missile>();StartCoroutine(Play());}
    private void OnDisable(){StopAllCoroutines();actor=null;}
    // The local sea plane moves when NO shifts the world origin. Do not cache
    // its Y or use the interpolated graphics transform for the physics body.
    internal static void Waterline(Missile item){
        if(!item || item.disabled || !item.LocalSim || !item.definition ||
           item.definition.jsonKey!=Catalog.Harpoon || !item.rb || item.rb.isKinematic ||
           item.timeSinceSpawn<=0f || !item.EngineOn())return;
        var body=item.rb;
        Vector3 p=body.position;
        float bottom=Datum.LocalSeaY+WaterOffset;
        if(p.y<bottom){
            p.y=bottom;
            body.position=p;
        }
        float dt=Time.fixedDeltaTime;
        Vector3 v=body.linearVelocity;
        if(dt>0f && v.y<0f && p.y+v.y*dt<bottom){
            v.y=(bottom-p.y)/dt;
            body.linearVelocity=v;
        }
    }
    private void FixedUpdate(){
        if(!standard)Waterline(actor);
    }
    private IEnumerator Play(){
        while(actor){
            yield return tick;
            if(!actor || actor.disabled || !actor.LocalSim || !actor.rb || actor.rb.isKinematic)continue;
            // Catch motion applied by other components or by Unity during the step.
            if(!standard)Waterline(actor);
            var velocity=actor.rb.linearVelocity;
            if(standard && actor.boosterIsAttached)continue;
            float current=velocity.magnitude;
            if(current<.01f)continue;
            float cap=MaxMach(standard);
            if(standard && actor.timeSinceSpawn<=Duration){
                cap=Mathf.Max(.08f,boostedIntro?IntroFrame(actor.timeSinceSpawn):Keyframe(actor.timeSinceSpawn));
            }
            float gameSpeed=cap*LevelInfo.GetSpeedOfSound(Mathf.Max(0,actor.transform.position.y-Datum.LocalSeaY));
            if(!standard || actor.timeSinceSpawn>Duration || !actor.EngineOn())gameSpeed=Mathf.Min(current,gameSpeed);
            if(!standard && actor.EngineOn() && !actor.boosterIsAttached && actor.timeSinceSpawn>=6f)
                gameSpeed=MaxMach(false)*LevelInfo.GetSpeedOfSound(0f);
            if(gameSpeed!=current){
                actor.rb.linearVelocity=velocity*(gameSpeed/current);
                actor.speed=gameSpeed;
            }
        }
    }
}
}
