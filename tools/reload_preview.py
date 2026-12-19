"""Render a short, silent preview from the game's LOD0 art.
Requires Python 3, numpy, Pillow, moderngl, a desktop GL 3.3 EGL context and ffmpeg.
From the source folder on Linux, use the CWSP art directly:

WIDTH=1920 FPS=24 MSAA=4 python3 tools/reload_preview.py ../sam/assets/buk-shapes.bin.gz Sarych_9M38.mp4

For individual JPEG review frames use an output prefix and times in seconds:
python3 tools/reload_preview.py ../sam/assets/buk-shapes.bin.gz shot 0 3.5 8.6 12

The camera, ocean and lighting are part of this standalone render. The clip
samples the presentation poses of the two game assets, without a Unity runtime.
"""
from pathlib import Path
import io, gzip, struct, os, sys, time, subprocess
import numpy as np
from PIL import Image
import moderngl as gl
from math import cos,sin,pi
assets=Path(__file__).resolve().parents[1]/'assets'

def ship():
    parts={}
    mats={}
    with gzip.open(assets/'sarych.mesh.gz','rb') as f:
        def n():
            return struct.unpack('<I', f.read(4))[0]
        def txt():
            return f.read(n()).decode('utf8')
        assert f.read(4)==b'TC01'
        for _ in range(n()):
            key,name,mask=n(),txt(),f.read(1)[0]
            if key!=101:
                mats[key]=assets/name
        for _ in range(n()):
            name=txt()
            pivot=np.array(struct.unpack('<3f', f.read(12)))[[0,2,1]]
            batches=[]
            for _ in range(n()):
                key,count=n(),n()
                rows=np.frombuffer(f.read(count*96),'<f4').reshape(-1,8)
                if key!=101 and count and not name.startswith('Plate collider '):
                    batches.append((mats[key],rows))
            if batches: parts[name]=(pivot,batches)
    return parts

def display(path):
    with gzip.open(path,'rb') as f:
        def read(fmt):
            st=struct.Struct('<'+fmt)
            return st.unpack(f.read(st.size))
        def txt():
            return f.read(read('B')[0]).decode('ascii')
        assert read('III')==(0x4D353753,4,6)
        f.read(48)
        mats=[]
        for _ in range(read('B')[0]):
            name=txt()
            gloss,length=read('fi')
            mats.append(io.BytesIO(f.read(length)))
        for _ in range(6):
            key=txt()
            pivot=read('3f')
            batches=[]
            for _ in range(read('i')[0]):
                index,nv,ni=read('iii')
                if key!='Buk_Round':
                    f.read(nv*32+ni*4)
                    continue
                vertices=np.frombuffer(f.read(nv*32),'<f4').reshape(nv,8)
                indices=np.frombuffer(f.read(ni*4),'<i4')
                batches.append((mats[index],vertices[indices]))
            if batches: return np.zeros(3),batches
    raise ValueError('Missing display art')

