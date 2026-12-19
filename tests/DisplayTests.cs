using System;
using UnityEngine;
using ColdWarNaval;

internal static class DisplayTests {
    private static void Equal(float a,float b,string reason){
        if(float.IsNaN(a) || Math.Abs(a-b)>.0001f)throw new Exception(reason+" ("+a+" vs "+b+")");
    }
    private static void Equal(Vector3 a,Vector3 b,string reason){
        Equal((a-b).sqrMagnitude,0,reason);
    }
    internal static void Run(){
        var ship=new Ship();
        ship.definition.jsonKey=Catalog.Atlant;
        var controller=ship.gameObject.AddComponent<Cruiser>();
        var port=new Transform{position=new Vector3(4,1,1)};
        var dummy=new Transform{position=new Vector3(1,1,1)};
        var bank=controller.bow=new LaunchBank{surface=true,ports=new[]{dummy,port}};
        var actor=new Missile{owner=ship};
        actor.gameObject.children.Add(actor);
        var pose=actor.gameObject.AddComponent<BazaltDisplay>();
        pose.transform=actor.transform;
        pose.visual=new Transform();
        pose.fins=new Transform();
        actor.transform.rotation=Quaternion.AngleAxis(30,Vector3.right);
        actor.transform.position=port.position;
        pose.OnEnable();
        if(!pose.Attach(bank))throw new Exception("display was not matched to the local tube");
        for(int i=0;i<184;i++){
            // Translated anchor, increasing lateral offset at the original transform.
            float d=i/10f;
            port.position=new Vector3(4f+d,.125f*d,0);
            var expected=port.position+new Vector3(0,0,d);
            actor.transform.position=expected+new Vector3(.075f*d,-.22f*d,0);
            var before=actor.transform.position;
            pose.LateUpdate();
            Equal(actor.transform.position,before,"simulation root changed");
            Equal(actor.transform.rotation.angle,30,"simulated rotation changed");
            if(i<=124){
                Equal(pose.visual.position,expected,"body left the centre");
                Equal(pose.visual.rotation.angle,0,"display orientation");
                Equal(pose.fins.localScale,new Vector3(.51f,.51f,1),"inside silhouette");
            }
            if(i==154){
                Equal(pose.visual.position,Vector3.Lerp(expected,before,.5f),"smooth return");
                Equal(pose.fins.localScale.x,.755f,"partial width");
            }
        }
        actor.transform.position=port.position+Vector3.forward*18.6f;
        pose.LateUpdate();
        Equal(pose.fins.localScale,Vector3.one,"full silhouette after exit");
        Equal(pose.visual.localPosition,Vector3.zero,"local pose left over");
        Equal(pose.visual.localRotation.angle,0,"local rotation left over");
        pose.OnDisable();
        actor.owner=null;
        actor.transform.position=port.position;
        pose.OnEnable();pose.LateUpdate();
        Equal(pose.fins.localScale,Vector3.one,"unowned editor object");
        actor.owner=ship;pose.LateUpdate();
        Equal(pose.fins.localScale.x,.51f,"remote owner assigned late");
        bank.ports[1]=null;pose.LateUpdate();
        Equal(pose.fins.localScale,Vector3.one,"deleted anchor");
        pose.OnDisable();pose.OnEnable();
        actor.transform.position=new Vector3(500,3,200);
        pose.LateUpdate();
        Equal(pose.fins.localScale,Vector3.one,"distant spawn");
        pose.OnDisable();pose.OnEnable();actor.transform.position=dummy.position;
        controller.Spawned(actor,null);pose.LateUpdate();
        Equal(pose.fins.localScale.x,.51f,"spawn hook");
        pose.OnDisable();
        Equal(pose.fins.localScale,Vector3.one,"pool reset");
        Console.WriteLine("PASS: P-500 render pose over 184 samples, translated anchor, remote owner, pooling, detach and independent root.");
    }
}
