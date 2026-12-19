"""Original paint maps for the procedural model, rendered directly in UV space."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
CUTOUT = {20, 102}

def markings():
    # Navy block numerals laid out on the curved marking panels, with a paint shadow.
    tex = Image.new("RGBA", (1024, 512), (228, 230, 219, 0))
    draw = ImageDraw.Draw(tex)
    four = [(166, 48), (240, 48), (142, 299), (284, 299), (284, 172), (354, 172),
            (354, 299), (400, 299), (400, 362), (354, 362), (354, 453), (284, 453),
            (284, 362), (66, 362), (66, 302)]
    seven = [(458, 48), (814, 48), (814, 107), (657, 453), (574, 453),
             (731, 112), (526, 112), (526, 171), (458, 171)]
    for dx, dy, color in [(20, 19, (33, 39, 42, 255)), (0, 0, (231, 234, 224, 255))]:
        for glyph in (four, seven):
            draw.polygon([(200 + x*.71 + dx, y + dy) for x, y in glyph], fill=color)
    tex.save(ASSETS/'tico-20.png')
    stern = Image.new("RGBA", (1024, 96), (224, 226, 218, 0))
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 77)
    ImageDraw.Draw(stern).text((512, 46), "T I C O N D E R O G A", font=font,
                              fill=(232, 233, 221, 255), anchor="mm")
    stern.save(ASSETS/'tico-102.png')


def noise(rng,w,h,sx,sy):
    field=rng.standard_normal((sy,sx)).astype('f')
    return np.asarray(Image.fromarray(field).resize((w,h),Image.Resampling.BICUBIC))


def paint_hull(rng,prefix='tico'):
    w,h=4096,576
    z=np.linspace(-87,87,w)[None,:]
    y=np.linspace(14,-10,h)[:,None]
    # Red antifouling, a broad dark boot stripe, blue-grey topsides.
    rgb=np.where((y<.31)[:,:,None],[117,45,43],
                 np.where((y<1.38)[:,:,None],[39,46,51],[138,150,159]))
    layer=noise(rng,w,h,w,h)*2.1+noise(rng,w,h,92,25)*2.4+noise(rng,w,h,780,20)*2.6
    strip=np.floor((y-1.42)/1.62)
    seam=np.mod(z+1.79*strip,6.12)
    groove=np.mod(y-1.42,1.62)
    layer+=np.where(seam<.046,-6,np.where(seam<.09,3,0))
    layer+=np.where(groove<.042,-7,np.where(groove<.085,3,0))
    layer+=np.clip(1.7*noise(rng,w,h,30,15),-2,2)
    # Isolated salt runoff, fading below the gunwale; subtle brown streaks
    # concentrate along the boot stripe, the deck scuppers and mooring fittings.
    weather=np.maximum(0,noise(rng,w,h,396,5)+.1)**1.5
    scale=.4+np.exp(-abs(y-1.42)*.83)+1.2*np.exp(-abs(y-6.92)*1.3)
    weather*=scale
    weather+=np.maximum(0,noise(rng,w,h,900,8)-.8)*np.exp(-abs(y-2.0)*.38)*1.7
    for where,sy in [(79.1,7.8),(71,9.3),(-78,4.6)]:
        weather+=np.maximum(0,1.6-abs(z-where)*1.35)*np.exp(-abs(y-sy+1)*.52)*2.5
    plate=rgb+layer[:,:,None]+weather[:,:,None]*[.07,-3.4,-5.8]
    # Small scuppers, painted seams and draft ticks, baked into the surface.
    for location,level in [(-81,4.7),(-75,4.5),(-57,7.1),(-44.1,7.1),(-34.4,7.1),(-19.1,7.1),
                           (-6,7.1),(4.1,7.1),(18,7.1),(36.55,7.25),(46.55,7.6),(53.32,8.15)]:
        x0=round((location+87)*w/174)
        y0=round((14-level+.29)*h/24)
        plate[y0-2:y0+2,x0-4:x0+4]*=.83
        plate[y0-1:y0+1,x0-3:x0+3]*=.62
        for line in range(2,30):
            plate[y0+line,x0-2:x0+3]-=np.array([6,14,19])*(1.-line/31)
    for position in (-77.5,-2.1,73.85):
        for j in range(17):
            x0=round((position+87)*w/174)
            y0=round((14+.49-.215*j)*h/24)
            plate[y0:y0+2,x0:x0+(6 if j%5==0 else 3)]=[206,210,207]
    Image.fromarray(np.uint8(plate.clip(0,255))).save(ASSETS/f'{prefix}-1.png')


def paint_deck(rng):
    w,h=512,4096
    intensity=2.7*noise(rng,w,h,w,h)+2.25*noise(rng,w,h,14,135)
    intensity+=np.roll(np.arange(w)%46==0,7)*-5.
    image=Image.fromarray(np.uint8(np.clip([67,77,85]+intensity[:,:,None],0,255)))
    d=ImageDraw.Draw(image)
    white=(210,212,204)
    red=(184,62,52)
    yellow=(206,168,79)
    def xy(x,z):
        return (round((x+10)*w/20),round((87-z)*h/174))
    def path(seq,col=white,weight=3):
        d.line([xy(x,z) for x,z in seq],fill=col,width=weight)
    for z,r in [(43.27,4.86),(54.18,5.55),(-62.22,4.085),(-72.42,5.5)]:
        limits=xy(-r,z+r),xy(r,z-r)
        d.ellipse(limits,outline=red,width=4)
        for t in range(0,360,15):
            d.arc(limits,t,t+3,fill=white,width=3)
    for sign in (-1,1):
        for start,end in [(-85,-58),(34,63)]:
            for z in np.arange(start,end,1.42):
                path([(sign*4.25,z),(sign*4.25,z+.78)],white,2)
        path([(sign*5.96,34),(sign*5.8,46),(sign*4.84,50),(sign*4.84,60),
              (sign*3.68,63.4),(sign*2.9,68)],white,2)
        path([(sign*5.8,-84),(sign*5.8,-76),(sign*6.28,-74),(sign*6.28,-67)],white,2)
        path([(sign*3.45,64.7),(sign*3.45,59),(sign*2.15,59)],white,4)
        path([(sign*2.9,-82.95),(sign*2.9,-77.46)],yellow,2)
    for z in (59.4,62.2,65.6):
        path([(-3.39,z),(3.39,z)],white,4)
    for i in np.arange(60,66,1.4):
        path([(0,i),(0,i+.84)],white,4)
    for z in (-84.1,-78.2):
        path([(-5.65,z),(5.65,z)],yellow,3)
    # Leave the vertical break between the two aft decks unmarked.
    d.rectangle((xy(-10,-66.255),xy(10,-66.745)),fill=(74,83,91))
    image.save(ASSETS/'tico-4.png')


def palette_map(palette,material,prefix='tico',paint=None):
    # All fittings share one atlas. Paint and rain streaks are generated per tile.
    rng=np.random.default_rng(479)
    n=192 if material==7 else 32
    atlas=np.empty((8*n,8*n,3),dtype='uint8')
    atlas[:]=[145,158,166]
    for i,tint in enumerate(palette.values()):
        color=np.array(list(bytes.fromhex(tint)))
        x=(i%8)*n
        y=(7-i//8)*n
        k=noise(rng,n,n,96,6)*1.55+noise(rng,n,n,9,10)*1.9+noise(rng,n,n,n,n)*1.2
        atlas[y:y+n,x:x+n]=np.clip(color+k[:,:,None],0,255)
    if paint is not None:paint(atlas,n)
    Image.fromarray(atlas).save(ASSETS/f'{prefix}-{material}.png')


def texture_set(palette):
    rng=np.random.default_rng(4700)
    markings()
    paint_hull(rng)
    paint_deck(rng)
    palette_map(palette,7)
