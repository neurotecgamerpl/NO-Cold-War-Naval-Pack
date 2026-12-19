"""DDG-993 station loft. +Z is the bow, Y=0 is the design waterline."""
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from PIL import Image, ImageDraw, ImageFont
import tico_hull as panels
from tico_textures import noise

LENGTH = 171.6024
HALF = LENGTH / 2
BEAM = 16.764
# Reference station observations faired into an original, symmetric loft. Columns
# are station, keel, sheer and half-breadths at six fractional frame heights.
OFFSETS = np.asarray([
    (-HALF, 4.94,5.08, .01,.01,.01,.01,.01,.01),
    (-85.60,1.52,5.07, .08,.68,1.64,3.21,4.93,6.66),
    (-85.15,-.50,5.06, 3.4,6.53,6.64,6.78,6.78,6.78),
    (-80,-.90,4.86, 2.61,6.54,6.79,6.96,6.96,6.96),
    (-75,-1.35,4.67,1.49,6.65,6.94,7.09,7.11,7.11),
    (-68,-1.95,4.40,1.35,6.49,7.09,7.29,7.36,7.36),
    (-67.35,-2.01,4.37,1.34,6.52,7.12,7.32,7.38,7.38),
    (-66.98,-2.04,7.18,1.68,6.83,7.25,7.41,3.19,3.16),
    (-64,-2.32,7.18,1.69,6.84,7.31,7.51,7.51,4.72),
    (-60,-2.70,7.18,1.78,6.74,7.45,7.68,7.68,7.43),
    (-57.3,-3.15,7.18,1.87,6.27,7.5,7.77,7.77,7.8),
    (-55,-5.58,7.18,.37,.45,5.63,7.78,7.84,7.86),
    (-49,-5.68,7.18,.29,.45,6.55,7.82,7.93,7.95),
    (-40,-5.67,7.18,.86,4.8,6.82,7.87,8.14,8.17),
    (-23,-5.64,7.18,.89,5.02,6.91,7.90,8.21,8.26),
    (-9,-5.64,7.18,.87,4.91,6.89,7.94,8.24,8.29),
    (6,-5.64,7.18,.70,4.33,6.48,7.83,8.24,8.35),
    (13,-5.64,7.18,.63,3.75,6.00,7.57,8.21,BEAM/2),
    (20,-5.64,7.18,.52,3.06,5.41,7.13,7.91,8.24),
    (30,-5.66,7.20,.47,2.61,4.62,6.29,7.46,8.00),
    (38,-5.67,7.41,.36,2.09,3.86,5.55,6.76,7.60),
    (48,-5.67,7.96,.29,1.41,2.76,4.34,5.61,6.79),
    (58,-5.53,8.57,.12,.68,1.72,3.09,4.26,5.77),
    (62,-7.54,8.8,.43,1.62,1.07,2.29,3.61,5.23),
    (65,-7.99,8.99,.72,2.32,2.28,1.86,3.22,4.81),
    (70,-8.60,9.32,.81,2.73,2.8,1.10,2.47,3.93),
    (72,-8.64,9.45,.81,2.75,2.76,.80,2.03,3.48),
    (74,-8.39,9.58,.80,2.53,1.69,.55,1.59,3.03),
    (75,-7.98,9.65,.83,2.19,.25,.44,1.45,2.81),
    (75.75,-.72,9.70,.03,.20,.53,1.17,1.89,2.65),
    (78,2.15,9.82,.03,.20,.48,1.0,1.54,2.13),
    (81,5.27,9.98,.03,.18,.37,.72,1.04,1.39),
    (84,8.34,10.14,.02,.11,.26,.40,.52,.66),
    (85.60,10.03,10.22,.004,.01,.03,.07,.11,.15),
    (HALF,10.229,10.245,0,0,0,0,0,0)
])
frames=PchipInterpolator(OFFSETS[:,0],OFFSETS[:,1:])
levels=np.array((0,.01,.08,.23,.49,.73,.99,1))
def section(z):
    lo,top,*w=frames(z)
    return lo,top,np.array([0,*w,w[-1]])
def deck(z):
    return float(frames(z)[1])
def side(z,y=None):
    lo,top,w=section(z)
    return float(w[-1] if y is None else np.interp((y-lo)/(top-lo),levels,w))

