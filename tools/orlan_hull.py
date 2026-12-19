"""Orlan • hand-faired, split watertight shell and procedural coatings in metres."""
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from tico_hull import _Tear, _collider, _smooth_skin, _back

STERN, BOW, WATER = -125.5, 125.5, 0.
STATIONS = (STERN, -103, -84, -67, -46, -23, -2, 20, 42, 64, 83, 103, BOW)


def _curve(*controls):
    return PchipInterpolator(*np.asarray(controls, float).T)


# A short rise just ahead of the hangar, a long low waist and a second
# raised forecastle. The sheer and the breadth are independent of the draft.
_sheer = _curve((STERN, 6.42), (-107, 6.24), (-86, 6.24), (-82.5, 8.90),
                (-32, 8.90), (-2, 9.0), (23, 9.18), (45, 9.36), (57, 9.68),
                (69.8, 10.02), (70.1, 12.68), (90, 13.42), (106, 14.09),
                (BOW, 14.86))
_beam = _curve((STERN, 8.50), (-124, 9.84), (-122, 11.84), (-120, 12.68),
               (-107, 13.53), (-94, 13.92), (-86, 14.19), (-58, 14.25),
               (12, 14.25), (45, 14.14), (56, 13.40), (68, 12.71),
               (80, 11.34), (90, 9.93), (98, 8.54), (106, 6.89),
               (114, 4.86), (121, 2.18), (124.6, .84), (BOW, 0.))


def deck(z):
    return float(_sheer(z))


def width(z):
    """Half the deck breadth at longitudinal station z."""
    return float(_beam(z))


# The underbody stations encode breadth at normalized heights between
# the curved keel and the static waterline. The forward rows explicitly
# describe the shoulders of the bulb, independent of the flare above it.
_keel = _curve((STERN, 5.94), (-124, 4.93), (-122, 1.99), (-120.6, 0),
               (-118, -2.05), (-116, -3.08), (-108, -4.01), (-101, -5.15),
               (-96, -8.03), (-93, -8.51), (-72, -8.56), (70, -8.56),
               (84, -8.47), (90, -8.93), (98, -10.0), (103, -10.3),
               (106, -10.15), (108, -9.60), (109, -8.24), (109.4, -6.5),
               (109.55, -3.75), (109.8, 0), (111, 3.14), (116, 7.79),
               (121, 11.59), (124.6, 13.93), (BOW, 14.86))

_LOWER = np.array([0., .06, .18, .34, .50, .67, .85, 1.])
_SECTIONS = np.array([
    # z        turn of bilge       shoulders            at water
    [-120.6,   1.5,  3.0,  4.7,  6.05,  6.85,  7.47,  7.9],
    [-119,     3.2,  5.3,  7.7,  8.67,  9.41, 10.02, 10.33],
    [-116,     3.8,  7.8, 10.4, 11.28, 11.57, 11.84, 11.98],
    [-109,     3.0,  6.7, 10.6, 11.89, 12.22, 12.53, 12.71],
    [-102,     1.5,  6.6, 10.9, 12.02, 12.49, 12.89, 13.08],
    [ -96,      .8,  1.1,  4.2, 11.51, 12.45, 13.00, 13.25],
    [ -84,     1.3,  2.4, 10.8, 12.31, 12.87, 13.26, 13.48],
    [ -74,     2.2,  7.8, 11.8, 12.56, 13.02, 13.38, 13.56],
    [ -60,     7.1, 10.9, 12.2, 12.73, 13.10, 13.39, 13.58],
    [ -44,     9.3, 11.5, 12.3, 12.88, 13.14, 13.41, 13.65],
    [   0,    10.1, 11.6, 12.5, 12.95, 13.22, 13.49, 13.71],
    [  20,     9.2, 11.1, 11.8, 12.36, 12.89, 13.17, 13.39],
    [  40,     7.0,  9.1, 10.0, 10.82, 11.51, 12.01, 12.48],
    [  50,     6.1,  7.7,  8.8,  9.66, 10.28, 10.93, 11.34],
    [  60,     4.5,  6.1,  7.2,  8.10,  8.73,  9.28,  9.71],
    [  70,     3.1,  4.7,  5.7,  6.46,  7.15,  7.54,  7.9],
    [  80,     2.5,  3.8,  4.2,  4.63,  5.08,  5.42,  5.77],
    [  90,     2.3,  3.2,  3.3,  3.16,  3.15,  3.43,  3.64],
    [  98,     2.1,  3.0,  3.3,  2.85,  1.92,  1.91,  1.95],
    [ 103,     1.9,  2.9,  3.3,  2.93,  1.47,   .92,  1.02],
    [ 107,     1.7,  2.8,  3.2,  2.81,   .65,   .37,   .41],
    [ 108,     1.4,  2.5,  3.0,  2.60,   .58,   .25,   .29],
    [ 109,     1.2,  2.3,  2.2,   .76,   .25,   .13,   .12],
    [ 109.4,    .3,   .5,   .5,   .12,   .08,   .06,   .05],
    [ 109.8,    .0,   .0,   .0,   .00,   .00,   .00,   .00],
])
_offsets = PchipInterpolator(_SECTIONS[:, 0], _SECTIONS[:, 1:], axis=0)
_flare = _curve((STERN, .55), (-110, .58), (-72, .72), (8, .91), (55, 1.08),
                (78, 1.17), (95, 1.52), (106, 1.85), (115, 1.48), (BOW, 1.19))


