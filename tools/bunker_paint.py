"""CG-52 UV artwork. Generate the lettering, nonskid deck, and individual weathering."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from tico_textures import ASSETS, paint_hull, palette_map, noise
from bunker_hull import FORE, AFT, SHOULDER, TRANSITION, TIP, SIDE


def stencils():
    image=Image.new('RGBA',(1024,512),(233,236,230,0))
    draw=ImageDraw.Draw(image)
    # Construct the chamfered hand-painted outline as two continuous paths.
    five=[(0,0),(300,0),(300,65),(74,65),(74,156),(249,156),(300,207),(300,350),
          (249,404),(51,404),(0,350),(0,288),(72,288),(72,325),(86,339),(214,339),
          (228,325),(228,235),(214,221),(0,221)]
    two=[(0,54),(53,0),(247,0),(300,54),(300,176),(70,312),(70,339),(300,339),
         (300,404),(0,404),(0,270),(228,135),(228,78),(214,65),(86,65),(72,78),(72,130),(0,130)]
    for dx,dy,tint in [(18,17,(32,37,43,255)),(0,0,(233,235,226,255))]:
        for off,glyph in [(0,five),(366,two)]:
            draw.polygon([(200+dx+(x+off)*.91,y+45+dy) for x,y in glyph],fill=tint)
    image.save(ASSETS/'bunker-20.png')
    stern=Image.new('RGBA',(1024,96),(222,226,223,0))
    font=ImageFont.truetype("DejaVuSans-Bold.ttf",77)
    draw=ImageDraw.Draw(stern)
    for dx,dy,c in [(4,4,(37,44,51,255)),(0,0,(231,235,222,255))]:
        draw.text((512+dx,46+dy),"B U N K E R   H I L L",font=font,fill=c,anchor="mm")
    stern.save(ASSETS/'bunker-102.png')


def nonskid(rng):
    w,h=512,4096
    gray=2.7*noise(rng,w,h,w,h)+2.35*noise(rng,w,h,16,130)+1.4*noise(rng,w,h,9,38)
    gray[:,8::42]-=5.
    image=Image.fromarray(np.uint8(np.clip([64,73,81]+gray[:,:,None],0,255)))
    ink=ImageDraw.Draw(image)
    ivory=(220,221,213)
    scarlet=(184,57,51)
    amber=(209,167,79)
    def xy(x,z):
        return round((x+10)*w/20),round((87-z)*h/174)
    def line(points,c=ivory,t=3):
        ink.line([xy(x,z) for x,z in points],fill=c,width=t,joint="curve")
    # Match the broad white deck boxes and transverse dashes of the reference.
    for z,sgn in ((54.18,1),(-72.425,-1)):
        r=5.5
        rect=[xy(-r,z+r),xy(r,z-r)]
        if sgn<0:
            ink.arc(rect,309,591,fill=scarlet,width=4)
            for s in (-1,1):
                line([(s*3.48,z+4.23),(s*1.88,z+2.55),(0,z+2.55)],scarlet,4)
        else:
            ink.ellipse(rect,outline=scarlet,width=4)
        for t in range(0,360,15):
            if sgn<0 and 230<t<310:
                continue
            ink.arc(rect,t,t+3,fill=ivory,width=3)
        mid=z+6.84*sgn
        line([(-2.31,mid-2.41),(2.31,mid-2.41),(2.31,mid+2.41),
              (-2.31,mid+2.41),(-2.31,mid-2.41)],ivory,4)
        for x in np.arange(-7.3,7.3,1.04):
            line([(x,mid),(x+.72,mid)],ivory,3)
    for z in (FORE,AFT):
        for s in (-1,1):
            line([(3.81*s,z-(4.91 if z>0 else 4.45)),(3.81*s,z+4.91)],amber,2)
            line([(4.62*s,z-(4.2 if z>0 else 3.17)),(4.62*s,z+4.2)],ivory,2)
            for a in (-1,1):
                if z<0 and a<0:
                    continue
                line([(3.8*s,z+4.91*a),(2.91*s,z+4.91*a)],amber,2)
                for k in range(3):
                    x=3.81+k*.24
                    line([(x*s,z+4.78*a),((x+.21)*s,z+4.48*a)],amber,2)
        for i in np.arange(-2.69,2.7,.9):
            line([(i,z-4.89),(i+.48,z-4.89)],ivory,2)
            line([(i,z+4.89),(i+.48,z+4.89)],ivory,2)
    for s in (-1,1):
        line([(5.9*s,34.34),(5.9*s,45.42),(4.92*s,50.7),(4.92*s,59.98),(3.68*s,64.7)],ivory,2)
        line([(5.85*s,-83.9),(5.85*s,-75.46),(6.45*s,-72.75),(6.45*s,-66.35)],ivory,2)
        line([(TIP*s,TRANSITION-.265),(SIDE*s,SHOULDER-.265)],amber,2)
        for z in range(-84,-70,2):
            line([(3.81*s,z),(3.81*s,z+.96)],ivory,2)
    line([(-TIP,TRANSITION-.265),(TIP,TRANSITION-.265)],amber,2)
    line([(-5.4,-83.87),(5.4,-83.87)],amber,3)
    # Salt speckling crosses the painted edges as well as the darker deck.
    bleed=np.asarray(image).astype('f')+.65*gray[:,:,None]
    image=Image.fromarray(np.uint8(bleed.clip(0,255)))
    image.save(ASSETS/'bunker-4.png')


def build(palette):
    stencils()
    rng=np.random.default_rng(5200)
    paint_hull(rng,'bunker')
    nonskid(rng)
    palette_map(palette,7,'bunker')