def build(emit):
    stations=np.unique(np.r_[OFFSETS[:,0],np.arange(-84,85,2.7)])
    star=[]
    for z in stations:
        a,b,w=section(z)
        star.append(np.stack((w,a+(b-a)*levels,np.full(len(w),z)),axis=1))
    star=np.asarray(star)
    port=star*[-1,1,1]
    wall=[];walk=[]
    for s,rev in ((star,False),(port,True)):
        for a,b in zip(s,s[1:]):
            for i in range(len(a)-1):
                faces=[(a[i],a[i+1],b[i+1]),(a[i],b[i+1],b[i])]
                wall.extend([(x,z,y) for x,y,z in faces] if rev else faces)
    for i in range(len(star)-1):
        a,b=port[i,-1],port[i+1,-1];c,d=star[i+1,-1],star[i,-1]
        walk.extend([(a,b,c),(a,c,d)])
    for i in range(len(levels)-1):
        a,b=port[0,i:i+2];d,c=star[0,i:i+2]
        wall.extend([(a,b,c),(a,c,d)])
    shell={1:panels._surface(wall),4:panels._surface(walk,True)}
    # Both sides share an atlas but have separate paint. The UV split follows
    # the shell before it is divided into damage panels and at the keel.
    skin=shell[1]
    starboard=skin[:,:,0].mean(axis=1)>0
    skin[:,:,7]=.5*(skin[:,:,7]+starboard[:,None])
    panels._smooth_skin(shell[1])
    panels.split_hull(emit,shell)


def marks(emit):
    for sign,side_name in ((-1,'port'),(1,'starboard')):
        for label,z,y,w,h in [('Bow',73.0,6.55,6.9,2.85),('Quarter',-80.0,3.15,2.3,.96)]:
            triangles=[]
            for j in range(2):
                for i in range(24):
                    quad=[]
                    for du,dv in ((0,0),(1,0),(1,1),(0,1)):
                        u=(i+du)/24;v=(j+dv)/2
                        pz=z+sign*(u-.5)*w;py=y+(v-.5)*h
                        quad.append([sign*(side(pz,py)+.051),py,pz,sign,0,0,u,v])
                    for ids in ((0,1,2),(0,2,3)):
                        tri=np.array([quad[k] for k in ids])
                        n=np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3])
                        if n[0]*sign<0:tri=tri[[0,2,1]];n=-n
                        tri[:,3:6]=n/np.linalg.norm(n);triangles.append(tri)
            emit(label+' 993 '+side_name,(sign*side(z,y),y,z),20,np.array(triangles))

def finish_deck_uv(model):
    """Project the raised landing deck into the shared world-space deck map."""
    anchor,groups=model.items['Kidd structure Flight deck']
    faces=groups[8]
    world=faces[:,:,:3]+anchor
    on_top=(np.abs(world[:,:,1]-10.03)<.003).all(axis=1)
    on_top&=(np.abs(world[:,:,0])<=6.721).all(axis=1)
    on_top&=(faces[:,0,4]>.99)
    top=faces[on_top].copy()
    assert len(top)>=6, 'raised landing deck roof missing'
    top[:,:,6]=(world[on_top,:,0]+10)/20
    top[:,:,7]=(world[on_top,:,2]+87)/174
    groups[4]=np.concatenate([groups[4],top]) if 4 in groups else top
    groups[8]=faces[~on_top]