def side_x(z, y):
    """Half-section at local height y for placing accessories."""
    bottom = float(_keel(z))
    if y >= deck(z):
        return width(z)
    if y < bottom:
        return 0.
    offsets = _offsets(np.clip(z, -120.6, 109.8))
    if y < 0:
        t = 1.-y/bottom
        return float(PchipInterpolator(_LOWER, np.r_[0., offsets])(t))
    knee = max(bottom, 0.)
    t = (y-knee)/(deck(z)-knee)
    start = min(width(z), offsets[-1])
    if z <= -120.6:
        start = min(width(z)*.89, 7.9)
    return float(start+(width(z)-start)*t**float(_flare(z)))


def transom_z(y):
    """Station of the stern centerline at height y."""
    from scipy.optimize import brentq
    if y >= _keel(STERN):
        return STERN
    return brentq(lambda z: float(_keel(z))-y, STERN, -96.)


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
        u, v = (x+16)/32, (z+128)/256
    elif surface == 'transom':
        u, v = (x+54)/256, (y+12)/64
    elif surface == 'port':
        u, v = (z+128)/256, (y+12)/64+.5
    else:
        u, v = (128-z)/256, (y+12)/64
    faces[:, :, 6] = u
    faces[:, :, 7] = v
    return faces


def _loft():
    # Keep extra rings around the rises, the ends and the round forward bulb.
    samples = np.r_[np.linspace(STERN, -120.6, 6), np.arange(-119, -91, 2.),
                    np.arange(-91, 69, 4.), np.linspace(-86, -82.5, 4),
                    69.8, 70.1, np.arange(71, 108.5, 2.),
                    108.5, 108.8, 109., 109.2, 109.4, 109.55, 109.8,
                    np.arange(110, 125.5, 1.), 124.6, BOW,
                    _beam.x, _sheer.x, _keel.x]
    from orlan_cells import recess, GN, FT
    from orlan_bow import inset
    stations = np.unique(np.r_[samples.round(5), GN[:2], 47.85, FT[:2],
                               72.08, 78.23, 79.67, 80.5])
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
        stitch = inset if 69.8 <= stations[i] < 80.5 else recess
        walking.extend(stitch(stations,left,right,i))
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
    rng = np.random.default_rng(1144800)
    z = np.linspace(-128., 128., 113)
    center = rng.uniform(-.88, .88, len(z)) + .31*np.sin(.39*z)
    center *= np.clip((124-np.abs(z))/11, 0, 1)
    longitudinal = _Tear(0, z, center, .012)
    transverse = []
    y = np.linspace(-11.35, 15.65, 17)
    for station in STATIONS[1:-1]:
        rough = rng.uniform(-.98, .98, len(y)) + y*rng.uniform(-.055, .055)
        lean = rng.choice((-1, 1))*rng.uniform(.076, .13)
        transverse.append(_Tear(2, y, station+rough, lean))
    return longitudinal, transverse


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
            add('Hull '+name, pivot, 100, np.concatenate(cuts))
            add('Plate collider '+name, pivot, 101, _collider(skin, cuts))
        last_caps, last_edges = next_caps, next_edges


