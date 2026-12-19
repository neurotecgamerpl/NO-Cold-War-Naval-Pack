"""Generate USS Kidd from measured station offsets and original DDG-993 deck artwork.

Run python tools/kidd.py in the source tree. No reference OBJ or image is needed.
The common fittings are the pack's own TC01 meshes as used on CG-47.
"""
from pathlib import Path
import math
import struct
import gzip
import numpy as np
from tico_draw import Draw
import tico_textures as textures
import kidd_hull as hull
import kidd_towers
import kidd_lifesaving
import kidd_upper_detail

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'

def integer(f):
    return struct.unpack('<i',f.read(4))[0]

def string(f):
    return f.read(integer(f)).decode('utf-8')

def read_parts(path):
    with gzip.open(path,'rb') as f:
        assert f.read(4)==b'TC01'
        materials={}
        for _ in range(integer(f)):
            key=integer(f);materials[key]=(string(f),bool(f.read(1)[0]))
        parts={}
        for _ in range(integer(f)):
            name=string(f);pivot=np.frombuffer(f.read(12),'<f4').copy();groups={}
            for _ in range(integer(f)):
                key=integer(f);n=integer(f)
                groups[key]=np.frombuffer(f.read(96*n),'<f4').reshape(n,3,8)
            parts[name]=(pivot,groups)
        assert not f.read(1)
        return materials,parts

class Build:
    def __init__(self):
        self.items={}
    def add(self,name,pivot,mat,faces):
        if not len(faces):return
        pos=np.asarray(pivot,float);data=faces.copy().astype('<f4')
        data[:,:,:3]-=pos
        anchor,groups=self.items.setdefault(name,(pos,{}))
        assert np.allclose(anchor,pos) and mat not in groups,name
        groups[mat]=data
    def write(self,path):
        def n(k):f.write(struct.pack('<i',k))
        def txt(s):
            data=s.encode('utf8');n(len(data));f.write(data)
        materials={1:('kidd-1.png',False),4:('kidd-4.png',False),7:('tico-7.png',False),
                   8:('kidd-8.png',False),20:('kidd-20.png',True),100:('fracture.png',False),101:('',False)}
        with gzip.GzipFile(path,'wb',mtime=0) as f:
            f.write(b'TC01');n(len(materials))
            for key,(tex,alpha) in materials.items():
                assert not tex or (path.parent/tex).exists()
                n(key);txt(tex);f.write(bytes([alpha]))
            n(len(self.items))
            for name,(anchor,groups) in self.items.items():
                txt(name);f.write(np.array(anchor,'<f4').tobytes());n(len(groups))
                for mat,mesh in groups.items():
                    assert mesh.shape[1:]==(3,8) and np.isfinite(mesh).all()
                    n(mat);n(len(mesh));f.write(mesh.astype('<f4').tobytes())

def deck_fittings(g):
    import kidd_deck_detail
    kidd_deck_detail.build(g)
    for sign,label in [(-1,'port'),(1,'starboard')]:
        for idx,(lo,hi) in enumerate([(-85.2,-67.5),(-66.9,-51),(-51,-33),(-33,-17),
                                     (-17,0),(0,18),(18,36),(36,52),(52,68),(68,84.8)]):
            g.group(f'Deck rail {label} {idx}')
            runs=[(lo,hi)]
            for station in kidd_deck_detail.FAIRLEADS:
                # The chock opening is accessible between two end stanchions.
                runs=[(u,v) for a,b in runs for u,v in
                      ((a,min(b,station-.67)),(max(a,station+.67),b)) if v-u>.05]
            for a,b in runs:
                path=[(sign*(hull.side(z)-.12),hull.deck(z),z)
                      for z in np.linspace(a,b,math.ceil((b-a)/2)+1)]
                g.rail(path,spacing=2.2,height=.91,r=.025,c='steel')
        g.group(f'Foredeck gear {label}')
        for z in (-82.2,-76.3,-69.4,39.8,53.8,64.7,71.5):
            x=sign*(hull.side(z)-.8);y=hull.deck(z)
            g.block((x,y+.07,z),(.68,.16,1.30),'steel',.07)
            for off in (-.34,.34):
                g.rod((x,y+.12,z+off),(x,y+.58,z+off),.151,'charcoal',10,.171)
                g.rod((x,y+.565,z+off),(x,y+.62,z+off),.193,'steel',10)
        z=79.7;y=hull.deck(z)-1.0;x=sign*hull.side(z,y)
        g.rod((x-sign*.09,y,z),(x+sign*.16,y,z),.37,'steel',14)
        g.rod((x+sign*.15,y,z),(x+sign*.17,y,z),.253,'charcoal',14)
        g.beam((x+sign*.13,y,z),(x+sign*.22,y-.52,z+.54),.14,.18,'rail')
        for d in (-1,1):
            g.beam((x+sign*.22,y-.52,z+.54),(x+sign*.24,y-.39+d*.24,z+.54+d*.66),.18,.18,'steel')
        g.group(f'Quarterdeck stores {label}')
        for z in (-83.3,-78.2,46.6,61.3):
            x=sign*(3.92 if z<0 else 3.42);y=hull.deck(z)
            g.block((x,y+.094,z),(.91,.18,1.57),'steel',.12,'haze')
            g.block((x,y+.21,z),(.81,.057,1.42),'haze',.10,'light')
            g.box((x,y+.26,z),(.23,.05,.05),'steel')
    g.group('Transom lifelines')
    y=hull.deck(-85.12)
    g.rail([(-6.48,y,-85.12),(0,y,-85.12),(6.48,y,-85.12)],spacing=1.84,r=.025,height=.90,c='steel')

