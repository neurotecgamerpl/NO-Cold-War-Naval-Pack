"""Generate a tileable cross section of damaged internal decks and frames."""
from pathlib import Path
import numpy as np
from PIL import Image

def periodic_noise(rng, size, cells):
    # Bilinear interpolation across a repeating grid, including the tile boundary.
    grid=rng.uniform(-1,1,(cells,cells))
    q=np.arange(size)*cells/size
    i=q.astype(int)
    t=q-i
    t=t*t*(3-2*t)
    a=grid[i[:,None],i[None,:]]
    b=grid[i[:,None],(i+1)[None,:]%cells]
    c=grid[(i+1)[:,None]%cells,i[None,:]]
    d=grid[(i+1)[:,None]%cells,(i+1)[None,:]%cells]
    return (a*(1-t)+b*t)*(1-t[:,None])+(c*(1-t)+d*t)*t[:,None]

def make(size=512):
    rng=np.random.default_rng(116408)
    y,x=np.mgrid[:size,:size]/size
    broad=periodic_noise(rng,size,8)
    fine=periodic_noise(rng,size,64)
    grain=rng.normal(0,1,(size,size))
    u=x+.023*broad+.006*fine
    v=y+.025*periodic_noise(rng,size,6)+.006*fine
    def distance(q,period):
        return np.abs(((q+period/2)%period)-period/2)
    floors=distance(v,.25)
    frames=distance(u+.065*np.sin(2*np.pi*v),.5)
    diagonal=distance(u+v,.5)
    beam=np.minimum(np.minimum(floors,frames),diagonal+np.maximum(0,.35+broad)*.14)
    width=.012+.005*fine
    ribs=np.clip((width-beam)*size*.6,0,1)
    lip=np.clip((.0035-np.abs(beam-width*.72))*size*.55,0,1)
    ash=np.clip(.53+broad*.8+fine*.20,0,1)
    depth=np.minimum(1,beam*15)
    wall=np.stack([42+ash*20-depth*19,42+ash*12-depth*18,41+ash*8-depth*16],axis=-1)
    metal=np.stack([90+25*ash,77+17*ash,66+13*ash],axis=-1)
    rgb=wall*(1-ribs[:,:,None])+metal*ribs[:,:,None]
    rgb+=lip[:,:,None]*np.array([44,43,38])
    # Recessed access openings, the underside of each deck and broken services
    # read at a distance; the scorched steel grain is for close freecam views.
    cellx=np.floor(x*2).astype(int)
    cellz=np.floor(y*4).astype(int)
    bay=(cellx+3*cellz)%5
    fx=np.mod(u*2,1);fy=np.mod(v*4,1)
    doorx=np.abs(fx-(.42+.07*(bay%3)))
    door=np.maximum(doorx-.115,np.maximum(.32-fy,fy-.91))
    frame=np.clip(1-abs(door)*115,0,1)*(bay!=0)
    opening=np.clip(-door*80,0,1)*(bay!=0)
    rgb=rgb*(1-.60*opening[:,:,None])+frame[:,:,None]*np.array([32,30,26])
    flange=np.exp(-((fy-.105)/.032)**2)*(fy<.25)
    shadow=np.exp(-((fy-.165)/.065)**2)
    rgb=rgb*(1-.35*shadow[:,:,None])+flange[:,:,None]*np.array([34,33,30])
    pipe_y=.25+.06*np.sin(2*np.pi*x)+.06*(bay%2)
    span=(fx>.12)&(fx<(.72+.045*bay))&(bay!=1)
    pipe=np.exp(-((fy-pipe_y)/.019)**2)*span
    pipe_shadow=np.exp(-((fy-pipe_y-.026)/.032)**2)*span
    rgb=rgb*(1-.50*pipe_shadow[:,:,None])+pipe[:,:,None]*np.array([66,59,48])
    # Thin parallel ribs on the rear walls and chips where plate meets frame.
    corrugated=(.5+.5*np.cos(2*np.pi*(x*32+.08*fine)))*(bay==1)*(1-ribs)
    rgb+=corrugated[:,:,None]*8
    chips=np.clip((fine-.25)*3,0,1)*lip
    rgb+=chips[:,:,None]*np.array([50,51,48])
    rgb+=(fine*7+grain*3)[:,:,None]
    return Image.fromarray(np.uint8(np.clip(rgb,0,255)))
if __name__=='__main__':
    make().save(Path(__file__).resolve().parents[1]/'assets'/'fracture.png',optimize=True)
