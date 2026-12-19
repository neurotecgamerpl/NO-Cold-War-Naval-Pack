"""Generate individual transparent hull impacts. The game places each mark once on its mesh."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
out=Path(__file__).resolve().parents[1]/'assets'
for variant in range(4):
 rng=np.random.default_rng(11645+variant)
 n=192
 y,x=np.mgrid[-1:1:complex(n),-1:1:complex(n)]
 angle=np.arctan2(y,x)
 lobes=sum(rng.uniform(.035,.09)*np.sin(k*angle+rng.uniform(-3,3)) for k in (3,5,7,9))
 grain=rng.normal(size=x.shape)
 radius=np.hypot(x*(1.17+.08*variant),y)/(1+lobes)
 d=radius+.013*grain
 soot=np.clip((.88-radius)*3,0,1)
 base=np.stack([76+grain*8,70+grain*8,66+grain*8],axis=-1)
 inner=.34+variant*.023
 base[d<.50]=[164,151,134];base[d<.45]=[104,103,96];base[d<inner]=[58,59,57];base[d<inner*.78]=[41,44,44]
 base+=((5*grain+12*np.cos(angle-.6))*soot)[:,:,None]
 alpha=np.clip((.95-radius)*1.6,0,1)*(.35+.65*np.clip((.77-d)*4,0,1))
 rgba=Image.fromarray(np.uint8(np.dstack((np.clip(base,0,255),np.clip(alpha*255,0,255)))))
 cracks=Image.new('RGBA',(n,n));pen=ImageDraw.Draw(cracks)
 for _ in range(4+variant):
  a=rng.uniform(-np.pi,np.pi);pt=np.array([n/2,n/2])+n*.17*np.array([np.cos(a),np.sin(a)])
  for j in range(3):
   a+=rng.uniform(-.45,.45);q=pt+n*rng.uniform(.025,.065)*np.array([np.cos(a),np.sin(a)])
   pen.line([tuple(pt),tuple(q)],fill=(53,51,48,180-45*j),width=2 if j==0 else 1);pt=q
 rgba.alpha_composite(cracks)
 # A clear gutter keeps the stamp transparent outside its projected UV rectangle.
 gutter=np.clip((.97-np.maximum(np.abs(x),np.abs(y)))*15,0,1)
 rgba.putalpha(Image.fromarray(np.uint8(np.asarray(rgba.getchannel('A'))*gutter)))
 rgba.save(out/f'impact-{variant}.png',optimize=True)