vertex='''#version 330
uniform mat4 M,VP,L;
in vec3 pos,norm;
in vec2 uv;
out vec3 P,N,S;
out vec2 T;
void main(){
    vec4 p=M*vec4(pos,1);
    P=p.xyz; N=mat3(M)*norm;
    T=uv; S=(L*p).xyz*.5+.5;
    gl_Position=VP*p;
}'''
fragment='''#version 330
uniform sampler2D col;
uniform sampler2DShadow sha;
uniform vec3 sun,eye;
in vec3 P,N,S;
in vec2 T;
out vec4 outval;
void main(){
    vec4 c=texture(col,T);
    if(c.a<.32) discard;
    vec3 n=normalize(N);
    vec3 v=normalize(eye-P);
    if(dot(n,v)<0.)n=-n;
    float d=max(0.,dot(n,sun));
    vec3 s=S-vec3(0,0,.00027+.00032*(1.-d));
    float l=0.;
    if (min(s.x,s.y)<0. || max(s.x,s.y)>1.) l=1.;
    else {
        for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++)
            l+=texture(sha,s+vec3(i,j,0)*.00057);
        l/=9.;
    }
    vec3 skylight=mix(vec3(.32,.23,.18),vec3(.58,.73,.96),.5+.5*n.z);
    vec3 rim=vec3(.07,.10,.135)*pow(1.-max(0.,dot(n,v)),3.);
    vec3 key=vec3(1.,.876,.69)*l;
    float spec=pow(max(0.,dot(n,normalize(sun+v))),56.);
    vec3 rgb=pow(c.rgb,vec3(2.2))*(skylight*1.03+key*d*1.32)+key*spec*.123+rim*.45;
    rgb*=1.-.2*max(0.,min(1.,-P.z*.65));
    // Occlude indirect skylight inside the recessed display well.
    float inside=(1.-smoothstep(1.13,1.34,length(P.xy)))*(1.-smoothstep(-.28,.45,P.z));
    rgb*=1.-.936*inside;
    rgb=mix(rgb,vec3(.59,.72,.86),smoothstep(8.,56.,length(P))*.42);
    rgb=mix(rgb,1.-exp(-rgb*1.57),smoothstep(.2,1.3,rgb));
    outval=vec4(pow(rgb,vec3(1./2.2)),1.);
}'''
vs_depth='''#version 330
uniform mat4 M,L; in vec3 pos;
void main(){gl_Position=L*M*vec4(pos,1);}
'''
fs_depth='''#version 330
void main(){}
'''
vs_full='''#version 330
out vec2 uv;
void main(){
    uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(uv*2.-1.,1.,1.);
}'''
fs_sea='''#version 330
uniform vec3 eye;
uniform mat3 ray;
uniform float time;
uniform sampler2D waves;
in vec2 uv;
out vec4 color;
void main(){
    vec3 v=normalize(ray*vec3(uv*2.-1.,1.));
    vec3 mist=vec3(.83,.88,.92);
    vec3 rgb;
    if(v.z<0.){
        vec2 p=eye.xy-v.xy*(eye.z+10.77)/v.z;
        vec2 a=p*vec2(.064,.12);
        float b=texture(waves,a+vec2(.004,.023)*time).x;
        float c=texture(waves,a*.52+vec2(-.02,.011)*time).x;
        float d=texture(waves,a*.127+vec2(.007,-.004)*time).x;
        float e=texture(waves,a*vec2(.31,1.25)+vec2(.008,-.019)*time).x;
        float value=.29*b+.25*c+.29*d+.17*e;
        rgb=mix(vec3(.043,.195,.267),vec3(.263,.498,.62),value);
        rgb+=.21*smoothstep(.605,.85,value);
        rgb+=.52*smoothstep(.746,.93,value);
        rgb=mix(rgb,mist,pow(max(0.,1.+v.z),5.));
    } else {
        rgb=mix(mist,vec3(.33,.63,.94),smoothstep(0.,.48,v.z));
        vec2 st=v.xy/(.015+v.z)*.0016;
        float cloud=texture(waves,st).x*.48+.26*texture(waves,st*3.).x+.26*texture(waves,st*6.8).x;
        rgb=mix(rgb,vec3(1.,.992,.975),smoothstep(.38,.81,cloud)*.48*smoothstep(.042,.23,v.z));
    }
    color=vec4(rgb,1.);
}'''
fs_post='''#version 330
uniform sampler2D col,z;
in vec2 uv;
out vec4 color;
float depth(vec2 p){return 1./(1.-texture(z,p).x*(1.-1./120.));}
void main(){
    vec3 c=texture(col,uv).rgb;
    float d=depth(uv);
    float ao=0.;
    if(d<20.){
        vec2 r=vec2(.019,.007);
        for(int i=1;i<=9;i++){
            vec2 offset=r*vec2(.5625,1.)*float(i)/d;
            float a=d-depth(uv+offset);
            float b=d-depth(uv-offset);
            float bias=.008+.001*float(i);
            ao+=step(bias,a)*step(bias,a+b)*(1.-smoothstep(.07,.48,a));
            ao+=step(bias,b)*step(bias,a+b)*(1.-smoothstep(.07,.48,b));
            r=mat2(-.737,.675,-.675,-.737)*r;
        }
    }
    c*=1.-.029*ao;
    vec2 k=(uv-.5)*vec2(.85,.95);
    c*=1.-.27*dot(k,k);
    color=vec4(clamp((c-.35)*1.072+.35,0.,1.),1.);
}'''

def unit(a):
    return a/np.linalg.norm(a)

def look(eye,aim):
    z=unit(np.array(eye)-np.array(aim))
    x=unit(np.cross([0,0,1],z))
    m=np.eye(4)
    m[:3,:3]=np.stack((x,np.cross(z,x),z))
    m[:3,3]=-m[:3,:3]@eye
    return m

