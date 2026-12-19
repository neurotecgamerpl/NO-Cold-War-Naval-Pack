using System;
using System.Collections;
using System.Reflection;
using ColdWarNaval;
using UnityEngine;

internal static class TicoWaterlineTests {
    private static void Check(bool ok,string message){
        if(!ok)throw new Exception("CG-47 map floor: "+message);
    }
    private static Missile Item(){
        var m=new Missile{timeSinceSpawn=1f};
        m.definition.jsonKey=Catalog.Harpoon;
        m.rb.position=new Vector3(20,1,-9);
        m.rb.linearVelocity=new Vector3(5,-2,7);
        m.transform.position=new Vector3(0,800,0); // Deliberately stale render transform.
        return m;
    }
    private static void Unchanged(Missile m,string reason){
        Vector3 p=m.rb.position,v=m.rb.linearVelocity;
        GamePace.Waterline(m);
        Check((m.rb.position-p).sqrMagnitude==0f && (m.rb.linearVelocity-v).sqrMagnitude==0f,reason);
    }
    private static void CheckSteps(){
        var m=Item();
        foreach(float dt in new[]{.01f,.02f,1f/30f,.05f}){
            Time.fixedDeltaTime=dt;
            foreach(float sea in new[]{0f,241.5f,-73.25f}){
                Datum.LocalSeaY=sea;
                float bottom=sea+3f;
                m.rb.position=new Vector3(20,bottom+.125f,-9);
                m.rb.linearVelocity=new Vector3(5,-1,7);
                Unchanged(m,"normal frame above plane");
                for(int n=0;n<50;n++){
                    m.rb.linearVelocity=new Vector3(5,-20,7);
                    GamePace.Waterline(m);
                    Check(m.rb.position.x==20 && m.rb.position.z==-9 &&
                          m.rb.linearVelocity.x==5 && m.rb.linearVelocity.z==7,"X/Z changed");
                    float y=m.rb.position.y+m.rb.linearVelocity.y*dt;
                    Check(Math.Abs(y-bottom)<.0001f,"crossing or drift");
                    m.rb.position=new Vector3(20,y,-9);
                }
                m.rb.linearVelocity=Vector3.up;
                Unchanged(m,"upward motion");
                m.rb.position=new Vector3(20,sea-1,-9);
                GamePace.Waterline(m);
                Check(m.rb.position.y==bottom && m.rb.linearVelocity.y==1f,"recovery without suppressing upward movement");
                Check(m.transform.position.y==800,"render transform overwritten");
            }
        }
    }
    private static void CheckIsolation(){
        Datum.LocalSeaY=0f;
        Time.fixedDeltaTime=.02f;
        GamePace.Waterline(null);
        var missing=Item();missing.rb=null;GamePace.Waterline(missing);
        foreach(string key in new[]{Catalog.Standard,Catalog.TomB,Catalog.TomC,Catalog.Bazalt,"stock"}){
            var other=Item();other.definition.jsonKey=key;Unchanged(other,"unrelated "+key);
        }
        var m=Item();
        m.disabled=true;Unchanged(m,"disabled");
        m.disabled=false;m.LocalSim=false;Unchanged(m,"remote");
        m.LocalSim=true;m.rb.isKinematic=true;Unchanged(m,"kinematic");
        m.rb.isKinematic=false;m.timeSinceSpawn=0;Unchanged(m,"spawn frame");
        m.timeSinceSpawn=1;m.engineOn=false;Unchanged(m,"inactive");
        m.engineOn=true;m.definition=null;Unchanged(m,"unbound definition");
    }
    private static void CheckPool(){
        var m=Item();
        m.gameObject.children.Add(m);
        var pace=m.gameObject.AddComponent<GamePace>();
        var flags=BindingFlags.Instance|BindingFlags.NonPublic;
        Func<string,object> call=name=>typeof(GamePace).GetMethod(name,flags).Invoke(pace,null);
        call("OnEnable");
        call("FixedUpdate");
        Check(m.rb.position.y==3 && m.rb.linearVelocity.y==0,"physics callback");
        // The mock StartCoroutine is a no-op. Advance the actual iterator here.
        var play=(IEnumerator)call("Play");
        Check(play.MoveNext() && play.Current is WaitForFixedUpdate,"fixed update yield");
        m.rb.position=Vector3.zero;
        Check(play.MoveNext() && m.rb.position.y==3,"post-physics correction");
        call("OnDisable");
        m.rb.position=Vector3.zero;
        call("FixedUpdate");
        Check(m.rb.position.y==0 && !play.MoveNext(),"cached body released");
        Datum.LocalSeaY=10f;
        call("OnEnable");
        call("FixedUpdate");
        Check(m.rb.position.y==13,"pooled instance rebinds in the new map");
        call("OnDisable");
    }
    internal static void Run(){
        float sea=Datum.LocalSeaY,dt=Time.fixedDeltaTime;
        try{
            CheckSteps();
            CheckIsolation();
            CheckPool();
        }finally{
            Datum.LocalSeaY=sea;
            Time.fixedDeltaTime=dt;
        }
        Console.WriteLine("PASS: CG-47 Unity sea plane, 600 mock physics steps, floating origin, replicas, pooling and both callbacks.");
    }
}
