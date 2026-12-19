using UnityEngine;

namespace ColdWarNaval {
public sealed class StockDisplayMask:MonoBehaviour {
    public Renderer[] stock;
    private void OnEnable(){Apply();}
    internal void Apply(){
        if(stock==null)return;
        // Mesh references are serialized to the template. forceRenderingOff also
        // needs to be set on each instance, because an LOD can enable a renderer.
        foreach(var renderer in stock){
            if(!renderer)continue;
            var skinned=renderer as SkinnedMeshRenderer;
            if(skinned)skinned.sharedMesh=null;
            else{
                var filter=renderer.GetComponent<MeshFilter>();
                if(filter)filter.sharedMesh=null;
            }
            renderer.enabled=false;
            renderer.forceRenderingOff=true;
        }
    }
}
}
