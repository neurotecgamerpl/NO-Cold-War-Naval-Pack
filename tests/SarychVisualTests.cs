using System;
using System.Linq;
using UnityEngine;
using ColdWarNaval;

partial class Run {
    static void CheckSarychYaw(){
        const float dt=.025f;
        var client=New956(false);
        var arm=client.rails[0];var other=client.rails[1];
        float previous=0f,rate=0f,maximum=0f;
        Time.time=0;client.Remote(1,-SarychRail.PoseCode-180*91-12);
        for(int i=1;i<=280;i++){
            float now=i*dt;Time.time=now;
            if(i==140)client.Remote(1,-SarychRail.ReloadCode-23*128-120);
            arm.Animate(now);other.Animate(now);
            float angle=arm.yaw.localRotation.angle;
            float velocity=(angle-previous)/dt;
            maximum=Mathf.Max(maximum,Mathf.Abs(velocity));
            Check(Mathf.Abs(velocity)<=70.01f,"956 yaw speed bound");
            Check(Mathf.Abs(velocity-rate)/dt<=130.2f,"956 yaw acceleration bound");
            if(i==126)Check(Mathf.Abs(Mathf.Abs(angle)-180f)<.001f,"956 half-turn");
            if(i>=265)Check(Mathf.Abs(Mathf.DeltaAngle(angle,0))<.001f,"956 return during reload");
            Check(other.yaw.localRotation.angle==0f,"956 idle opposite arm");
            previous=angle;rate=velocity;
        }
        Check(maximum>=69.99f,"956 reaches cruise speed");
        var clip=new SarychYaw();
        clip.Move(359,0);
        Check(clip.End<.18f && Mathf.Abs(clip.Angle(.2f)+1)<.001f,"956 shortest wrap and short turn");
        clip.Move(120,.2f);
        var before=clip.Angle(.6f);
        clip.Move(-60,.6f);
        Check(clip.Angle(.6f)==before && clip.Angle(.625f)>before && Mathf.Abs(clip.Angle(5)+60)<.001f,"956 smooth reversal");
        Console.WriteLine("PASS: 956 yaw on both travel and return, 70 deg/s, 130 deg/s^2, angle wrap, interrupted pose and independent arms.");
    }
    static void TestSarychVisuals(){
        CheckSarychYaw();
        Time.time=0;
        var remote=New956(false);
        var a=remote.rails[0];var b=remote.rails[1];
        var seat=SarychReload.Seat;
        int full=-SarychRail.ReloadCode-23*128;
        remote.Remote(1,full-120);
        a.Animate(2.4f);
        Check(!a.display.gameObject.activeSelf && a.pitch.localRotation.angle==-90 && a.doors[0].localPosition.x==0,"956 upright before opening");
        a.Animate(3.55f);
        Check(!a.display.gameObject.activeSelf && a.doors[0].localPosition.x==-.51f && a.doors[1].localPosition.x==.51f,"956 opened pair");
        a.Animate(6.1f);
        Check(a.display.gameObject.activeSelf && Math.Abs(a.display.localPosition.z-seat.z+3)<.001f,"956 midway upward");
        Check(b.display.gameObject.activeSelf && b.doors[1].localPosition.x==0,"956 other doors stationary");
        Time.time=6.1f;remote.Remote(2,full-59);b.Animate(6.1f);
        Check((a.display.localPosition-b.display.localPosition).sqrMagnitude<.00001f && b.pitch.localRotation.angle==-90,"956 late join during lift");
        for(int i=0;i<30;i++){
            remote.Remote(1,full-59);a.Animate(6.1f);
            Check((a.display.localPosition-b.display.localPosition).sqrMagnitude<.00001f && a.doors[0].localPosition.x==-.51f,"956 no drift");
        }
        remote.Remote(2,-SarychRail.ReloadCode);b.Animate(6.2f);
        Check(!b.display.gameObject.activeSelf && b.doors[0].localPosition.x==0,"956 no empty clip");
        a.Animate(8.7f);
        Check(a.doors[1].localPosition.x==.51f && (a.display.localPosition-seat).sqrMagnitude==0,"956 seated above open leaves");
        a.Animate(9.65f);
        Check(a.pitch.localRotation.angle==-90 && a.doors[1].localPosition.x==0,"956 shut before lowering");
        a.Animate(11.4f);
        Check(a.pitch.localRotation.angle==0 && a.display.gameObject.activeSelf && !a.Free(11.4f) && a.readyAt==12,"956 lowered without changing clock");
        Console.WriteLine("PASS: 956 animated arms, four separate leaves, upward travel, repeated snapshots, mid-clip join and empty magazine reset.");
        Time.time=0;
        var host=New956();var s=host.ship;
        var e=host.eyes;var roster=host.roster;var enemy=new FactionHQ();
        var targets=Enumerable.Range(0,6).Select(i=>Sample956(i+101,i<3?-1:1,enemy)).ToArray();
        var actors=targets.Select(t=>new Missile{owner=s,targetID=t.persistentID}).ToArray();
        Check(roster.Reserve(s,targets[0],host.rails[0]),"956 reserve visual");
        e.Publish(s,roster,1,0);Check(e.Contact(0)==null && s.cues.Count==0,"956 no pending display");
        roster.Finish(s,host.rails[0],false,0);
        foreach(int i in new[]{3,0,4,1,5,2}){
            targets[i].transform.position+=Vector3.up*(i*50);
            roster.Confirm(s,targets[i],actors[i]);
        }
        e.Publish(s,roster,1,.2f);e.Animate(s,.2f);
        Check(s.cues.Count==6 && s.cues.All(SarychEyes.IsCue),"956 six visual events");
        Time.time=.2f;
        foreach(int cue in s.cues)remote.Remote(1,cue);
        remote.eyes.Animate(remote.ship,.2f);
        for(int i=0;i<6;i++){
            Check(e.Contact(i)==targets[i],"956 stable side and slot "+i);
            Check(Math.Abs(host.faces[i].localRotation.angle)>.1f,"956 motion "+i);
            Check(Math.Abs(Mathf.DeltaAngle(host.faces[i].localRotation.angle,remote.faces[i].localRotation.angle))<.55f,"956 rendered rotation "+i);
        }
        e.Publish(s,roster,1,.5f);Check(s.cues.Count==6,"956 quiet stationary views");
        float old=host.faces[1].localRotation.angle;
        targets[1].transform.position+=Vector3.up*2500;
        e.Animate(s,.55f);Check(Math.Abs(host.faces[1].localRotation.angle-old)>1f,"956 follows moving actor");
        actors[0].disabled=true;roster.Prune(s,1);e.Publish(s,roster,1,1);e.Animate(s,1);
        Check(e.Contact(0)==null && e.Contact(1)==targets[1] && host.faces[0].localRotation.angle==0,"956 cleared slot only");
        Time.time=1;foreach(int cue in s.cues.Skip(6))remote.Remote(1,cue);
        remote.eyes.Animate(remote.ship,1);
        Check(remote.faces[0].localRotation.angle==0 && remote.faces[1].localRotation.angle!=0,"956 remote clear");
        int count=s.cues.Count;e.Publish(s,roster,1,4.2f);
        Check(s.cues.Count==count+5,"956 refresh occupied faces only");
        remote.eyes.Animate(remote.ship,6);
        Check(remote.faces.All(f=>f.localRotation.angle==0) && remote.ship.cues.Count==0,"956 stale orientation expires");
        Check(!SarychEyes.IsCue(-499999) && !SarychEyes.IsCue(-500000-720*361-1) &&
              !SarychEyes.IsCue(-500000-6*262144) && !SarychEyes.IsCue(int.MinValue),"956 face packet bounds");
        Console.WriteLine("PASS: 956 six distinct face animations, moving subjects, stable sides, idle return, client poses, timeouts and event bounds.");
    }
}
