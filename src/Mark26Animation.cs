using System;
using HarmonyLib;
using UnityEngine;

namespace ColdWarNaval {
// State for one pair of game display objects. Only NO can consume ammunition.
// Its counter includes the two visible props. Keep this state off the prefab.
internal sealed class Mark26Animation {
    internal const float YawRate=90f, YawAcceleration=180f, PitchRate=50f;
    internal const float Lowest=-10f, Highest=90f, Duration=8f;
    internal const float RaisedPose=8f;
    internal const float DoorTravel=.985f, LiftDistance=5.30f;
    private int count=-1;
    private float start, stepped, angle, pitch, velocity, lastMove=-1f;
    private bool returning,hasPose;
    private Transform rail;
    internal bool Busy { get; private set; }
    internal float Door { get; private set; }
    internal float Lift { get; private set; }
    internal int Mask { get; private set; }

    // Limit angle changes over the Unity physics step. The arithmetic series
    // also reserves room to slow down before the end of the animation.
    internal static float StepYaw(float offset,float seconds,ref float speed){
        if(seconds<=0f)return 0f;
        double step=YawAcceleration*seconds;
        double distance=Math.Abs(offset);
        double n=Math.Max(1d,Math.Ceiling((Math.Sqrt(1d+8d*distance/(step*seconds))-1d)*.5d));
        double bound=distance/(n*seconds)+step*(n-1d)*.5d;
        float desired=(float)(Math.Sign(offset)*Math.Min(bound,YawRate));
        speed=Mathf.Clamp(desired,speed-(float)step,speed+(float)step);
        return speed*seconds;
    }
    internal float Ease(float from,float offset,float now,float dt){
        if(now-lastMove>dt*1.6f || now<lastMove)velocity=0;
        lastMove=now;
        return from+StepYaw(offset,dt,ref velocity);
    }
    private static float S(float a,float b,float t){
        float u=Mathf.Clamp01((t-a)/(b-a));
        return u*u*(3f-2f*u);
    }
    // The animation and the spawn sockets share a Transform. Only a live
    // sample from NO can move it between displays. During an idle tick
    // the stock pivot may go level, but the second prop keeps its pose.
    internal void Track(Turret mount,float nativePitch,float dt){
        if(Busy || !rail || !mount || count<=0 || dt<=0f ||
           float.IsNaN(nativePitch) || float.IsInfinity(nativePitch))return;
        var selected=mount.GetTarget();
        if(!selected || selected.disabled)return;
        // Unity local X is negative when the artwork points up. Work from
        // the absolute game pose so the adjustment never accumulates.
        float desired=Mathf.Clamp(nativePitch,-Highest,-RaisedPose);
        float step=PitchRate*dt;
        pitch=hasPose?Mathf.Clamp(desired,pitch-step,pitch+step):desired;
        hasPose=true;
        rail.localRotation=Quaternion.AngleAxis(pitch,Vector3.right);
    }
    internal void Update(int next,float now,Turret mount,Transform axle,Transform frame=null){
        if(rail!=frame){rail=frame;hasPose=false;}
        if(next!=count){
            // A first snapshot or resupply starts at rest. Replicas can skip
            // the odd update if two consecutive events arrive in one frame.
            bool pair=count>0 && next>0 && (next&1)==0 &&
                      (count-next==1 || count-next==2);
            count=next;
            Busy=pair;
            if(pair){
                start=now;
                stepped=0;
                returning=mount && axle;
                if(returning){
                    angle=Mathf.DeltaAngle(0f,Fields.Get<float>(mount,"traverseAngle"));
                    // Begin the return at the displayed pose, including when
                    // the native pivot was already horizontal on this tick.
                    if(!hasPose)pitch=Fields.Get<float>(mount,"elevationAngle");
                    if(now-lastMove>Time.fixedDeltaTime*1.6f || now<lastMove)velocity=0;
                    // At the +/-180 seam choose the equivalent angle nearest
                    // the end of the current deceleration, avoiding a snap.
                    float stop=angle+velocity*Mathf.Abs(velocity)/(2f*YawAcceleration);
                    if(stop>180f)angle-=360f;
                    else if(stop< -180f)angle+=360f;
                }
            }else returning=false;
        }
        float t=Mathf.Max(0f,now-start);
        if(returning && mount && axle){
            // The game can stop updating an idle Turret, so this part runs
            // from the ship clock even on a headless host. No dependencies
            // on render frequency, target presence or the current camera.
            float until=Mathf.Min(t,3.1f);
            while(stepped<until){
                float dt=Mathf.Min(.02f,until-stepped);
                angle+=StepYaw(-angle,dt,ref velocity);
                pitch=Mathf.Max(-Highest,pitch-PitchRate*dt);
                stepped+=dt;
            }
            if(Mathf.Abs(angle)<.0001f && Mathf.Abs(velocity)<.001f && pitch<=-Highest){
                angle=velocity=0f;
                pitch=-Highest;
                returning=false;
            }
            Fields.Set(mount,"traverseAngle",angle);
            Fields.Set(mount,"elevationAngle",pitch);
            mount.transform.localRotation=Quaternion.AngleAxis(angle,Vector3.up);
            axle.localRotation=Quaternion.AngleAxis(pitch,Vector3.right);
            if(rail){
                rail.localRotation=axle.localRotation;
                hasPose=true;
            }
        }
        if(Busy && t>=Duration)Busy=false;
        Door=Busy?S(3.10f,3.85f,t)*(1f-S(7.15f,7.95f,t)):0f;
        Lift=Busy?S(3.90f,7.10f,t):1f;
        Mask=Busy && t<3.90f?0:Ticonderoga.VisibleMask(count);
    }
}

// Apply the rail pose inside the game's physics tick, before it creates
// the next object. Leave NO's native pitch and return value untouched.
[HarmonyPatch(typeof(Turret),"AimTurret",new Type[]{typeof(WeaponStation)})]
internal static class Mark26Pose {
    internal struct State {
        internal Mark26Animation animation;
        internal float previous;
    }
    internal static bool Prefix(Turret __instance,float ___traverseAngle,out State __state){
        __state=default(State);
        var owner=__instance.GetAttachedUnit();
        if(!LiveLoadout.IsTico(owner))return true;
        var controller=owner.GetComponent<Ticonderoga>();
        if(!controller)return true;
        int i=controller.PairOf(__instance);
        if(i<0)return true;
        var animation=controller.Sync(i);
        if(animation.Busy)return false;
        __state.previous=___traverseAngle;
        __state.animation=animation;
        return true;
    }
    internal static void Postfix(Turret __instance,State __state,bool __runOriginal,
                                 ref float ___traverseAngle,float ___traverseError,float ___elevationAngle){
        var anim=__state.animation;
        if(!__runOriginal || anim==null || float.IsNaN(___traverseError) || float.IsInfinity(___traverseError))return;
        anim.Track(__instance,___elevationAngle,Time.fixedDeltaTime);
        // Don't move if the engine returned early without an animation request.
        if(___traverseAngle==__state.previous && ___traverseError!=0f)return;
        float eased=anim.Ease(__state.previous,___traverseError,Time.time,Time.fixedDeltaTime);
        ___traverseAngle=eased;
        __instance.transform.localRotation=Quaternion.AngleAxis(eased,Vector3.up);
    }
}
}