def fittings(model,g):
    _,base=read_parts(ASSETS/'tico.mesh.gz')
    def transplant(name,offset,anchor=None):
        p,m=base[name];newpos=p+offset if anchor is None else anchor
        for mat,data in m.items():
            copy=data.copy();copy[:,:,:3]+=p+offset
            model.add(name,newpos,mat,copy)
    for name in ('Screw port','Screw starboard','Stern frame port','Stern frame starboard','Rudder port','Rudder starboard'):
        transplant(name,np.zeros(3))
    # Aft and forward trains were measured separately on DDG-993, including
    # their different local deck heights. The pack's gun assets retain their pivots.
    gun_pivots=[(0,hull.deck(54.18)+2.45,54.18),(0,hull.deck(-72.5)+2.45,-72.5),
                (-4.57,19.135,30.67),(5.95,19.105,-26.65)]
    for i,world in enumerate(gun_pivots):
        delta=np.array(world)-base['Gun mount '+str(i)][0]
        for kind in ('Gun mount','Gun elevation'):transplant(kind+' '+str(i),delta)
    for i,(z,rise) in enumerate(((38.20,3.004),(-60.37,2.94))):
        dest=np.array((0,hull.deck(z)+rise,z))
        delta=dest-base['Rail pedestal '+str(i)][0]
        for name in [f'Tico structure Plinth {i}',f'Rail pedestal {i}',f'Rail pair {i}']+[
                     f'{kind} {i} {j}' for kind in ('Standard display','Rail door') for j in range(2)]:
            transplant(name,delta)
    for i in range(8):
        s=1 if i<4 else -1
        z=4.47+(.74 if i%4>=2 else 0)
        centre=np.array([-s*(4.00+.31*(i%2)),14.93+.47*(i%2),z])
        axis=np.array([s*.819,.574,0]);axis/=np.linalg.norm(axis)
        name='Canister '+str(i)
        transplant(name,centre-base[name][0],centre+axis*2.23)
    for s,label in [(1,'port'),(-1,'starboard')]:
        g.group('Kidd canister supports '+label)
        axis=np.array([s*.819,.574,0]);up=np.array([-s*.574,.819,0])
        for z in (4.38,5.30):
            c=np.array([-s*4.,14.93,z])
            low=c-1.42*axis-.27*up;high=c+1.42*axis-.27*up
            g.beam(low,high,.12,.15,'steel')
            for pos in (low,high):
                foot=np.array((pos[0],13.29,pos[2]))
                g.block(foot,(.6,.15,.53),'haze',.06,'light')
                g.beam(foot,pos,.11,.13,'steel')
            g.beam((low[0],13.35,z),high,.075,.075,'haze')

def make():
    model=Build();hull.build(model.add);hull.marks(model.add);hull.paint(ASSETS)
    g=Draw();deck_fittings(g);fittings(model,g);kidd_towers.build(g)
    kidd_lifesaving.build(g)
    kidd_upper_detail.build(g)
    g.flush(model.add,8)
    hull.finish_deck_uv(model)
    textures.palette_map(g.palette,8,'kidd')
    model.write(ASSETS/'kidd.mesh.gz')
    print(f'DDG-993: {len(model.items)} nodes, {sum(len(mesh) for _,v in model.items.values() for mesh in v.values()):,} triangles')
if __name__=='__main__':make()