def _pennant(panel, px, py):
    """Stencil the hull number from chamfered strokes with a dark offset."""
    from PIL import Image, ImageDraw
    w, h = 132, 59
    scale = 4
    mask = Image.new("L", (scale*w, scale*h))
    draw = ImageDraw.Draw(mask)

    def cut(x, y, dx, dy, c, val):
        contour = [(x+c,y), (x+dx-c,y), (x+dx,y+c), (x+dx,y+dy-c),
                   (x+dx-c,y+dy), (x+c,y+dy), (x,y+dy-c), (x,y+c)]
        draw.polygon([(round(scale*u), round(scale*v)) for u,v in contour], fill=val)

    # Both UV strips face away from the ship space +X camera orientation.
    # Reverse the stencil order so the port and starboard views each read 800.
    for i,x in enumerate((88,45,2)):
        if not i:
            for y in (1, 26):
                cut(x,y,36,29,5.9,255)
                cut(x+8,y+6.6,20,15.6,2.4,0)
        else:
            cut(x,1,36,54,6.7,255)
            cut(x+8,7.6,20,40.8,2.8,0)
    mask = mask.resize((w,h), Image.Resampling.LANCZOS)
    for dx,dy,col in [(2,2,(44,53,56)),(0,0,(233,234,222))]:
        panel.paste(col, (px+dx-w//2, py+dy-h//2,
                          px+dx+w-w//2, py+dy+h-h//2), mask)


def _paint_side(rng, sign):
    from PIL import Image, ImageDraw
    from tico_textures import noise
    w,h = 4096,512
    z = ((np.arange(w)[None,:]+.5)/16-128)*sign
    y = 20-(np.arange(h)[:,None]+.5)/16
    edge = _sheer(np.clip(z,STERN,BOW))
    vertical = edge-y
    paint = np.where((y<-.33)[:,:,None],[126,52,48],
                     np.where((y<.38)[:,:,None],[212,216,207],[127,144,153]))
    # Thin, staggered plate seams, subtle oil-canning and light runoff.
    row = np.floor((y-.38)/1.70)
    joints = np.mod(z+row*2.08, 7.24)
    seam = np.mod(y-.38, 1.70)
    tone = 1.7*noise(rng,w,h,w,h) + 2.6*noise(rng,w,h,72,17)
    tone += 1.9*noise(rng,w,h,830,11) + 1.83*noise(rng,w,h,43,5)
    tone -= 8.*((joints<.062)|(seam<.062))
    tone += 4.*(((joints>=.062)&(joints<.124))|((seam>=.062)&(seam<.124)))
    tone -= 11*np.exp(-np.abs(y+.45)*2.1)
    tone -= 24*np.exp(-np.abs(vertical-.12)*5.5)
    tone -= 11*np.exp(-np.abs(y-6.25)*8.5)*((z>-84)&(z<46))
    streaks = np.maximum(0,noise(rng,w,h,590,7)-.45)**1.8
    streaks *= .3+np.exp(-abs(y-.38)*1.3)+1.4*np.exp(-np.abs(vertical)*.49)
    for loc in rng.uniform(-122,117,166):
        ix = round((128+loc*sign)*16)
        strip = np.s_[:,ix-10:ix+11]
        runoff = np.maximum(0,1-np.abs(vertical[strip]-.15)/rng.uniform(1.,5.))
        streaks[strip] += (rng.uniform(.9,5.)*runoff *
                           np.exp(-((z[strip]-loc)/rng.uniform(.04,.18))**2))
    color = paint+tone[:,:,None]+streaks[:,:,None]*[-1.4,-5.7,-8.7]
    panel = Image.fromarray(np.uint8(color.clip(0,255)))
    d = ImageDraw.Draw(panel)

    def xy(z, y):
        return round((128+z*sign)*16), round((20-y)*16)

    # Aft gallery recess, with ribs, knee rails and a shadowed ceiling.
    lo,hi = sorted([xy(-118.4,0)[0],xy(-95.8,0)[0]])
    top,bot = xy(0,5.55)[1], xy(0,3.98)[1]
    d.rounded_rectangle((lo-2,top-2,hi+2,bot+2), radius=5,
                        fill=(67,79,85), outline=(169,176,177))
    d.rounded_rectangle((lo,top,hi,bot), radius=3, fill=(37,44,49))
    for k in range(9):
        x1 = lo+round((hi-lo)*k/9)
        x2 = lo+round((hi-lo)*(k+1)/9)
        d.rectangle((x1+4,top+7,x2-2,bot-3),fill=(59,69,75))
        d.line([(x1+7,top+2),(x1+2,top+8),(x1+2,bot)],fill=(102,118,124),width=2)
        d.line([(x1+1,top+2),(x1+1,bot)],fill=(146,155,158))
    for delta in (5,10):
        d.line([(lo+1,bot-delta),(hi-1,bot-delta)],fill=(128,142,148))
    # Rows of portholes at the two visible decks. Use the same positions on
    # both sides except for minor variations of reflected light.
    positions = [
        ([-91.6,-86.05,-83.12,-80.28,-77.92,-75.1,-72.35,-69.98,-68.05,
          -65.32,-63.17,-60.,15.51,19.82,22.17,42.01,44.58],5.14),
        ([-81.8,-79.1,-77.21,-74.84,-73.03,-69.49,-67.59,-64.54,-61.61,-59.28,
          -56.52,-53.71,-51.87,-44.85,-43.47,-40.74,-39.32,-6.91,-3.77,-.27,
          2.21,3.92,7.58,9.37,11.74,26.06,28.85,32.31,34.09,37.39,40.73,
          42.64,45.07,49.19],8.05)]
    for zs,height in positions:
        for location in zs:
            x,y0 = xy(location,height)
            d.ellipse((x-4,y0-4,x+4,y0+4), fill=(71,81,87),outline=(168,177,177))
            d.ellipse((x-3,y0-3,x+3,y0+3), fill=(34,46,54),outline=(78,91,97))
            d.line([(x-2,y0-1),(x,y0-2)], fill=(110,129,138))
            d.arc((x-4,y0-4,x+4,y0+4),195,345,fill=(60,72,77))
    # A port in the waist, flat inspection doors and ventilator grilles.
    for loc,height,breadth,depth in [(-52.15,4.52,8.52,2.19),(-19.1,4.76,2.8,1.9),
                                     (32.46,4.68,2.39,1.94)]:
        x,y0 = xy(loc,height)
        l,t,r,b = x-round(breadth*8), y0-round(depth*8), x+round(breadth*8), y0+round(depth*8)
        d.rounded_rectangle((l,t,r,b), radius=2, outline=(62,73,78), width=2)
        d.line([(l+2,b-2),(r-2,b-2)], fill=(178,188,188))
        for p in (l+4,l+8,r-4,r-8):
            d.line([(p,t+3),(p,b-3)],fill=(103,119,128))
        for p in np.linspace(l+8,r-8, max(2,round(breadth/1.6))):
            d.rectangle((p-2,t-2,p+2,t+1),fill=(84,96,103))
    for loc in (-35.5,-31.85,-21.95,2.46,8.71,52.3,55.8):
        x,y0=xy(loc,4.78)
        d.rounded_rectangle((x-12,y0-9,x+12,y0+9),radius=2,fill=(53,65,68),outline=(164,172,174))
        for v in range(-6,8,3):
            d.line([(x-10,y0+v),(x+10,y0+v)],fill=(109,125,132))
    for loc in (-93.7, -4.7, 103.5):
        for j in range(21):
            x,y0 = xy(loc, .5+j*.20)
            d.line([(x,y0),(x+sign*(6 if j%5==0 else 3),y0)],
                   fill=(225,228,221),width=1)
    # A narrow highlight runs under the gunwale; scuppers interrupt the lip.
    for z0 in (-90.4, -84, -55.3, -46.6, -33.2, -15.1, -8.7, 5.2, 20.1,
               30.2, 43.5, 50.8, 63.2, 77.7, 88.6, 97.4, 105.2):
        x,y0 = xy(z0,deck(z0)-.36)
        d.rounded_rectangle((x-5,y0-2,x+5,y0+2), radius=2, fill=(55,66,73))
    _pennant(panel, *xy(89.8,7.25))
    return panel


def _paint_deck(rng):
    from PIL import Image, ImageDraw
    from tico_textures import noise
    w,h=512,4096
    x = (np.arange(w)[None,:]+.5)/16-16
    z = 128-(np.arange(h)[:,None]+.5)/16
    left = _beam(np.clip(z, STERN, BOW))-np.abs(x)
    tone = 2.8*noise(rng,w,h,w,h)+2.4*noise(rng,w,h,21,148)
    tone += 1.7*noise(rng,w,h,8,17)
    seam = np.mod(x+1.9,2.24)
    weld = np.mod(z+np.floor((x+1.9)/2.24)*2.46,7.04)
    tone -= 9.*((seam<.062)|(weld<.062))
    tone += 3.*(((seam>.062)&(seam<.124))|((weld>.062)&(weld<.124)))
    tone -= 16*np.exp(-left.clip(min=0)/.32)
    rgb = np.where((left<.30)[:,:,None],[95,83,74],[157,86,67])+tone[:,:,None]
    panel = Image.fromarray(np.uint8(rgb.clip(0,255)))
    d=ImageDraw.Draw(panel)
    def xy(x,z):
        return round((16+x)*16), round((128-z)*16)
    for sign in (-1,1):
        for a,b in [(-99,-86.3),(-82.3,69.65),(70.4,116.)]:
            d.line([xy(sign*(width(v)-.61),v) for v in np.arange(a,b,.35)],
                   fill=(211,205,186),width=2)
        for z0 in np.arange(-82,66,2.28):
            x0=sign*(width(z0)-1.12)
            d.line([xy(x0,z0),xy(x0,z0+.52)],fill=(189,151,115),width=1)
    return panel


def textures():
    """Generate the two coating maps independently of the source OBJ."""
    from PIL import Image
    out = Path(__file__).resolve().parents[1]/'assets'
    rng = np.random.default_rng(1144)
    paint = Image.new('RGB',(4096,1024))
    paint.paste(_paint_side(rng, 1),(0,0))
    paint.paste(_paint_side(rng,-1),(0,512))
    paint.save(out/'orlan-1.png',compress_level=7)
    _paint_deck(rng).save(out/'orlan-4.png',compress_level=7)


if __name__ == '__main__':
    textures()
