using System;
using System.IO;
using UnityEngine;

namespace ColdWarNaval {
// Embedded clips are mono PCM16. Read the duration on dedicated servers too.
internal sealed class NavalClip {
    readonly string file;
    readonly float audibleDistance;
    int frames, frequency;
    AudioClip clip;
    internal NavalClip(string file,float audibleDistance=0){this.file=file;this.audibleDistance=audibleDistance;}
    internal AudioClip Clip {get {if(GameManager.IsHeadless)return null;Load(true);return clip;}}
    internal float Duration {get {Load(false);return (float)frames/frequency;}}
    void Load(bool render){
        if(frames>0 && (!render || clip))return;
        using(var reader=new BinaryReader(typeof(NavalClip).Assembly.GetManifestResourceStream(file))){
            reader.BaseStream.Position=22;
            if(reader.ReadInt16()!=1)throw new InvalidDataException(file);
            frequency=reader.ReadInt32();
            reader.BaseStream.Position=34;
            if(reader.ReadInt16()!=16 || new string(reader.ReadChars(4))!="data")throw new InvalidDataException(file);
            frames=reader.ReadInt32()/2;
            if(!render)return;
            var samples=new float[frames];
            for(int i=0;i<frames;i++)samples[i]=reader.ReadInt16()/32768f;
            clip=AudioClip.Create(file,frames,1,frequency,false);
            clip.SetData(samples,0);
        }
    }
    internal void Play(Transform at){
        if(!at || GameManager.IsHeadless)return;
        Load(true);
        var sound=at.GetComponent<NavalSound>();
        if(!sound)sound=at.gameObject.AddComponent<NavalSound>();
        sound.Play(clip,audibleDistance);
    }
}
internal static class NavalAudio {
    internal static readonly NavalClip Heavy=new NavalClip("ak130.wav"), BurstStart=new NavalClip("ak630-start.wav"),
        BurstLoop=new NavalClip("ak630-loop.wav"), BurstEnd=new NavalClip("ak630-end.wav");
    internal static readonly NavalClip PhalanxStart=new NavalClip("phalanx-start.wav"), PhalanxLoop=new NavalClip("phalanx-loop.wav"),
        PhalanxEnd=new NavalClip("phalanx-end.wav");
    internal static readonly NavalClip Hatch=new NavalClip("p500-hatch.wav",750f), Fort=new NavalClip("fort-launch.wav",1000f);
}
public sealed class NavalSound:MonoBehaviour {
    AudioSource source;
    internal void Play(AudioClip clip,float distance){
        if(!source){
            source=gameObject.AddComponent<AudioSource>();source.playOnAwake=false;
            source.spatialBlend=1;source.dopplerLevel=0;source.minDistance=18;source.rolloffMode=AudioRolloffMode.Linear;
        }
        source.maxDistance=distance;source.pitch=Time.timeScale;source.PlayOneShot(clip);
    }
    void Update(){if(source)source.pitch=Time.timeScale;}
}
}
