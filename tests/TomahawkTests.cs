using System;
using UnityEngine;
using ColdWarNaval;

internal static class TomahawkTests {
    private static void Check(bool state,string note){
        if(!state)throw new Exception("CG-52 native prefab "+note);
    }
    private static bool Same(Vector3 a,Vector3 b){return (a-b).sqrMagnitude<1e-8f;}
    internal static void Run(){
        var saved=Time.fixedDeltaTime;
        Time.fixedDeltaTime=.02f;
        foreach(string key in new[]{Catalog.TomB,Catalog.TomC}){
            foreach(bool single in new[]{false,true}){
                var actor=new Missile{boosterIsAttached=!single};
                actor.definition.jsonKey=key;
                actor.gameObject.children.Add(actor);
                var booster=single?null:actor.gameObject.AddComponent<VLSBooster>();
                var fx=new object[2];
                var intro=new MockMotor{burnTime=2f,delayTimer=.3f,topSpeed=210,particleSystems=fx,fuelMass=4,activated=true};
                var card=new MockMotor{burnTime=40f,delayTimer=2f,topSpeed=340,fuelMass=10};
                var source=single?new[]{card}:new[]{intro,card,null};
                actor.motors=source;
                TomahawkPlayback.CopyPreset(actor,255f);
                Check(!ReferenceEquals(source,actor.motors) && source.Length==actor.motors.Length,"preserved preset length");
                if(!single){
                    Check(!booster.destroyed && actor.boosterIsAttached && actor.GetComponent<VLSBooster>()==booster,"original component retained");
                    var first=actor.motors[0];
                    Check(first!=intro && first.burnTime==intro.burnTime && first.topSpeed==intro.topSpeed &&
                          first.delayTimer==intro.delayTimer && first.activated==intro.activated && first.particleSystems==fx,"startup data intact");
                    Check(actor.motors[2]==null,"spare slot unchanged");
                }
                var last=actor.motors[single?0:1];
                Check(last!=card && last.burnTime==2100f && last.topSpeed==255f &&
                    card.topSpeed==340f && card.burnTime==40f && last.delayTimer==card.delayTimer,"clone and preset isolation");
                var playback=actor.gameObject.AddComponent<TomahawkPlayback>();
                var display=actor.gameObject.AddComponent<TomahawkWings>();
                display.port=new Transform();display.starboard=new Transform();display.showAfter=.5f;
                actor.transform.localRotation=Quaternion.AngleAxis(27f,Vector3.up);
                playback.OnEnable();display.OnEnable();
                Check(display.port.localRotation.angle==-86 && display.starboard.localRotation.angle==86,"closed preview");
                for(int step=0;step<150;step++){
                    actor.timeSinceSpawn=step*.02f;
                    Vector3 incoming=new Vector3(step*.2f,100f-step*.5f,step*.3f);
                    actor.rb.linearVelocity=incoming;
                    actor.speed=11;
                    playback.Step();display.LateUpdate();
                    Check(Same(actor.rb.linearVelocity,incoming) && actor.speed==11,"native state left intact");
                    Check(actor.transform.localRotation.angle==27f,"no actor transform change");
                    if(step==38)Check(display.port.localRotation.angle<0 && display.port.localRotation.angle>-86,"wing transition");
                }
                Check(display.port.localRotation.angle==0 && display.starboard.localRotation.angle==0,"open preview");
                Vector3 over=new Vector3(300f,0f,400f);
                actor.rb.linearVelocity=over;
                actor.boosterIsAttached=true;
                playback.Step();Check(Same(actor.rb.linearVelocity,over),"no early override");
                actor.boosterIsAttached=false;actor.LocalSim=false;
                playback.Step();Check(Same(actor.rb.linearVelocity,over),"client keeps native motion");
                actor.LocalSim=true;actor.rb.isKinematic=true;
                playback.Step();Check(Same(actor.rb.linearVelocity,over),"kinematic replica");
                actor.rb.isKinematic=false;
                playback.Step();
                Check(Math.Abs(actor.rb.linearVelocity.magnitude-255)<.001f && actor.speed==255,"card limit");
                Check(Vector3.Cross(actor.rb.linearVelocity,over).magnitude<.01f,"no direction override");
                playback.OnDisable();display.OnDisable();
                playback.OnEnable();display.OnEnable();
                Check(display.port.localRotation.angle==-86,"pool reset");
                Time.fixedDeltaTime=1f;
                actor.rb.linearVelocity=new Vector3(200,0,0);
                for(int step=0;step<2299;step++)playback.Step();
                Check(actor.removed==0,"map counter before end");
                playback.Step();playback.Step();
                Check(actor.removed==1,"map counter at end");
                playback.OnDisable();display.OnDisable();
                Time.fixedDeltaTime=.02f;
            }
        }
        Time.fixedDeltaTime=saved;
        Console.WriteLine("PASS: RGM-109B/C native prefab retention, stock lifecycle, 600 untouched game frames, replicas, map limit, wing pivots and pooling.");
    }
}
