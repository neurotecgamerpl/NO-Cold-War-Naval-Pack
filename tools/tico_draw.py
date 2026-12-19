"""Small, deterministic mesh drafting library. Coordinates in metres, Y up, Z forward."""
from collections import defaultdict
import math
import numpy as np

COLORS = dict(haze='8998a1',light='a0adb5',silver='c1c9cc',white='e2e4df',
              charcoal='343b43',black='151a1e',deck='464f58',rail='414b55',steel='697680',
              glass='19323f',blue='325986',navy='182e4d',red='b43332',orange='d55e2c',
              yellow='d3ae52',cream='d9d4c3',tan='bfa994',rust='834536',brass='a58b5e',
              skin='c18b68',panel='afa9a0',rubber='282f35',green='2a6947',bottom='742e2c')
PAINT = 7

def unit(v):
    return v / max(np.linalg.norm(v),1e-14)


def basis(v):
    axis=unit(np.asarray(v,float))
    a=unit(np.cross((0,1,0) if abs(axis[1])<.98 else (0,0,1),axis))
    return a,np.cross(axis,a)


def circle(v,n):
    a,b=basis(v)
    angle=np.arange(n)*math.tau/n
    return np.outer(np.cos(angle),a)+np.outer(np.sin(angle),b)


class Draw:
    def __init__(self):
        self.groups={}
        self.palette=dict(COLORS)
        self.batch=None

    def group(self,name,pivot=None):
        if name in self.groups:
            old,self.batch=self.groups[name]
            assert pivot is None or np.allclose(old,pivot), name
            return
        self.batch=defaultdict(list)
        self.groups[name]=(pivot,self.batch)

    def put(self,tri,c,normals=None):
        if c.startswith('#'):
            self.palette[c]=c[1:]
        assert c in self.palette, c
        assert self.batch is not None
        self.batch[c].append((tri,normals))

    def face(self,points,c,normal=None,both=False):
        a=np.asarray(points,float)
        if len(a)<3:
            return
        if normal is not None and np.dot(np.cross(a[1]-a[0],a[2]-a[0]),normal)<0:
            a=a[::-1]
        for i in range(2,len(a)):
            self.put((a[0],a[i-1],a[i]),c)
            if both:
                self.put((a[0],a[i],a[i-1]),c)

    def loft(self,low,high,c,top=None,bottom=None):
        a,b=np.asarray(low,float),np.asarray(high,float)
        assert len(a)==len(b)
        # A polygon-area vector also works for the curved sheer of the tenders.
        area=np.sum(np.cross(a,np.roll(a,-1,axis=0)),axis=0)
        if np.dot(area,b.mean(0)-a.mean(0))<0:
            a,b=a[::-1],b[::-1]
        if top is not False:
            self.face(b,top or c)
        if bottom is not False:
            self.face(a[::-1],bottom or c)
        for i in range(len(a)):
            self.put((a[i-1],a[i],b[i]),c)
            self.put((a[i-1],b[i],b[i-1]),c)

    def box(self,p,size,c,yaw=0):
        x,y,z=p
        w,h,d=np.multiply(size,.5)
        co,si=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
        a=np.array([(x+u*co+v*si,y-h,z-u*si+v*co)
                    for u,v in ((-w,-d),(-w,d),(w,d),(w,-d))])
        self.loft(a,a+(0,2*h,0),c)

    def block(self,p,size,c,cut=.15,top=None,taper=0):
        x,y,z=p
        def rim(w,y,d):
            k=min(cut,min(w,d)*.95)
            if k<=0:
                return [(x+u,y,z+v) for u,v in ((-w,-d),(-w,d),(w,d),(w,-d))]
            return [(x+u,y,z+v) for u,v in ((-w+k,-d),(-w,-d+k),(-w,d-k),(-w+k,d),
                    (w-k,d),(w,d-k),(w,-d+k),(w-k,-d))]
        w,h,d=np.multiply(size,.5)
        self.loft(rim(w,y-h,d),rim(w-taper,y+h,d-taper),c,top)

    def rod(self,a,b,r,c,n=8,r2=None,caps=True):
        a,b=np.asarray(a,float),np.asarray(b,float)
        v=b-a
        length=np.linalg.norm(v)
        if length<1e-8:
            return
        r2=r if r2 is None else r2
        ring=circle(v,n)
        normal=ring+v*((r-r2)/length**2)
        normal/=np.linalg.norm(normal,axis=1)[:,None]
        lo=a+ring*r
        hi=b+ring*r2
        for i in range(n):
            l,k=normal[i-1],normal[i]
            if r:
                self.put((lo[i-1],lo[i],hi[i]),c,(l,k,k))
            if r2:
                self.put((lo[i-1],hi[i],hi[i-1]),c,(l,k,l))
        if caps:
            if r:
                self.face(lo[::-1],c)
            if r2:
                self.face(hi,c)

    def beam(self,a,b,w,h,c):
        if np.linalg.norm(np.subtract(b,a))<1e-8:
            return
        x,y=basis(np.subtract(b,a))
        x*=w*.5
        y*=h*.5
        d=np.array([-x-y,x-y,x+y,-x+y])
        self.loft(d+a,d+b,c)

    def ball(self,p,r,c,n=10,m=6):
        radii=np.zeros(3)+r
        if min(radii)<=0:
            return
        ring=circle((0,1,0),n)
        for j,t in enumerate(np.linspace(-.5*math.pi,.5*math.pi,m+1)):
            sphere=ring*math.cos(t)+(0,math.sin(t),0)
            a=p+radii*sphere
            b=sphere/radii
            b/=np.linalg.norm(b,axis=1)[:,None]
            if j:
                for i in range(n):
                    if j>1:
                        self.put((s[i-1],s[i],a[i]),c,(v[i-1],v[i],b[i]))
                    if j<m:
                        self.put((s[i-1],a[i],a[i-1]),c,(v[i-1],b[i],b[i-1]))
            s,v=a,b

    def rail(self,path,c='rail',height=1.,spacing=2.1,r=.023):
        pts=np.asarray(path,float)
        last=len(pts)-1
        for i,a in enumerate(pts):
            if i==last and np.linalg.norm(a-pts[0])<.01:
                break
            b=pts[i+1] if i<last else a
            count=max(1,int(math.ceil(np.linalg.norm(b-a)/spacing-.0001)))
            for j in range(count):
                q=a+(b-a)*j/count
                self.rod(q,q+(0,height,0),r*1.17,c,5,caps=False)
            if i<last:
                for h in (.48,1.):
                    up=(0,height*h,0)
                    self.rod(a+up,b+up,r*(1 if h==1 else .77),c,5,caps=False)

    def ring(self,p,r,t,c,n=20,axis=(0,1,0),m=5):
        d=unit(np.asarray(axis,float))
        a=circle(d,n)
        angle=math.tau*np.arange(m)/m
        for i in range(n+1):
            b=np.outer(np.cos(angle),a[i%n])+np.outer(np.sin(angle),d)
            q=p+r*a[i%n]+t*b
            if i:
                for j in range(m):
                    self.put((s[j-1],q[j-1],q[j]),c,(v[j-1],b[j-1],b[j]))
                    self.put((s[j-1],q[j],s[j]),c,(v[j-1],b[j],v[j]))
            s,v=q,b

    def flush(self,emit,mat=PAINT):
        # Vectorized normal generation, triangle rejection, and UV projection into
        # individual paint swatches. Borders protect against bilinear bleeding.
        assert len(self.palette)<=64
        for name,(anchor,groups) in self.groups.items():
            chunks=[]
            for color,batch in groups.items():
                index=list(self.palette).index(color)
                xyz=np.array([v for v,_ in batch])
                n=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
                lengths=np.linalg.norm(n,axis=1)
                n/=np.maximum(lengths[:,None],1e-10)
                norm=np.repeat(n[:,None],3,1)
                smooth=[i for i,(_,a) in enumerate(batch) if a is not None]
                if smooth:
                    norm[smooth]=[batch[i][1] for i in smooth]
                plane=abs(n).argmax(1)
                uv=np.stack((np.where(plane[:,None]==2,xyz[:,:,0],xyz[:,:,2]),
                             np.where(plane[:,None]==1,xyz[:,:,0],xyz[:,:,1])),axis=2)
                uv=.5+.4*np.sin(uv*np.array([.241,.351]))
                uv=(uv+(index%8,index//8))/8
                chunks.append(np.concatenate([xyz,norm,uv],axis=-1)[lengths>1.e-7])
            if not chunks:
                continue
            mesh=np.concatenate(chunks)
            if not len(mesh):
                continue
            if anchor is None:
                xyz=mesh[:,:,:3]
                anchor=(xyz.min((0,1))+xyz.max((0,1)))/2
            emit(name,anchor,mat,mesh)
