using System;
using System.Collections.Generic;
using UnityEngine;

namespace ColdWarNaval {
// These are the five target-size tiers used by the game mod.
internal sealed class SurfaceSalvos {
    sealed class Wave {
        public int sent;
        public float last;
        public readonly List<Missile> live=new List<Missile>();
    }
    readonly Dictionary<Unit,Wave> waves=new Dictionary<Unit,Wave>();
    readonly List<Unit> expired=new List<Unit>();
    internal static int Size(Unit target){
        var def=target.definition as ShipDefinition;
        if(!def)return 1;
        switch(def.shipType){
            case ShipType.FFL:return 2;
            case ShipType.FFG:return 4;
            case ShipType.LFD:case ShipType.DDG:return 6;
            case ShipType.CV:case ShipType.LHA:return 8;
            default:return 1;
        }
    }
    internal int Remaining(Unit target){
        Wave wave;return Math.Max(0,Size(target)-(waves.TryGetValue(target,out wave)?wave.sent:0));
    }
    internal bool Available(Unit target){return Remaining(target)>0;}
    internal void Add(Unit target,Missile missile){
        Wave wave;
        if(!waves.TryGetValue(target,out wave))waves.Add(target,wave=new Wave());
        if(wave.live.Contains(missile))return;
        wave.sent++;wave.last=Time.time;wave.live.Add(missile);
    }
    internal void Prune(float now,Predicate<Unit> hostile){
        expired.Clear();
        foreach(var pair in waves){
            var wave=pair.Value;
            wave.live.RemoveAll(m=>!m || m.disabled || !m.gameObject.activeInHierarchy);
            if(!hostile(pair.Key) || (wave.live.Count==0 && now-wave.last>=25f))expired.Add(pair.Key);
        }
        foreach(var target in expired)waves.Remove(target);
    }
}
}
