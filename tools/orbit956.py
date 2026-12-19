"""Film the stationary Sarych foredeck from the game art in the source folder.

On Linux, use Python 3 with numpy, Pillow, moderngl, OpenGL 3.3 EGL and FFmpeg.
To include the CWSP scenery prop set CWSP_BUK_ASSET to its local path.

    CWSP_BUK_ASSET=../sam/assets/buk-shapes.bin.gz python3 tools/orbit956.py Sarych_foredeck.mp4
    WIDTH=960 python3 tools/orbit956.py test_frame 0 2.5 5.5 8 11

WIDTH, FPS and MSAA default to 1920, 24 and 4. Extra numbers after the output
name request individual review frames in seconds instead of a movie.
"""
import os
import subprocess
import sys
import time
from math import cos, sin, pi
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image

from reload_preview import (display, look, mat, ship, smooth, unit, vertex,
                            vs_depth, fs_depth, vs_full)

DURATION = 11

# The ship stays still. Build the daylight shadow atlas once and reuse it
# across the entire shot for a consistent penumbra on the grating and ropes.
PAINT = """#version 330
uniform sampler2D col;
uniform sampler2DShadow sha;
uniform vec3 sun,eye;
uniform float altitude;
in vec3 P,N,S;
in vec2 T;
out vec4 outval;
void main(){
    float coast=P.z+altitude;
    if(coast<.05) discard;
    vec4 c=texture(col,T);
    if(c.a<.32) discard;
    vec3 n=normalize(N);
    vec3 v=normalize(eye-P);
    if(dot(n,v)<0.)n=-n;
    float d=max(0.,dot(n,sun));
    vec3 s=S-vec3(0,0,.00013+.00022*(1.-d));
    float l=0.;
    if (min(s.x,s.y)<0. || max(s.x,s.y)>1.) l=1.;
    else {
        vec2 o=vec2(.000148,.000082);
        l=texture(sha,s+vec3(o,0.))+texture(sha,s-vec3(o,0.));
        o=vec2(o.y,-o.x);
        l+=texture(sha,s+vec3(o,0.))+texture(sha,s-vec3(o,0.));
        l*=.25;
    }
    vec3 sky=mix(vec3(.29,.215,.173),vec3(.52,.72,.99),.5+.5*n.z);
    vec3 rim=vec3(.12,.159,.203)*pow(1.-clamp(dot(n,v),0.,1.),4.);
    vec3 key=vec3(1.,.817,.579)*l;
    float spec=pow(max(0.,dot(n,normalize(sun+v))),64.);
    vec3 rgb=pow(c.rgb,vec3(2.2))*(sky+key*d*1.52)+key*spec*.167+rim*.45;
    rgb*=1.-.18*max(0.,min(1.,-P.z*.35));
    if(coast<.31){
        float foam=.135+.068*sin(P.y*2.7)+.032*sin(P.y*15.3+P.x*6.2);
        rgb=mix(vec3(.24,.415,.49),rgb,smoothstep(foam-.024,foam+.064,coast));
    }
    rgb=mix(rgb,vec3(.61,.718,.794),smoothstep(7.,64.,length(P-vec3(0,1.4,1.5)))*.435);
    rgb=mix(rgb,1.-exp(-rgb*1.75),smoothstep(.2,1.3,rgb));
    outval=vec4(pow(rgb,vec3(1./2.2)),1.);
}"""

SEA = """#version 330
uniform vec3 eye;
uniform mat3 ray;
uniform float time;
uniform float altitude;
uniform sampler2D waves;
in vec2 uv;
out vec4 color;
void main(){
    vec3 v=normalize(ray*vec3(uv*2.-1.,1.));
    float glow=pow(max(0.,dot(v,normalize(vec3(-.84,.64,.26)))),8.);
    vec3 mist=mix(vec3(.84,.881,.914),vec3(.992,.868,.732),glow);
    vec3 rgb;
    if(v.z<0.){
        vec2 p=eye.xy-v.xy*(eye.z+altitude)/v.z;
        vec2 a=p*vec2(.043,.112);
        float b=texture(waves,a+vec2(.004,.023)*time).x;
        float c=texture(waves,a*.52+vec2(-.02,.011)*time).x;
        float d=texture(waves,a*.121+vec2(.007,-.004)*time).x;
        float e=texture(waves,a*vec2(.31,1.25)+vec2(.008,-.019)*time).x;
        float value=.29*b+.25*c+.29*d+.17*e;
        rgb=mix(vec3(.018,.138,.212),vec3(.283,.517,.637),value);
        rgb+=.20*smoothstep(.625,.85,value);
        rgb+=.51*smoothstep(.746,.93,value);
        rgb+=glow*vec3(.95,.83,.62)*(.084+smoothstep(.578,.845,value));
        rgb=mix(rgb,mist,pow(max(0.,1.+v.z),5.));
    } else {
        rgb=mix(mist,vec3(.317,.596,.795),smoothstep(0.,.345,v.z));
        vec2 st=v.xy/(.015+v.z)*.0016;
        float cloud=texture(waves,st).x*.48+.26*texture(waves,st*3.).x+.26*texture(waves,st*6.8).x;
        rgb=mix(rgb,vec3(1.,.992,.975),smoothstep(.38,.81,cloud)*.55*smoothstep(.010,.142,v.z));
    }
    color=vec4(rgb,1.);
}"""