def move(a):
    m=np.eye(4)
    m[:3,3]=a
    return m

def turn(angle):
    m=np.eye(4)
    m[1:3,1:3]=[[cos(angle),-sin(angle)],[sin(angle),cos(angle)]]
    return m

def mat(program,name,matrix):
    program[name].write(np.ascontiguousarray(matrix.T,dtype='f').tobytes())

def smooth(t,a,b):
    v=max(0.,min(1.,(t-a)/(b-a)))
    return (3.-2.*v)*v*v

class Preview:
    def __init__(self,width,height,source,samples=4):
        ctx=self.ctx=gl.create_standalone_context(backend='egl')
        print('GL:',ctx.info['GL_RENDERER'],flush=True)
        self.w,self.h=width,height
        self.lit=ctx.program(vertex_shader=vertex,fragment_shader=fragment)
        self.dark=ctx.program(vertex_shader=vs_depth,fragment_shader=fs_depth)
        self.sea=ctx.program(vertex_shader=vs_full,fragment_shader=fs_sea)
        self.post=ctx.program(vertex_shader=vs_full,fragment_shader=fs_post)
        self.ocean=ctx.vertex_array(self.sea,[])
        self.quad=ctx.vertex_array(self.post,[])
        self.lit['sha']=1
        self.lit['col']=0
        self.post['col']=0
        self.post['z']=1
        self.sea['waves']=2
        rng=np.random.default_rng(42)
        tex=ctx.texture((256,256),1,rng.integers(0,256,(256,256),dtype='u1').tobytes())
        tex.build_mipmaps()
        tex.use(2)
        self.wave=tex
        sun=unit(np.array([.77,.425,.88]))
        self.lit['sun']=tuple(sun)
        self.light=np.array([[.15,0,0,0],[0,.15,0,0],[0,0,-2/39,-41/39],[0,0,0,1.]])@look(sun*20+[0,0,3.],[0,0,3.])
        for prog in [self.lit,self.dark]: mat(prog,'L',self.light)
        self.shadow=ctx.depth_texture((1792,1792))
        self.shadow.repeat_x=self.shadow.repeat_y=False
        self.map=ctx.framebuffer(depth_attachment=self.shadow)
        size=(width,height)
        self.scene=ctx.framebuffer(ctx.renderbuffer(size,samples=samples),ctx.depth_renderbuffer(size,samples=samples))
        self.rgb=ctx.texture(size,4)
        self.depth=ctx.depth_texture(size)
        self.depth.compare_func=''
        self.depth.repeat_x=self.depth.repeat_y=False
        self.depth.filter=(gl.NEAREST,gl.NEAREST)
        self.normal=ctx.framebuffer(self.rgb,self.depth)
        self.output=ctx.simple_framebuffer(size)
        parts=ship()
        parts['prop']=display(source)
        origin=parts['Uragan mount 0'][0]
        self.pivot=parts['Uragan arm 0'][0]-origin
        if any(f'Uragan door 0 {i}' not in parts for i in range(2)):
            raise ValueError('Expected the updated Sarych artwork with separate animated doors.')
        mats={}
        models={}
        self.batches=[]
        for name,(position,batches) in parts.items():
            pos=position-origin
            moving=name in ('Uragan arm 0','Uragan door 0 0','Uragan door 0 1','prop')
            if name=='prop': pos=np.zeros(3)
            for path,rows in batches:
                v=rows[:,[0,2,1,3,5,4,6,7]]
                v[:,:3]+=pos
                if not moving:
                    f=v[:,:3].reshape(-1,3,3)
                    ok=(f.min(axis=1)<[16,24,28]).all(1)&(f.max(axis=1)>[-19,-24,-4]).all(1)
                    if not ok.any(): continue
                    v=v.reshape(-1,3,8)[ok].reshape(-1,8)
                k=name if moving else 'ship'
                models.setdefault((k,path),[]).append(v)
        for (name,path), arrays in models.items():
            if path not in mats:
                with Image.open(path) as src:
                    im=src.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    tex=ctx.texture(im.size,4,im.tobytes())
                    tex.build_mipmaps()
                mats[path]=tex
            buf=ctx.buffer(np.concatenate(arrays).astype('f').tobytes())
            color=ctx.vertex_array(self.lit,[(buf,'3f 3f 2f','pos','norm','uv')])
            depth=ctx.vertex_array(self.dark,[(buf,'3f 20x','pos')])
            self.batches.append((name,mats[path],color,depth))
        print('centres',origin,self.pivot,flush=True)

    def pose(self,t):
        a=(15+75*smooth(t,0,2.4)-90*smooth(t,9.7,11.35))*pi/180
        u=.51*(smooth(t,2.55,3.45)-smooth(t,8.75,9.6))
        lift=smooth(t,3.6,8.6)
        m=move(self.pivot)@turn(a)
        return {'ship':np.eye(4),'Uragan arm 0':m@move(-self.pivot),
             'Uragan door 0 0':move((-u,0,0)),'Uragan door 0 1':move((u,0,0)),
             'prop':m@move((0,.35-6.*(1.-lift),-.77))}

    def frame(self,t):
        ctx=self.ctx
        world=self.pose(t)
        ctx.enable(gl.DEPTH_TEST)
        self.map.use()
        self.map.clear()
        for name,tex,color,depth in self.batches:
            if name=='prop' and t<2.55: continue
            mat(self.dark,'M',world[name])
            depth.render()
        rise=smooth(t,4.35,8.35)
        finish=smooth(t,9.,11.85)
        asc=smooth(t,.1,3.5)
        angle=.86+.44*asc-.92*smooth(t,3.15,12.35)
        elev=.25+.43*asc-.44*smooth(t,3.86,8.64)-.084*finish
        aim=np.array((0,.18+.575*asc-.46*finish,2.37-1.42*asc+2.42*rise-1.29*finish))
        distance=10.25-4.55*asc+5.89*rise-2.46*finish
        eye=aim+distance*np.array([cos(elev)*cos(angle),cos(elev)*sin(angle),sin(elev)])
        view=look(eye,aim)
        slope=.358
        sy=1/slope
        sx=sy*self.h/self.w
        vp=np.array([[sx,0,0,0],[0,sy,0,0],[0,0,-121/119,-240/119],[0,0,-1.,0]])@view
        mat(self.lit,'VP',vp)
        self.lit['eye']=tuple(eye)
        self.scene.use()
        self.scene.clear()
        ctx.disable(gl.DEPTH_TEST)
        self.sea['eye']=tuple(eye)
        self.sea['time']=t
        mat(self.sea,'ray',view[:3,:3].T@np.diag([1/sx,1/sy,-1]))
        self.ocean.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        self.shadow.use(1)
        for name,tex,color,depth in self.batches:
            if name=='prop' and t<2.55: continue
            mat(self.lit,'M',world[name])
            tex.use(0)
            color.render()
        ctx.copy_framebuffer(self.normal,self.scene)
        ctx.disable(gl.DEPTH_TEST)
        self.output.use()
        self.rgb.use(0)
        self.depth.use(1)
        self.quad.render(vertices=3)
        return self.output.read(components=3,alignment=1)

