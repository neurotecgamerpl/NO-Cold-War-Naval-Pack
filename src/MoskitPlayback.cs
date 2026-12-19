using System.Collections;
using System.Reflection;
using UnityEngine;

namespace ColdWarNaval {
// Game-only animation values. The native NO object owns its path, target and damage events.
public sealed class MoskitPlayback:MonoBehaviour {
    public OpticalSeekerCruiseMissile seeker;
    internal const float Mach=2.35f,Cruise=10f,Low=7f,Effect=200f;
    internal const float Transition=3000f,Near=500f;
    private static readonly WaitForFixedUpdate tick=new WaitForFixedUpdate();
    private Missile item;
    private double distance;
    private FieldInfo height;
    private float lastHeight;
    private Unit marker;

    internal static float Offset(float mapDistance){
        return Mathf.SmoothStep(Low,Cruise,Mathf.InverseLerp(Near,Transition,mapDistance));
    }
    private void SetOffset(float value){
        if(!seeker || value==lastHeight)return;
        if(height==null)height=Fields.Find(seeker,"altitudeTarget");
        height.SetValue(seeker,value);lastHeight=value;
    }
    internal void OnEnable(){
        item=GetComponent<Missile>();marker=null;distance=0;
        lastHeight=-1;SetOffset(Cruise);StartCoroutine(Play());
    }
    internal void OnDisable(){StopAllCoroutines();SetOffset(Cruise);marker=null;item=null;}
    private bool Active(){
        return item && !item.disabled && item.LocalSim && item.rb && !item.rb.isKinematic && item.timeSinceSpawn>0f;
    }
    private void FixedUpdate(){if(Active() && item.EngineOn())UpdateWaterline();}
    internal void UpdateWaterline(){
        float level=Cruise;
        if(item.targetID.IsValid){
            if(!marker || marker.persistentID!=item.targetID)UnitRegistry.TryGetUnit(item.targetID,out marker);
            if(marker && !marker.disabled){
                Vector3 delta=marker.transform.position-item.rb.position;
                level=Offset(new Vector2(delta.x,delta.z).magnitude);
            }
        }
        // Datum changes during map origin shifts. Higher positions, including
        // the game's own terrain and initial launch animation, are retained.
        SetOffset(level);
        var body=item.rb;var p=body.position;float y=Datum.LocalSeaY+level;
        if(p.y<y){p.y=y;body.position=p;}
        var v=body.linearVelocity;
        if(Time.fixedDeltaTime>0 && v.y<0 && p.y+v.y*Time.fixedDeltaTime<y){
            v.y=(y-p.y)/Time.fixedDeltaTime;body.linearVelocity=v;
        }
    }
    private IEnumerator Play(){while(item){yield return tick;Step();}}
    internal void Step(){
        if(!Active())return;
        var body=item.rb;var v=body.linearVelocity;
        distance+=new Vector2(v.x,v.z).magnitude*Time.fixedDeltaTime;
        if(distance>=Catalog.Range){item.Detonate(v,false,false);item=null;return;}
        float speed=v.magnitude;
        if(speed<.01f){if(item.EngineOn())UpdateWaterline();return;}
        float cap=Mach*LevelInfo.GetSpeedOfSound(0f);
        float next=Mathf.Min(speed,cap);
        if(item.EngineOn()){
            float intro=Mathf.Clamp01(item.timeSinceSpawn/6f);
            next=Mathf.Max(next,cap*intro);
        }
        body.linearVelocity=v*(next/speed);
        if(item.EngineOn())UpdateWaterline();
        // Keep the NO display value consistent after sea-plane clamping.
        if(item.EngineOn() && body.linearVelocity.sqrMagnitude>0f && body.linearVelocity.y==0f && v.y<0f){
            var flat=body.linearVelocity;
            body.linearVelocity=flat*(next/flat.magnitude);
        }
        item.speed=body.linearVelocity.magnitude;
    }
}
}