FINISH = """#version 330
uniform sampler2D col,z;
uniform float focus;
in vec2 uv;
out vec4 color;
float depth(vec2 p){return 1./(1.-texture(z,p).x*(1.-1./210.));}
void main(){
    vec3 c=texture(col,uv).rgb;
    float d=depth(uv);
    float ao=0.;
    if(d<48.){
        vec2 r=vec2(.025,.01);
        for(int i=1;i<=7;i++){
            vec2 offset=r*vec2(.5625,1.)*float(i)/d;
            float a=d-depth(uv+offset);
            float b=d-depth(uv-offset);
            float bias=.008+.001*float(i);
            ao+=step(bias,a)*step(bias,a+b)*(1.-smoothstep(.07,.55,a));
            ao+=step(bias,b)*step(bias,a+b)*(1.-smoothstep(.07,.55,b));
            r=mat2(-.737,.675,-.675,-.737)*r;
        }
    }
    c*=1.-.035*ao;
    // A very slight depth-dependent diffusion on background details.
    float soft=smoothstep(focus+6.,focus+25.,d);
    if(soft>.01){
        vec2 a=vec2(.000395,.000714)*soft;
        vec3 blur=texture(col,uv+a).rgb+texture(col,uv-a).rgb;
        a.x=-a.x;
        blur+=texture(col,uv+a).rgb+texture(col,uv-a).rgb;
        c=mix(c,blur*.25,.73*soft);
    }
    vec2 k=(uv-.5)*vec2(.85,.95);
    c*=1.-.29*dot(k,k);
    color=vec4(clamp((c-.35)*1.092+.35,0.,1.),1.);
}"""


def art():
    parts = ship()
    origin = parts['Gun mount 0'][0]
    source = os.environ.get('CWSP_BUK_ASSET')
    if source:
        _, batches = display(source)
        parts['Prop'] = parts['Uragan arm 0'][0]+[0., .35, -.77], batches
    models = {}
    for position, batches in parts.values():
        for path, rows in batches:
            a = rows[:, [0,2,1,3,5,4,6,7]]
            a[:, :3] += position-origin
            triangles = a.reshape(-1, 3, 8)
            visible = triangles[:, :, 2].max(axis=1) > -origin[2]
            if visible.any():
                models.setdefault(path, []).append(triangles[visible])
    return origin, models


def camera(t):
    # A gentle move down along one continuous arc, slowing near the final detail.
    u = min(1., max(0., t/DURATION))
    track = .5-.5*cos(pi*u)
    azimuth = (64.-138.*(.35*u+.65*track))*pi/180
    height = (26.5-14.75*track+4.*sin(2*pi*u))*pi/180
    aim = np.array([0., .38+2.18*track, .31+.77*sin(pi*u)+.529*track-.28*smooth(u,.61,.985)])
    distance = 33.25-19.12*(1.-(1.-u)**1.85)
    eye = aim+distance*np.array([sin(azimuth)*cos(height), cos(azimuth)*cos(height), sin(height)])
    return eye, aim, distance


