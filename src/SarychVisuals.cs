using UnityEngine;

namespace ColdWarNaval {
// A clock-sampled curve for a single visual pivot. Both the outward and the
// return clips use this curve, including snapshots on network copies.
internal sealed class SarychYaw {
    internal const float Rate=70f,Acceleration=130f;
    internal float End {get;private set;}
    private float start,origin,initial,brake,rest,goal,sign,ramp,duration;
    internal float Angle(float now){float unused;return Sample(now,out unused);}
    private float Sample(float now,out float velocity){
        float t=Mathf.Max(0f,now-start);
        if(t<brake){
            velocity=initial*(1f-t/brake);
            return origin+(initial+velocity)*.5f*t;
        }
        t-=brake;
        if(t>=duration){velocity=0f;return goal;}
        float a=sign*Acceleration;
        if(t<ramp){velocity=a*t;return rest+.5f*t*velocity;}
        float left=duration-t;
        if(left<ramp){velocity=a*left;return goal-.5f*left*velocity;}
        velocity=a*ramp;
        return rest+velocity*(t-.5f*ramp);
    }
    internal void Move(float angle,float now){
        if(Mathf.Abs(Mathf.DeltaAngle(goal,angle))<.0001f)return;
        float speed;
        origin=Sample(now,out speed);
        // A superseding network cue must not reverse the velocity instantly.
        start=now;initial=speed;brake=Mathf.Abs(speed)/Acceleration;
        rest=origin+.5f*initial*brake;
        float delta=Mathf.DeltaAngle(rest,angle);
        goal=rest+delta;
        float distance=Mathf.Abs(delta);
        sign=delta<0f?-1f:1f;
        ramp=Mathf.Min(Rate/Acceleration,(float)System.Math.Sqrt(distance/Acceleration));
        duration=ramp>0f?ramp+distance/(Acceleration*ramp):0f;
        End=start+brake+duration;
    }
}

// Local animation clip. All transforms are sampled from the game clock so a
// late snapshot or a low frame rate cannot accumulate a position error.
internal sealed class SarychReload {
    internal static readonly Vector3 Seat=new Vector3(0,-.77f,.35f);
    internal const float End=11.35f;
    internal bool active;
    private Transform[] leaves;
    private readonly Vector3[] shut=new Vector3[2];
    private Quaternion startPitch;
    private bool dirty;
    internal void Bind(Transform[] doors,Transform display){
        leaves=doors;
        if(leaves!=null)for(int i=0;i<2;i++)if(leaves[i])shut[i]=leaves[i].localPosition;
        if(display)display.localPosition=Seat;
    }
    internal void Begin(Transform pitch){
        if(!active)startPitch=pitch.localRotation;
        active=true;
    }
    private static float Ease(float a,float b,float t){
        return Mathf.SmoothStep(0f,1f,Mathf.InverseLerp(a,b,t));
    }
    private void Doors(float fraction){
        if(leaves==null)return;
        for(int i=0;i<2;i++)if(leaves[i])
            leaves[i].localPosition=shut[i]+Vector3.right*((i==0?-.51f:.51f)*fraction);
    }
    internal void Rest(Transform display){
        if(!dirty)return;
        display.localPosition=Seat;
        Doors(0f);dirty=false;
    }
    internal bool Sample(float t,Quaternion restPitch,Transform pitch,Transform display){
        dirty=true;
        float up=Ease(0f,2.4f,t);
        Quaternion upright=restPitch*Quaternion.AngleAxis(-90f,Vector3.right);
        pitch.localRotation=t<2.4f?Quaternion.Slerp(startPitch,upright,up):
            Quaternion.Slerp(upright,restPitch,Ease(9.7f,End,t));
        // Allow even a half-turn to finish before the doors start to move.
        Doors(Ease(3.12f,3.55f,t)-Ease(8.75f,9.6f,t));
        display.localPosition=Seat+Vector3.back*(6f*(1f-Ease(3.6f,8.6f,t)));
        if(t>=End){active=false;Rest(display);}
        return t>=3.6f;
    }
}

// Read-only presentation of the six occupied game slots. Network copies
// receive only the current local art rotation, never a Unit reference or ID.
internal sealed class SarychEyes {
    internal const int Count=2*SarychRoster.PerSide;
    private const int Base=500000,Stride=262144,Idle=720*361;
    private Transform[] heads;
    private readonly Quaternion[] home=new Quaternion[Count],unbake=new Quaternion[Count],pose=new Quaternion[Count];
    private readonly Unit[] contacts=new Unit[Count],present=new Unit[Count];
    private readonly int[] sides=new int[Count],last=new int[Count];
    private readonly float[] heartbeat=new float[Count],expires=new float[Count];
    private float next;
    internal static string Support(int i){
        return "Sarych structure "+(i%3==0?"Foremast":i%3==2?"Hangar":i<3?"Gallery port":"Gallery starboard");
    }
    internal Unit Contact(int i){return contacts[i];}
    private static Quaternion Facing(float yaw,float pitch){
        return Quaternion.AngleAxis(yaw,Vector3.up)*Quaternion.AngleAxis(-pitch,Vector3.right);
    }
    private static void Angles(Vector3 v,out float yaw,out float elevation){
        yaw=Mathf.Atan2(v.x,v.z)*Mathf.Rad2Deg;
        elevation=Mathf.Atan2(v.y,new Vector2(v.x,v.z).magnitude)*Mathf.Rad2Deg;
    }
    internal void Bind(Transform[] faces){
        if(heads!=null || faces==null || faces.Length!=Count)return;
        heads=faces;
        for(int i=0;i<Count;i++){
            last[i]=Idle;
            if(!heads[i])continue;
            home[i]=pose[i]=heads[i].localRotation;
            // Undo the orientation of the green disk baked by sarych_towers.py.
            float y,e;Angles(new Vector3(i<3?-.60f:.60f,.22f,i%3==2?-.765f:.765f),out y,out e);
            unbake[i]=Quaternion.AngleAxis(e,Vector3.right)*Quaternion.AngleAxis(-y,Vector3.up);
        }
    }
    private bool Attached(int i,Ship ship){
        return heads[i] && heads[i].gameObject.activeInHierarchy && heads[i].IsChildOf(ship.transform);
    }
    private void Match(SarychRoster roster,Ship ship){
        for(int i=0;i<Count;i++)present[i]=roster.DisplayContact(i,out sides[i]);
        // Keep the same head on a moving actor even as other slots disappear.
        for(int i=0;i<Count;i++){
            bool keep=false;
            if(contacts[i] && Attached(i,ship))for(int j=0;j<Count;j++)
                if(present[j]==contacts[i] && (sides[j]<0)==(i<3)){
                    keep=true;present[j]=null;break;
                }
            if(!keep)contacts[i]=null;
        }
        for(int j=0;j<Count;j++)if(present[j]){
            int start=sides[j]<0?0:3;
            for(int i=start;i<start+3;i++)if(!contacts[i] && Attached(i,ship)){
                contacts[i]=present[j];break;
            }
        }
    }
    internal void Publish(Ship ship,SarychRoster roster,byte station,float now){
        if(heads==null || now<next)return;
        next=now+.15f;
        Match(roster,ship);
        for(int i=0;i<Count;i++){
            int q=Idle;
            if(contacts[i]){
                float y,e;
                Angles(ship.transform.InverseTransformDirection(contacts[i].transform.position-heads[i].position),out y,out e);
                q=(Mathf.RoundToInt(Mathf.Repeat(y,360)*2f)%720)*361+Mathf.RoundToInt(Mathf.Clamp(e,-90,90)*2f)+180;
            }
            if(q==last[i] && (q==Idle || now<heartbeat[i]))continue;
            last[i]=q;heartbeat[i]=now+3f;
            ship.SingleRemoteFire(station,-Base-i*Stride-q);
        }
    }
    internal static bool IsCue(int cue){
        return cue<=-Base && cue> -Base-Count*Stride && (-Base-cue)%Stride<=Idle;
    }
    internal void Apply(int cue,float now){
        if(heads==null || !IsCue(cue))return;
        int n=-Base-cue,i=n/Stride,q=n%Stride;
        expires[i]=q==Idle?0f:now+4.5f;
        pose[i]=q==Idle?home[i]:home[i]*Facing((q/361)*.5f,(q%361-180)*.5f)*unbake[i];
    }
    internal void Animate(Ship ship,float now){
        if(heads==null)return;
        for(int i=0;i<Count;i++){
            var h=heads[i];
            if(!Attached(i,ship))continue;
            Quaternion goal=home[i];
            if(ship.LocalSim && contacts[i]){
                float y,e;
                Angles(ship.transform.InverseTransformDirection(contacts[i].transform.position-h.position),out y,out e);
                goal=home[i]*Facing(y,e)*unbake[i];
            }else if(!ship.LocalSim && now<expires[i])goal=pose[i];
            h.localRotation=Quaternion.RotateTowards(h.localRotation,goal,90f*Time.deltaTime);
        }
    }
}
}