def hull_coat(rng,sign):
    w,h=4096,576
    z=(-87+(np.arange(w,dtype='f')+.5)*174/w)[None,:]
    y=(14-(np.arange(h,dtype='f')+.5)*24/h)[:,None]
    sheer=frames(np.clip(z[0],-HALF,HALF))[:,1].astype('f')[None,:]
    base=np.where((y<-.51)[:,:,None],[109,47,45],
                  np.where((y<.56)[:,:,None],[40,46,49],[143,154,160])).astype('f')
    # Fresh and older paint blend on individual plates. Stagger the seam
    # ends, retaining an uninterrupted sheer line at the deck edge.
    field=noise(rng,w,h,34,11)*2.1 + noise(rng,w,h,320,23)*1.32
    field+=noise(rng,w,h,w,h)*.86
    field+=3.8*np.exp(-((y-sheer+.20)/.32)**2)
    field-=2.2*np.exp(-((y-sheer+.52)/.13)**2)
    rows=[-9.60,-8.13,-6.66,-5.04,-3.42,-1.62,.65,2.13,3.55,5.13,6.70,8.20,9.85,11.38,13.10]
    for row,(bottom,top) in enumerate(zip(rows,rows[1:])):
        band=((y[:,0]>=bottom)&(y[:,0]<top))
        if not band.any(): continue
        zz=z[0];left=-91+4.0*(row%2)
        while left<88:
            right=left+rng.uniform(6.0,9.4)
            plate=(zz>=left)&(zz<right)
            field[np.ix_(band,plate)]+=rng.uniform(-1.65,1.65)
            if right<86:
                a=(zz-right)/.054
                bevel=-5.4*np.exp(-a*a)+2.7*np.exp(-((a-1.10)/.75)**2)
                field[band]+=bevel
            left=right
        field-=3.8*np.exp(-((y-bottom)/.041)**2)
        field+=1.9*np.exp(-((y-bottom-.049)/.039)**2)
    below=np.maximum(sheer-y,0)
    drainage=np.zeros((h,w),dtype='f')
    streaks=np.maximum(0,noise(rng,w,h,525,6)-.27)
    drainage+=streaks*(.28+np.exp(-below/1.82))
    # Weathering follows fairleads, the hawsepipe and drain apertures; each
    # side uses a separate seed. Waterline staining is irregular along Z.
    for station in (-82.2,-76.3,-69.4,-61.1,-48.3,-34.6,-21,-8.3,4.2,17.1,29.4,39.8,53.8,64.7,71.5,79.7):
        source=deck(station)-(.93 if station==79.7 else .33)
        drop=source-y
        drift=rng.uniform(-.12,.12); width=rng.uniform(.09,.19)
        runoff=np.exp(-((z-station-drift*np.maximum(drop,0))/(width+.045*np.maximum(drop,0)))**2)
        drainage+=runoff*(drop>=0)*np.exp(-np.maximum(drop,0)/rng.uniform(.72,1.48))*rng.uniform(1.7,3.0)
    salt=.52+.36*noise(rng,w,1,39,1)
    tideline=np.exp(-((y-(.21+salt*.13))/.36)**2)*(.55+np.maximum(0,noise(rng,w,h,285,14)))
    imagery=base+field[:,:,None]+drainage[:,:,None]*[-1.85,-3.15,-3.94]+tideline[:,:,None]*[3.5,4.3,3.7]
    img=Image.fromarray(np.uint8(imagery.clip(0,255))); d=ImageDraw.Draw(img)
    def xy(station,height):
        return (round((station+87)*w/174),round((14-height)*h/24))
    for station in (-80.6,-73.3,-58.1,-48.3,-34.6,-21,-8.3,4.2,17.1,29.4,43.2,53.8,61.1):
        cx,cy=xy(station,deck(station)-.27)
        d.rounded_rectangle((cx-3,cy-1,cx+3,cy+1),radius=1,fill=(76,86,91))
        d.line((cx-3,cy+2,cx+2,cy+2),fill=(160,168,170))
    font=ImageFont.truetype('DejaVuSans-Bold.ttf',7)
    for station in (-78.0,-7.2,65.0):
        # Put legible baseline pairs next to the narrow half-foot marks.
        for n in range(14,32):
            cy=(n-18)*.3048
            px,py=xy(station,cy)
            d.line((px,py,px+sign*(4 if n%2==0 else 2),py),fill=(218,222,215))
            if n%2==0:
                stamp=Image.new('L',(12,8)); sd=ImageDraw.Draw(stamp)
                sd.text((0,0),str(n),font=font,fill=225,anchor='lt')
                if sign<0:stamp=stamp.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                img.paste((214,218,212),(px+6 if sign>0 else px-17,py-5),stamp)
    return img


