"""Reproducible, hand-patterned modulation maps. Colours come from the CWN2 palette."""
from pathlib import Path
import numpy as np
from PIL import Image
out=Path(__file__).resolve().parents[1]/'assets'
rng=np.random.default_rng(1164)
def field(h,w,ky,kx):
    # Crop a repeated source so both sides of each 9 m tile filter seamlessly.
    f=rng.integers(0,255,size=(ky,kx),dtype=np.uint8)
    pad=np.pad(f,2,mode='wrap')
    opts=(2,2,kx+2,ky+2)
    return np.asarray(Image.fromarray(pad).resize((w,h),Image.Resampling.BICUBIC,box=opts),np.float32)/255-.5
def save(name,f):
    Image.fromarray(np.uint8(np.clip(f,0,255))).convert('RGB').save(out/(name+'.png'),compress_level=8)
def tile(name,grit):
    n=1024
    y,x=np.ogrid[:n,:n]
    a=244+field(n,n,5,5)*9+field(n,n,38,38)*5+rng.normal(0,grit,(n,n))
    # Recessed seams with a faint glint on one side and worn fasteners.
    u=(x+256*(y//256))%512
    v=y%256
    a-=np.where((v<=1)|(u==0),16,0)
    a+=np.where((v==2)|(u==1),6,0)
    a-=np.where(((x+24)%64-32)**2+(v-7)**2 < 5,22,0)
    if name=='plating':
        a+=field(n,n,7,106)*5
        for _ in range(44):
            cx=int(rng.integers(n))
            cy=int(rng.choice([0,256,512,768]))
            xx=(x-cx+n//2)%n-n//2
            mask=np.exp(-(xx/rng.uniform(1,6))**2)
            a-=rng.uniform(1,12)*np.exp(-((y-cy)%n)/rng.uniform(15,76))*mask
    else:
        a-=np.where((((x+y)%16<3)&((x-y)%16<8))|(((x-y)%16<3)&((x+y)%16>8)),6,0)
        a+=field(n,n,56,22)*10
        a-=np.maximum(0,field(n,n,240,240)-.2)*24
    save(name,a)
for name,grit in (('plating',1.25),('deck',2.4),('atlant-walk',3.3)):
    tile(name,grit)
# Continuous hull texture in ship coordinates. Matching UVs across damage sections.
h,w=512,4096
y,x=np.ogrid[:h,:w]
z=(x+.5)*188/w-94
height=14-(y+.5)*24/h
stations=np.loadtxt(out.parent/'tools/hull_offsets.csv',delimiter=',',skiprows=1)
edge=np.interp(z,stations[:,0],stations[:,1])
v=edge-height
a=244+field(h,w,6,40)*10+field(h,w,16,146)*6+field(h,w,8,810)*6+rng.normal(0,1.3,(h,w))
# Faint offset welded plates, spray and dirt around the boot stripe.
row=(y+24)//64
a-=np.where(((y+24)%64==0)|((x+row*83)%256==0),10,0)
a+=np.where(((y+24)%64==1)|((x+row*83)%256==1),4,0)
a-=np.exp(-((height+.11+field(h,w,6,118)*.45)/.63)**2)*13
a-=np.exp(-(v/.33)**2)*16
stain=np.zeros((h,w))
for pos in rng.uniform(-91,91,144):
    k=int(w*(pos+94)/188)
    sel=np.s_[:,max(0,k-18):min(k+19,w)]
    distance=v[sel]-rng.uniform(.02,.53)
    stain[sel]+=np.maximum(0,1-distance/rng.uniform(1.,6.))*(distance>0)*rng.uniform(.11,.85)*np.exp(-((z[sel]-pos)/rng.uniform(.037,.20))**2)
a-=stain*14
save('atlant-hull',np.stack([a+stain*3,a-stain*7,a-stain*14],axis=-1))