if __name__=='__main__':
    if len(sys.argv)<3:
        raise SystemExit(__doc__)
    source,dest=sys.argv[1:3]
    w=int(os.getenv('WIDTH',1280))
    h=w*9//16
    fps=int(os.getenv('FPS',24))
    if w % 32 or w < 32 or fps <= 0:
        raise ValueError('Use a positive width divisible by 32 and a positive frame rate.')
    render=Preview(w,h,source,int(os.getenv('MSAA',4)))
    clock=time.perf_counter()
    if len(sys.argv)>3:
        for i,stamp in enumerate(sys.argv[3:]):
            data=render.frame(float(stamp))
            Image.frombytes('RGB',(w,h),data).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(dest+'-'+stamp+'.jpg',quality=94)
            print('%d frames %.2fs'%(i+1,time.perf_counter()-clock),flush=True)
    else:
        process=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-vf','vflip','-c:v','libx264','-preset','veryfast','-threads','3','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',dest],stdin=subprocess.PIPE)
        for frame in range(fps*12):
            process.stdin.write(render.frame(frame/fps))
            if frame%fps==0:
                print('%d frames %.2fs'%(frame+1,time.perf_counter()-clock),flush=True)
        process.stdin.close()
        if process.wait()!=0: raise RuntimeError("Movie encoding failed")
        print('Finished in %.2fs'%(time.perf_counter()-clock))