class Orbit:
    def __init__(self, width, height, samples):
        ctx = self.ctx = gl.create_standalone_context(backend='egl')
        print('GL renderer', ctx.info['GL_RENDERER'], flush=True)
        self.w, self.h = width, height
        self.lit = ctx.program(vertex_shader=vertex, fragment_shader=PAINT)
        self.dark = ctx.program(vertex_shader=vs_depth, fragment_shader=fs_depth)
        self.sea = ctx.program(vertex_shader=vs_full, fragment_shader=SEA)
        self.post = ctx.program(vertex_shader=vs_full, fragment_shader=FINISH)
        self.ocean = ctx.vertex_array(self.sea, [])
        self.quad = ctx.vertex_array(self.post, [])
        self.lit['sha'] = 1
        self.lit['col'] = 0
        self.post['col'] = 0
        self.post['z'] = 1
        self.sea['waves'] = 2
        rng = np.random.default_rng(956)
        self.noise = ctx.texture((256,256), 1, rng.integers(0,256,(256,256),dtype='u1').tobytes())
        self.noise.build_mipmaps()
        self.noise.use(2)
        sun = unit(np.array([-.79,.695,.835]))
        self.lit['sun'] = tuple(sun)
        target = np.array([0., 0., 1.8])
        light = np.array([[.039,0,0,0],[0,.039,0,0],[0,0,-2/82,-84/82],[0,0,0,1.]])@look(sun*42+target,target)
        for prog in [self.lit,self.dark]:
            mat(prog, 'L', light)
            mat(prog, 'M', np.eye(4))
        self.shadow = ctx.depth_texture((4096,4096))
        self.shadow.repeat_x = self.shadow.repeat_y = False
        self.atlas = ctx.framebuffer(depth_attachment=self.shadow)
        size = (width,height)
        self.scene = ctx.framebuffer(ctx.renderbuffer(size,samples=samples),
                                     ctx.depth_renderbuffer(size,samples=samples))
        self.rgb = ctx.texture(size,4)
        self.depth = ctx.depth_texture(size)
        self.depth.compare_func = ''
        self.rgb.repeat_x = self.rgb.repeat_y = False
        self.depth.repeat_x = self.depth.repeat_y = False
        self.depth.filter = (gl.NEAREST,gl.NEAREST)
        self.resolve = ctx.framebuffer(self.rgb,self.depth)
        self.output = ctx.simple_framebuffer(size)

        origin, models = art()
        self.sea['altitude'] = float(origin[2])
        self.lit['altitude'] = float(origin[2])
        self.batches = []
        ctx.enable(gl.DEPTH_TEST)
        self.atlas.use()
        self.atlas.clear()
        for path, arrays in models.items():
            with Image.open(path) as src:
                im = src.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                tex = ctx.texture(im.size,4,im.tobytes())
                tex.build_mipmaps()
            buf = ctx.buffer(np.concatenate(arrays).astype('f').tobytes())
            color = ctx.vertex_array(self.lit,[(buf,'3f 3f 2f','pos','norm','uv')])
            depth = ctx.vertex_array(self.dark,[(buf,'3f 20x','pos')])
            depth.render()
            self.batches.append((tex,color))

    def frame(self,t):
        ctx = self.ctx
        eye, aim, distance = camera(t)
        view = look(eye,aim)
        sy = 1/.308
        sx = sy*self.h/self.w
        vp = np.array([[sx,0,0,0],[0,sy,0,0],[0,0,-211/209,-420/209],[0,0,-1.,0]])@view
        mat(self.lit,'VP',vp)
        self.lit['eye'] = tuple(eye)
        self.scene.use()
        self.scene.clear()
        ctx.disable(gl.DEPTH_TEST)
        self.sea['eye'] = tuple(eye)
        self.sea['time'] = t
        mat(self.sea,'ray',view[:3,:3].T@np.diag([1/sx,1/sy,-1]))
        self.ocean.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        self.shadow.use(1)
        for tex,color in self.batches:
            tex.use(0)
            color.render()
        ctx.copy_framebuffer(self.resolve,self.scene)
        ctx.disable(gl.DEPTH_TEST)
        self.output.use()
        self.rgb.use(0)
        self.depth.use(1)
        self.post['focus'] = distance
        self.quad.render(vertices=3)
        return self.output.read(components=3,alignment=1)


def main():
    if len(sys.argv)<2:
        raise SystemExit(__doc__)
    dest = sys.argv[1]
    w = int(os.getenv('WIDTH',1920))
    h = w*9//16
    fps = int(os.getenv('FPS',24))
    if w % 32 or w < 32 or fps <= 0:
        raise ValueError('Specify a positive width divisible by 32 and a positive frame rate.')
    render = Orbit(w,h,int(os.getenv('MSAA',4)))
    clock = time.perf_counter()
    if len(sys.argv)>2:
        for i,stamp in enumerate(sys.argv[2:]):
            data = render.frame(float(stamp))
            img = Image.frombytes('RGB',(w,h),data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            img.save(dest+'-'+stamp+'.jpg', quality=95)
            print('%d frames %.2fs'%(i+1,time.perf_counter()-clock),flush=True)
        return
    args = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}',
            '-r',str(fps),'-i','-','-vf','vflip','-c:v','libx264','-preset','veryfast','-threads','3',
            '-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',dest]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as process:
        for i in range(fps*DURATION):
            process.stdin.write(render.frame(i/fps))
            if i%fps==0:
                print('%d frames %.2fs'%(i+1,time.perf_counter()-clock),flush=True)
        process.stdin.close()
        if process.wait():
            raise RuntimeError('Movie encoding failed')
    print('Finished in %.2fs'%(time.perf_counter()-clock))


if __name__ == '__main__':
    main()
