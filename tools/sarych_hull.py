"""Fairing and finish of the 956. Drawn with 69 project units per reference unit.
The upper edge, keel, and offsets are independent curves, allowing a full bulb
and a fine entry without a visible wedge at the waterline."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from tico_hull import _Tear, _collider, _smooth_skin, _back
from orlan_hull import _curve

STERN, BOW, WATER = -77.86, 77.88, 0.
STATIONS = (STERN,-65,-52,-40,-27,-14,-1,12,25,39,53,66,BOW)
_sheer = _curve((STERN,4.95),(-72,4.83),(-66,4.71),(-58.,4.64),(-47,4.63),
    (-25,4.62),(-7,4.68),(8,4.72),(24.92,4.82),(25.08,7.53),(32,7.62),
    (40,7.69),(47,7.76),(57.5,8.31),(65,8.81),(71,9.43),(76,9.7),(BOW,9.7))
_beam = _curve((STERN,6.49),(-77.5,7.36),(-76.8,7.81),(-75.8,8.04),(-71,8.13),
    (-66,8.23),(-57,8.39),(-40,8.42),(-25,8.42),(-13,8.5),(-1,8.59),(9,8.59),
    (17,8.55),(25,8.22),(32,7.94),(40,7.44),(47,6.89),(57.5,5.69),
    (65,4.36),(70,3.2),(73.5,2.38),(76,1.73),(77.31,1.12),(77.8,.52),(BOW,0.))
_keel = _curve((STERN,4.69),(-77.41,2.8),(-76.95,0),(-76.7,-.97),
    (-71.6,-1.40),(-66.8,-1.95),(-61,-3.39),(-58.2,-5.24),(51.2,-5.24),
    (54.5,-5.5),(60.8,-7.36),(62.8,-7.60),(64.5,-7.38),(65.5,-6.32),
    (66.,-5.58),(66.37,-3.),(66.67,0),(68.21,2.42),(72.3,5.82),(76,8.14),(BOW,9.7))
_LOWER = np.array([0., .06, .18, .34, .50, .67, .85, 1.])
_SECTIONS=np.array([
    [-76.95,  .8,1.1,2.07,3.12,4.37,5.18,5.48],
    [-76.7,  1.2,1.8,3.92,4.95,5.42,5.62,5.97],
    [-71.6,  .99,1.9,5.84,6.95,7.26,7.46,7.61],
    [-66.8,  .84,1.3,4.54,6.93,7.50,7.73,7.94],
    [-61.,   .6,.93,2.6,4.54,6.84,7.74,7.97],
    [-58.2, .38,.62,.94,1.87,5.48,7.62,7.98],
    [-51.3, .67,1.14,2.03,4.27,6.42,7.89,8.05],
    [-38.,  .48,2.14,3.29,5.68,7.45,7.98,8.11],
    [-24.6,2.59,4.77,6.35,7.19,7.75,8.03,8.14],
    [-13.3,2.73,4.97,6.57,7.38,7.87,8.13,8.21],
    [-2.,  2.74,4.97,6.61,7.42,7.87,8.12,8.20],
    [6.1,  2.35,4.71,6.30,7.13,7.53,7.87,8.00],
    [14.3, 2.12,4.23,5.60,6.37,6.97,7.25,7.48],
    [23.,  1.7,3.65,4.78,5.60,6.05,6.47,6.84],
    [32.,  1.5,2.97,3.93,4.62,5.11,5.44,5.81],
    [40.,  1.1,2.44,3.18,3.76,4.20,4.51,4.79],
    [47.,  1.04,1.9,2.35,2.70,2.94,3.21,3.46],
    [54.5,  .81,1.6,1.9,1.97,1.98,2.04,2.13],
    [60.8, 1.10,1.74,1.47,.96,.89,.93,1.04],
    [62.8, 1.08,1.71,1.47,.86,.54,.56,.67],
    [64.5, 1.00,1.35,1.12,.48,.34,.29,.35],
    [65.5,  .51,.79,.60,.25,.19,.17,.19],
    [66.,   .22,.33,.31,.16,.13,.12,.12],
    [66.37, .08,.12,.09,.07,.07,.05,.06],
    [66.67, 0.,0.,0.,0.,0.,0.,0.],
])
_offsets=PchipInterpolator(_SECTIONS[:,0],_SECTIONS[:,1:],axis=0)
_flare=_curve((STERN,.71),(-72,.92),(-35,.8),(6,1.07),(23,1.12),(25,1.19),
              (45,1.45),(63,1.76),(72,1.42),(BOW,1.31))

def deck(z):
    return float(_sheer(z))

def width(z):
    return float(_beam(z))

def side_x(z, y):
    """Half-section at local height y for placing accessories."""
    bottom = float(_keel(z))
    if y >= deck(z):
        return width(z)
    if y < bottom:
        return 0.
    offsets = _offsets(np.clip(z, -76.95, 66.67))
    if y < 0:
        t = 1.-y/bottom
        return float(PchipInterpolator(_LOWER, np.r_[0., offsets])(t))
    knee = max(bottom, 0.)
    t = (y-knee)/(deck(z)-knee)
    start = min(width(z), offsets[-1])
    if z <= -76.95:
        start = min(width(z)*.89, 5.48)
    return float(start+(width(z)-start)*t**float(_flare(z)))


def transom_z(y):
    """Stern overhang at the given height. For paint and exterior fittings."""
    from scipy.optimize import brentq
    return STERN if y >= _keel(STERN) else brentq(lambda z:_keel(z)-y,STERN,-76.95)


def _section(z):
    bottom, top = float(_keel(z)), deck(z)
    section = [(0., bottom, z)]
    rows = np.array([.012, .06, .115, .18, .34, .5, .67, .85, 1.])
    if bottom < 0:
        ys = bottom*(1.-rows)
        offsets = _offsets(z)
        xs = PchipInterpolator(_LOWER, np.r_[0., offsets])(rows)
        section.extend((x, y, z) for x, y in zip(xs, ys))
    else:
        # The underside of the overhanging transom is a broad, flat plate.
        base = side_x(z, bottom)
        section.extend((base*t, bottom, z) for t in rows)
    knee = max(0., bottom)
    for t in (.12, .29, .47, .66, .84, 1.):
        y = knee+(top-knee)*t
        section.append((side_x(z,y), y, z))
    return np.asarray(section)


def _paint_uv(triangles, surface):
    pts = np.asarray(triangles)
    a, b, c = pts.transpose(1, 0, 2)
    normals = np.cross(b-a, c-a)
    lengths = np.linalg.norm(normals, axis=1)
    keep = lengths > 1e-8
    pts = pts[keep]
    faces = np.empty((*pts.shape[:2], 8))
    faces[:, :, :3] = pts
    faces[:, :, 3:6] = (normals[keep]/lengths[keep, None])[:, None, :]
    x, y, z = pts.transpose(2, 0, 1)
    # Opposite sides have their own painted bands so the pennant is legible
    # from both directions without a raised decal or an extra draw call.
    if surface == 'walk':
        u, v = (x+10)/20, (z+80)/160
    elif surface == 'transom':
        u, v = (x+80)/160, (y+10)/48
    elif surface == 'port':
        u, v = (z+80)/160, (y+10)/48+.5
    else:
        u, v = (80-z)/160, (y+10)/48
    faces[:, :, 6] = u
    faces[:, :, 7] = v
    return faces


def _loft():
    samples=np.r_[np.linspace(STERN,-76.95,6),np.arange(-76,58,2.4),
                  np.arange(58,77.5,.57),_beam.x,_sheer.x,_keel.x]
    stations=np.unique(samples.round(5))
    right = np.array([_section(z) for z in stations])
    left = right*[-1., 1., 1.]
    skin = []
    for side, rings in [('port',left), ('starboard',right)]:
        facets = []
        for a,b in zip(rings, rings[1:]):
            for k in range(len(a)-1):
                facets.extend(((a[k], a[k+1], b[k+1]), (a[k], b[k+1], b[k])))
        if side == 'port':
            facets = [(a,c,b) for a,b,c in facets]
        skin.append(_paint_uv(facets, side))
    walking = []
    for i in range(len(stations)-1):
        a,b = left[i,-1], left[i+1,-1]
        c,d = right[i+1,-1], right[i,-1]
        walking.extend([(a,b,c),(a,c,d)])
    # Match the transverse row of keel vertices as well as both side rings.
    # A fan avoids T-junctions where the sloped bottom meets the flat stern.
    boundary = np.vstack([left[0],right[0,-1:0:-1]])
    pivot = np.array([0., .5*(deck(STERN)+float(_keel(STERN))), STERN])
    transom = [(pivot,a,b) for a,b in zip(boundary, np.roll(boundary,-1,axis=0))]
    skin.append(_paint_uv(transom,'transom'))
    plating = np.concatenate(skin)
    _smooth_skin(plating)
    return {1: plating, 4: _paint_uv(walking,'walk')}


def _tears():
    rng = np.random.default_rng(956)
    z = np.linspace(-80., 80., 91)
    center = rng.uniform(-.55, .55, len(z)) + .31*np.sin(.39*z)
    center *= np.clip((77-np.abs(z))/11, 0, 1)
    longitudinal = _Tear(0, z, center, .012)
    transverse = []
    y = np.linspace(-8., 10.1, 17)
    for station in STATIONS[1:-1]:
        rough = rng.uniform(-.78, .78, len(y)) + y*rng.uniform(-.055, .055)
        lean = rng.choice((-1, 1))*rng.uniform(.076, .13)
        transverse.append(_Tear(2, y, station+rough, lean))
    return longitudinal, transverse


def _cut_faces(cuts):
    # The raw cap sweep can produce vanishingly thin triangles where exactly
    # adjacent edges meet two rows. Cull them symmetrically before the move to
    # separate float32 origins, so neither copy collapses or flips in game.
    faces=np.concatenate(cuts)
    a,b,c=faces[:,:,:3].transpose(1,0,2)
    span=np.max([np.linalg.norm(edge,axis=1) for edge in (b-a,c-a,c-b)],axis=0)
    return faces[np.linalg.norm(np.cross(b-a,c-a),axis=1)>2.e-6*span]


def split_hull(add):
    """Emit 24 independent hull plates with shared cuts and convex proxies."""
    shell = _loft()
    longitudinal, transverse = _tears()
    last_caps, last_edges = None, []
    for index in range(len(STATIONS)-1):
        next_edges, contour = [], []
        section = {}
        if index < len(transverse):
            tear = transverse[index]
            for material, faces in shell.items():
                section[material], shell[material] = tear.split(faces, contour)
            next_caps = longitudinal.split(tear.cap(contour), next_edges)
        else:
            section = shell
            next_caps = None
        contour = last_edges + next_edges
        skins = {mat: longitudinal.split(mesh, contour) for mat, mesh in section.items()}
        center = longitudinal.cap(contour)
        for side, label in enumerate(('port', 'starboard')):
            cuts = [center if side == 0 else _back(center)]
            if last_caps is not None:
                cuts.append(_back(last_caps[side]))
            if next_caps is not None:
                cuts.append(next_caps[side])
            name = f'{label} {index:02d}'
            skin = skins[1][side]
            xyz = skin[:, :, :3].reshape(-1, 3)
            pivot = (xyz.min(axis=0)+xyz.max(axis=0)) / 2
            for material, pair in skins.items():
                add('Hull '+name, pivot, material, pair[side])
            add('Hull '+name, pivot, 100, _cut_faces(cuts))
            add('Plate collider '+name, pivot, 101, _collider(skin, cuts))
        last_caps, last_edges = next_caps, next_edges


def _side(rng,sign):
    from PIL import Image,ImageDraw,ImageFont
    from tico_textures import noise
    w,h=4096,512
    z=((np.arange(w)[None,:]+.5)*160/w-80)*sign
    y=14-(np.arange(h)[:,None]+.5)*24/h
    edge=_sheer(np.clip(z,STERN,BOW))-y
    paint=np.where((y<-.24)[:,:,None],[131,53,47],
          np.where((y<.31)[:,:,None],[208,214,209],[127,144,153]))
    rngs=noise(rng,w,h,840,9)
    tone=1.5*noise(rng,w,h,w,h)+2.25*noise(rng,w,h,71,20)+1.76*rngs
    row=np.floor((y-.31)/1.44)
    stagger=np.mod(z+row*2.15,6.84)
    seam=np.mod(y-.31,1.44)
    tone-=8.*((stagger<.044)|(seam<.05))
    tone+=4.*(((stagger>=.044)&(stagger<.088))|((seam>=.05)&(seam<.1)))
    tone-=9*np.exp(-np.abs(y+.33)*3.1)+19*np.exp(-np.abs(edge-.07)*6.5)
    streaks=np.maximum(0,rngs-.4)**1.65*(.35+np.exp(-abs(y-.38)*1.3)+1.4*np.exp(-abs(edge)*.49))
    for loc in rng.uniform(-77.,76.,152):
        sl=np.s_[:,round((80+loc*sign)*w/160)-17:round((80+loc*sign)*w/160)+18]
        streaks[sl]+=rng.uniform(1,5.3)*np.maximum(0,1-np.abs(edge[sl]-.15)/rng.uniform(1.,4.))*np.exp(-((z[sl]-loc)/rng.uniform(.04,.18))**2)
    color=paint+tone[:,:,None]+streaks[:,:,None]*[-1.4,-5.7,-8.7]
    panel=Image.fromarray(np.uint8(color.clip(0,255)))
    d=ImageDraw.Draw(panel)
    def xy(z,y):
        return round((80+z*sign)*w/160),round((14-y)*h/24)
    for z in (-73.4,-69,-63.7,-55.1,-48.3,-43,-35.1,-30,-24,-17.4,-14,-6,2,9,16,24,30,37,44,51,55,61,65,68):
        x,y=xy(z,deck(z)-.31)
        d.rounded_rectangle((x-7,y-3,x+7,y+3),radius=3,fill=(56,65,68),outline=(160,170,174))
    for level,zs in [(3.12,[-69,-61,-55,-52,-49,-46.5,-43,-40,-36,-20,-16,-11,-8,-5,2,5,11,14,25.9,28,30.5,33.2,35,37]),
                     (5.83,[27,30.1,32,34.3,36.4,39,40.5,43,44.6,46.6,57.5,60,62.5,65,67.5])]:
        for z in zs:
            x,y=xy(z,level)
            d.ellipse((x-6,y-5,x+6,y+5), fill=(44,61,69),outline=(166,180,185))
            d.arc((x-6,y-5,x+6,y+5),180,352,fill=(69,76,79),width=2)
            d.line((x-2,y-1,x+1,y-2),fill=(83,113,124))
    for z in (-68,-21.6,4.6,42,61.8):
        for j in range(19):
            x,y=xy(z,.42+j*.18)
            d.line((x,y,x+(8 if j%5==0 else 4)*sign,y),fill=(231,235,226))
    for z in (-57.6,-26.4,-3.1,8.5,18.3,44.2):
        x,y=xy(z,2.96)
        d.rounded_rectangle((x-13,y-8,x+13,y+8),2,(49,63,69),(176,187,190))
        for t in range(-5,7,3):
            d.line((x-11,y+t,x+11,y+t),(110,130,140))
    for z,level,w0,h0 in ((51.7,4.54,169,66),(-64.7,2.28,71,30)):
        x,y=xy(z,level)
        mark=Image.new('L',(600,260))
        ImageDraw.Draw(mark).text((300,129),'753',font=ImageFont.truetype('DejaVuSans-Bold.ttf',274),anchor='mm',fill=255)
        mark=mark.crop(mark.getbbox()).resize((w0,h0),Image.Resampling.LANCZOS).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        for t,c in [(3,(51,61,64)),(0,(233,235,226))]:
            left=x-w0//2+t
            top=y-h0//2+t
            panel.paste(c,(left,top,left+w0,top+h0),mark)
    return panel

def textures():
    from PIL import Image,ImageDraw
    from tico_textures import noise,ASSETS
    rng=np.random.default_rng(956)
    sides=Image.new('RGB',(4096,1024))
    sides.paste(_side(rng,1),(0,0))
    sides.paste(_side(rng,-1),(0,512))
    sides.save(ASSETS/'sarych-1.png',compress_level=7)
    w,h=512,4096
    x=(np.arange(w)[None,:]+.5)*20/w-10
    z=80-(np.arange(h)[:,None]+.5)*160/h
    left=_beam(np.clip(z,STERN,BOW))-np.abs(x)
    tone=2.7*noise(rng,w,h,w,h)+2.1*noise(rng,w,h,21,148)+1.6*noise(rng,w,h,8,17)
    seam=np.mod(x+1.9,2.06)
    weld=np.mod(z+np.floor((x+1.9)/2.06)*2.46,6.84)
    tone-=8.*((seam<.044)|(weld<.044))
    tone+=3.*(((seam>.044)&(seam<.088))|((weld>.044)&(weld<.088)))
    tone-=15*np.exp(-left.clip(min=0)/.32)
    rgb=np.where((left<.21)[:,:,None],[96,74,68],[155,82,65])+tone[:,:,None]
    panel=Image.fromarray(np.uint8(rgb.clip(0,255)))
    d=ImageDraw.Draw(panel)
    def xy(x,z):
        return round((10+x)*w/20),round((80-z)*h/160)
    for sign in (-1,1):
        for a,b in [(-77,24.9),(25.1,76.4)]:
            d.line([xy(sign*(width(v)-.57),v) for v in np.arange(a,b,.23)],(209,197,173),3)
        for z0 in np.arange(-76,74,1.62):
            x0=sign*(width(z0)-.89)
            d.line([xy(x0,z0),xy(x0,z0+.52)],(191,153,119),2)
    for z0 in (-57,48.5):
        d.ellipse((xy(-4.42,z0+4.42),xy(4.42,z0-4.42)),outline=(200,170,147),width=2)
    panel.save(ASSETS/'sarych-4.png',compress_level=7)

if __name__=='__main__':
    textures()