def deck_coat(rng):
    # Both dimensions use exact deck UVs, so widths and circles measured in
    # ship metres project correctly even with different texel densities.
    w,h=768,4096
    x=(-10+(np.arange(w,dtype='f')+.5)*20/w)[None,:]
    z=(87-(np.arange(h,dtype='f')+.5)*174/h)[:,None]
    half=frames(np.clip(z[:,0],-HALF,HALF))[:,-1].astype('f')[:,None]
    edge=half-np.abs(x)
    nonskid=noise(rng,w,h,w,h)*1.75+noise(rng,w,h,23,105)*1.9+noise(rng,w,h,9,37)*1.1
    # The runners are laid lengthwise between lighter, worn seams. Stagger
    # ends and vary coating tone by panel so the deck reads as steel.
    for centre in np.arange(-8.1,9,1.18):
        broad=np.abs(x-centre)<.568
        bounds=np.r_[-89,np.sort(rng.uniform(-85,85,11)),89]
        for lo,hi in zip(bounds,bounds[1:]):
            row=((z[:,0]>lo)&(z[:,0]<=hi))
            nonskid[np.ix_(row,broad[0])]+=rng.uniform(-2.2,2.2)
            near=np.abs(z[:,0]-lo)<.027
            nonskid[np.ix_(near,broad[0])]-=3.0
        nonskid+=1.9*np.exp(-((x-centre-.59)/.039)**2)
    # Main-deck access lanes narrow towards the bow and pass outboard of
    # heavy fittings. Stop before the chain lead where there is no walkway.
    lane=(edge>.38)&(edge<1.38)&(z<71.5)&(z>-83.3)
    nonskid+=np.where(lane,4.1,0)-np.where((edge>.16)&(edge<.34),2.6,0)
    landing=(z<-29.6)&(z>-51.58)&(np.abs(x)<6.72)
    nonskid-=np.where(landing,4.0,0)
    walkoff=np.exp(-((np.abs(x)-1.44)/.41)**2-((z+41.57)/3.12)**2)
    nonskid-=3.6*walkoff
    deck=np.uint8(np.clip([67,76,81]+nonskid[:,:,None],0,255))
    img=Image.fromarray(deck);d=ImageDraw.Draw(img)
    def xy(px,pz):return ((px+10)*w/20,(87-pz)*h/174)
    def line(points,col,width):
        d.line([xy(px,pz) for px,pz in points],fill=col,width=width)
    def bounds(cx,cz,rx,rz):return (xy(cx-rx,cz+rz),xy(cx+rx,cz-rz))
    perim=(159,163,151)
    for s in (-1,1):
        for lo,hi in [(-83.3,-67.6),(-58.3,-51.8),(33.7,61.8),(62.3,71.4)]:
            for a in np.arange(lo,hi,2.05):
                b=min(a+1.12,hi)
                line([(s*(side(a)-1.39),a),(s*(side(b)-1.39),b)],perim,2)
        for z0 in (-83.3,-78.2,46.6,61.3):
            cx=s*(3.92 if z0<0 else 3.42)
            # Replaceable hatch surrounds and lighter worn access corners.
            d.rounded_rectangle(bounds(cx,z0,.57,.97),radius=4,outline=(103,111,113),width=2)
            for sx in (-1,1):
                line([(cx+sx*.65,z0+.89),(cx+sx*.65,z0+1.07),(cx+sx*.39,z0+1.07)],perim,2)
        for cy in (-81.2,67.25):
            cx=s*(2.15 if cy<0 else 1.45)
            d.rounded_rectangle(bounds(cx,cy,1.04,1.32),radius=7,outline=(109,116,112),width=2)
        for factor in (-1,1):
            line([(s*1.41+factor*.26,68.6),(s*1.02+factor*.26,75.2),(s*.71+factor*.24,80.8)],(91,96,98),2)
        # Recessed tie-down points match the raised landing strip.
        for x0 in (2.65,4.80):
            for z0 in (-49.0,-46.4,-43.8,-41.2,-38.6,-36.0,-33.4):
                cx=s*x0
                d.ellipse(bounds(cx,z0,.11,.11),fill=(88,95,96))
                d.ellipse(bounds(cx,z0,.073,.073),fill=(52,61,64))
                line([(cx-.05,z0),(cx+.05,z0)],(105,111,109),1)
    for z0,rad in [(38.20,4.25),(54.18,4.42),(-60.37,4.25),(-72.5,4.42)]:
        d.ellipse(bounds(0,z0,rad,rad),outline=(150,81,69),width=3)
    return img


def paint(path):
    rng=np.random.default_rng(993)
    positive=hull_coat(rng,1);negative=hull_coat(rng,-1)
    w,h=positive.size
    atlas=Image.new('RGB',(w,h*2))
    atlas.paste(positive,(0,0));atlas.paste(negative,(0,h))
    atlas.save(path/'kidd-1.png')
    deck_coat(rng).save(path/'kidd-4.png')
    im=Image.new('RGBA',(768,320),(229,229,219,0));d=ImageDraw.Draw(im)
    font=ImageFont.truetype('DejaVuSans-Bold.ttf',287)
    for dx,dy,col in [(8,9,(39,47,51,255)),(0,0,(231,232,224,255))]:
        d.text((384+dx,155+dy),'993',font=font,anchor='mm',fill=col,stroke_width=1,stroke_fill=col)
    im.save(path/'kidd-20.png')
