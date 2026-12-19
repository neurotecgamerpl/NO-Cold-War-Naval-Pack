using UnityEngine;

namespace ColdWarNaval {
// These objects contain only MeshFilter/MeshRenderer children. The simulation,
// colliders and effect transforms stay on the original prefab, outside this branch.
public sealed class BazaltDisplay:MonoBehaviour {
    public Transform visual,fins;
    public float emergence;
    internal const float StandOff=.18f;
    private Missile actor;
    private LaunchBank bank;
    private Transform anchor;
    private int index;
    private bool finished;
    internal const float Clear=12.4f,Free=18.4f,Stowed=.51f;

    private void ResetPose(){
        if(visual){visual.localPosition=Vector3.zero;visual.localRotation=Quaternion.identity;}
        if(fins)fins.localScale=Vector3.one;
        anchor=null;bank=null;index=-1;
    }
    internal void OnEnable(){
        actor=GetComponent<Missile>();
        ResetPose();
        finished=GameManager.IsHeadless;
    }
    internal void OnDisable(){ResetPose();actor=null;finished=true;}
    private void Release(){ResetPose();finished=true;}

    internal bool Attach(LaunchBank source){
        if(finished || anchor || !source || !source.surface || source.ports==null || !visual || !fins)return false;
        int closest=-1;
        float best=1.44f;
        for(int i=0;i<source.ports.Length;i++){
            var p=source.ports[i];
            if(!p)continue;
            var at=p.InverseTransformPoint(transform.position);
            if(at.z<-.8f || at.z>Clear)continue;
            float score=at.x*at.x+at.y*at.y;
            if(score<best){best=score;closest=i;}
        }
        if(closest<0)return false;
        bank=source;index=closest;anchor=source.ports[index];
        return true;
    }

    internal void LateUpdate(){
        if(finished)return;
        if(!visual || !fins || !actor || actor.disabled){Release();return;}
        if(index<0){
            // Remote spawns can acquire their owner after OnEnable. Editor
            // previews and objects created in open space keep the default pose.
            if(actor.timeSinceSpawn>1f){Release();return;}
            var owner=actor.owner as Ship;
            if(!owner)return;
            if(LiveLoadout.IsSarych(owner)){
                var destroyer=owner.GetComponent<SarychController>();
                if(!destroyer || !Attach(destroyer.bank))return;
            }else{
                if(emergence>0?!LiveLoadout.IsOrlan(owner):!LiveLoadout.IsAtlant(owner)){Release();return;}
                var controller=owner.GetComponent<Cruiser>();
                if(!controller || !Attach(controller.bow))return;
            }
        }
        if(!bank || !anchor || bank.ports==null || index>=bank.ports.Length || bank.ports[index]!=anchor){Release();return;}
        var pos=transform.position;
        var local=anchor.InverseTransformPoint(pos);
        if(local.z>=Free || local.z< -1.5f || local.x*local.x+local.y*local.y>144f){Release();return;}
        // Use the current ship pose even if the ship rolls or the world origin
        // changes. The aft tip clears the rim before widening the silhouette.
        float t=Mathf.Clamp01((local.z-Clear)/(Free-Clear));
        t=t*t*(3f-2f*t);
        // Orlan spawns the actor above the closed deck mesh. Only its render
        // child begins with the nose aligned to the cap underneath the leaf.
        float distance=local.z;
        if(emergence>0){
            float remaining=1f-Mathf.SmoothStep(0f,1f,Mathf.Clamp01(local.z/Clear));
            distance-=emergence*remaining;
        }
        var center=anchor.TransformPoint(new Vector3(0,0,distance));
        visual.position=Vector3.Lerp(center,pos,t);
        visual.rotation=Quaternion.Slerp(anchor.rotation,transform.rotation,t);
        float span=Stowed+(1f-Stowed)*t;
        fins.localScale=new Vector3(span,span,1f);
        if(local.z<Clear)bank.ShowOpen(index,Time.time);
    }
}
}
