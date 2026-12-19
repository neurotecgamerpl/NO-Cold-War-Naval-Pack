"""Rebuild CG-52 game art using only hand-authored surfaces and procedural paint."""
from math import tau, cos, sin
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from tico_draw import Draw
from tico_round_art import _Miniature, display
from ticonderoga import Model
from tico_textures import ASSETS

W,H = 2048,1024
MAIN='Tomahawk'
# UV atlas: wrapped body across the upper strip. Two islands for foil faces,
# one for the small rear vanes, another for a sculpted underside inset.
STRIP=(28,24,2020,600)
FOIL=(30,645,710,984)
VANE=(755,645,1135,984)
CHIN=(1190,645,1710,984)
PAINT=['ink','charcoal','graphite','steel','silver','bright','trim','accent','frost']
def swatch(name):
    i=PAINT.index(name)
    return (1780+94*(i%3),693+114*(i//3))
def ztex(z):
    return STRIP[0]+(z+3.04)*(STRIP[2]-STRIP[0])/6.08
def uv(pix):
    return np.asarray(pix,dtype=float)*np.array([1/W,-1/H])+[0.,1.]
def noise(rng,w,h):
    buf=rng.standard_normal((h,w)).astype('f')
    return np.asarray(Image.fromarray(buf).resize((W,H),Image.Resampling.BICUBIC))

def atlas(letter,key):
    # All coats and stickers are drawn directly into the new UV layout.
    b = letter=='B'
    rng=np.random.default_rng(1284+key)
    base=np.array((161,171,179) if b else (111,128,136))
    ink=(31,45,54)
    label=(46,61,72) if b else (220,224,216)
    accent=(223,167,63) if b else (202,113,73)
    trim=(60,86,106) if b else (58,74,80)
    nose=(217,222,221) if b else (237,233,218)
    def tone(k): return tuple(int(f) for f in base+k)
    colors=[(18,25,30),(43,52,61),(77,86,93),(109,119,124),
            (155,164,166),(201,207,203),trim,accent,nose]
    im=Image.new('RGB',(W,H),tone(0))
    draw=ImageDraw.Draw(im)
    def slab(x,width,color):
        draw.rectangle((round(x),0,round(x+width)-1,620),color)
    def band(z,width,color):
        slab(ztex(z-width/2),max(1,width*327.6),color)
    def bead(z):
        x=round(ztex(z))
        slab(x-5,10,tone(-14))
        slab(x-2,3,tone(-60))
        slab(x+1,2,tone(16))
        for y in range(24,602,18):
            draw.ellipse((x-9,y-1,x-7,y+1),fill=tone(-49))
            draw.ellipse((x+5,y-1,x+7,y+1),fill=tone(-47))
    # Restrained value changes between adjacent painted sections.
    for start,stop,tint in [(-3.04,-2.61,-41),(-2.61,-2.06,-14),(-1.75,-1.47,6),
                            (-1.11,-.72,-6),(-.72,.44,5),(.46,1.89,-4),(2.09,2.4,6)]:
        slab(ztex(start),ztex(stop)-ztex(start),tone(tint))
    slab(ztex(2.558),180,nose)
    for z in (-2.59,-2.11,-1.50,-1.11,-.69,.454,1.63,2.356,2.552):
        bead(z)
    for z,width,col in [(-2.537,.036,trim),(-1.605,.021,accent),(-1.566,.008,ink),
                        (1.87,.074,trim),(1.942,.018,accent),(2.023,.012,trim),
                        (2.503,.026,trim),(2.531,.009,ink)]:
        band(z,width,col)
    def font(n,mono=False):
        return ImageFont.truetype('DejaVuSansMono-Bold.ttf' if mono else 'DejaVuSansCondensed-Bold.ttf',n)
    for y in [24,96,238,312,386,528,600]:
        x1,x2=round(ztex(-1.47)),round(ztex(2.329))
        draw.line((x1,y,x2,y),fill=tone(-22))
        draw.line((x1,y+1,x2,y+1),fill=tone(12))
        for xx in range(x1,x2,33):
            draw.point((xx,y+4),tone(-50))
    # Mirrored layout in model space. Lettering stays readable on both sides.
    for side in (-1,1):
        cy=456 if side==-1 else 168
        def decal(z,f,w,h,dy=0):
            sheet=Image.new('RGBA',(w,h),(0,0,0,0))
            f(ImageDraw.Draw(sheet))
            sheet=sheet.transpose(Image.Transpose.FLIP_TOP_BOTTOM if side==1 else Image.Transpose.FLIP_LEFT_RIGHT)
            xy=(round(ztex(z))-w//2,cy-h//2+side*dy)
            im.paste(sheet,xy,sheet)
        def stencil(d):
            d.text((0,0),'RGM-109'+letter,font=font(32),fill=label)
            d.text((1,34),'U S   N A V Y',font=font(14,True),fill=label)
            d.rectangle((109,39,143,42),fill=accent)
            d.rectangle((109,44,143,46),fill=trim)
        decal(1.09,stencil,164,52)
        def tile(d):
            d.rounded_rectangle((1,2,114,49),radius=8,outline=tone(-48),width=2,fill=tone(6))
            for x in (8,107):
                for y in (8,43):d.ellipse((x-1,y-1,x+1,y+1),fill=tone(-57))
            d.rectangle((22,8,90,42),fill=trim)
            d.text((27,11),'CG  52',font=font(15,True),fill=nose)
            for i in range(17):
                x=27+3*i
                d.rectangle((x,30,x+i%2,37),fill=tone(41))
        decal(-1.855,tile,116,52)
        def panel(d):
            d.rounded_rectangle((5,1,93,85),radius=9,fill=tone(-8),outline=tone(-47),width=2)
            for k in range(7):
                x=19+k*10
                d.line((x,15,x-3,69),fill=tone(14),width=2)
                d.line((x+2,15,x-1,69),fill=trim,width=3)
            for x in (12,86):
                for y in (8,78):d.point((x,y),ink)
        decal(-1.288,panel,96,88)
        def markings(d):
            d.polygon([(2,2),(27,2),(14,24)],fill=accent,outline=trim)
            d.polygon([(8,6),(21,6),(14,17)],fill=trim)
            for ky,l in enumerate([42,52,36]):d.rectangle((34,4+ky*5,l+34,6+ky*5),fill=label)
        decal(2.195,markings,90,27,-16)
        def plate(d):
            d.rounded_rectangle((1,1,190,52),radius=9,outline=tone(-43),width=2)
            d.line((21,41,169,41),fill=tone(-30),width=2)
            for xx in (8,180):
                for yy in (9,44):d.ellipse((xx-1,yy-1,xx+1,yy+1),fill=tone(-59))
            for j in range(4):d.rectangle((18+j*8,15,20+j*8,28),fill=tone(-32))
            d.text((128,12),'N'+letter+'-52',font=font(14,True),fill=tone(-58))
        decal(-.310,plate,192,54,60)
        decal(.940,plate,192,54,-75)
    for rect in (FOIL,VANE,CHIN):
        x0,y0,x1,y1=rect
        draw.rectangle((x0-12,y0-12,x1+12,y1+12),tone(9 if rect==FOIL else -7))
        for f in (.08,.94):
            x=x0+(x1-x0)*f
            draw.line((x,y0-10,x,y1+10),fill=tone(-39),width=2)
            draw.line((x+2,y0-10,x+2,y1+10),fill=tone(18))
        for f in (.096,.792):
            y=y0+(y1-y0)*f
            draw.line((x0-10,y,x1+10,y),fill=tone(-49),width=2)
            draw.line((x0-10,y+2,x1+10,y+2),fill=tone(25))
            for x in range(x0+13,x1-9,24): draw.ellipse((x,y-6,x+2,y-4),tone(-51))
        if rect!=CHIN:
            draw.rectangle((x1-29,y0-6,x1+6,y1+6),fill=trim)
            draw.rectangle((x1-39,y0-6,x1-33,y1+6),fill=accent)
        if rect==VANE:
            draw.text((x0+155,y0+89),letter,font=font(110),fill=label)
            draw.rectangle((x0+158,y0+201,x0+235,y0+209),accent)
        if rect==FOIL:
            draw.text((x0+114,y0+124),'US NAVY',font=font(61),fill=label)
            draw.rectangle((x0+118,y0+195,x0+320,y0+200),trim)
            draw.rectangle((x0+324,y0+195,x0+355,y0+200),accent)
    for n,c in zip(PAINT,colors):
        x,y=swatch(n)
        draw.rectangle((x-38,y-43,x+38,y+43),c)
    # A quiet, layered paint texture. Keep lettering sharp at all mip levels.
    surface=np.asarray(im,dtype='f')
    drift=(noise(rng,51,17)*1.8+noise(rng,190,72)*1.4+
           noise(rng,930,164)*1.25+noise(rng,W,H)*2.1)
    for i in range(510):
        x,y=int(rng.integers(2,1692)),int(rng.integers(2,1022))
        drift[y,x:x+int(rng.integers(1,8))]-=rng.uniform(7,29)
    surface+=drift[:,:,None]
    Image.fromarray(surface.clip(0,255).astype('uint8')).save(ASSETS/f'tomahawk-{key}.png')

class Sculpture:
    """Independent Z-axis lathe and bevelled span sections in game axes."""
    def __init__(self):
        self.nodes={}
        self.pivots={}
        self.node(MAIN,(0.,0.,0.))
    def node(self,key,pivot):
        self.faces=self.nodes.setdefault(key,[])
        self.pivots[key]=np.asarray(pivot)
    def face(self,points,pixels,flip=False):
        if isinstance(pixels,str):pixels=[swatch(pixels)]*len(points)
        values=np.concatenate((np.asarray(points),uv(pixels)),axis=1)
        if flip:values=values[::-1]
        for j in range(1,len(points)-1):
            self.faces.append(values[[0,j,j+1]])
    def rings(self,profile,n,kind):
        # Rows are the silhouette plus an optional paint swatch. Every loop is
        # closed. The back recess turns in on itself without internal caps.
        loops=[]
        for z,r,offset,paint in profile:
            rx,ry=(r,r) if np.isscalar(r) else r
            ring=[(rx*sin(tau*j/n),offset-ry*cos(tau*j/n),z) for j in range(n)]
            loops.append(ring)
        self.face(loops[0],'ink',True)
        for k in range(1,len(profile)):
            low,high=loops[k-1],loops[k]
            z0=profile[k-1][0]
            z1,_,_,paint=profile[k]
            for i in range(n):
                j=(i+1)%n
                if kind=='body':
                    u,v=ztex(z0),ztex(z1)
                    t=24+576*i/n
                    b=24+576*(i+1)/n
                else:
                    u,v=[1190+(z+2.25)*466 for z in (z0,z1)]
                    t=645+339*i/n
                    b=645+339*(i+1)/n
                self.face([low[i],low[j],high[j],high[i]],paint or [(u,t),(u,b),(v,b),(v,t)])
        self.face(loops[-1],'frost' if kind=='body' else 'ink')
    def wing(self,dir,rows,rect,offset=0):
        # An asymmetric bevel on a low polygonal model catches the rim light.
        direction=np.array([*dir,0.])
        thickness=np.array([-dir[1],dir[0],0.])
        spine=np.array([0.,0.,1.])
        boundary=[(.0,-.33),(.04,-.78),(.18,-1),(.59,-.76),(.965,-.27),
                  (1.,-.17),(1.,.17),(.965,.27),(.59,.76),(.18,1),(.04,.78),(.0,.33)]
        x0,y0,x1,y1=rect
        loops=[]
        for k,(span,lead,back,height,paint) in enumerate(rows):
            loops.append([direction*span+spine*(lead+(back-lead)*t)+thickness*(offset+height*a)
                          for t,a in boundary])
        self.face(loops[0],'graphite',True)
        for k,(span,lead,back,height,paint) in enumerate(rows[1:],1):
            low,high=loops[k-1],loops[k]
            u,v=[x0+(x1-x0)*(x-rows[0][0])/(rows[-1][0]-rows[0][0])
                 for x in (rows[k-1][0],span)]
            for i in range(len(boundary)):
                j=(i+1)%len(boundary)
                a,b=[y0+(y1-y0)*boundary[idx][0] for idx in (i,j)]
                color='steel' if i in (0,10,11) else 'graphite' if i==5 else paint
                left,right=(u,v) if i>=6 else (x0+x1-u,x0+x1-v)
                self.face([low[i],low[j],high[j],high[i]],color or
                          [(left,a),(left,b),(right,b),(right,a)])
        self.face(loops[-1],'trim')
    def geometry(self):
        for name,faces in self.nodes.items():
            array=np.asarray(faces)
            xyz=array[:,:,:3]
            norm=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
            lengths=np.linalg.norm(norm,axis=1)
            assert lengths.min()>1e-10
            norm/=lengths[:,None]
            corner=np.zeros_like(xyz)
            groups=defaultdict(list)
            for ii,f in enumerate(xyz):
                for jj,p in enumerate(f):
                    groups[tuple(p)].append((ii,jj))
            # Independent per-corner normals avoid a hard stripe on the UV seam.
            for group in groups.values():
                ii,jj=np.asarray(group).T
                ns=norm[ii]
                weight=np.maximum(0,(ns@ns.T-.66)/.34)
                smooth=weight@ns
                corner[ii,jj]=smooth/np.linalg.norm(smooth,axis=1)[:,None]
            yield name,self.pivots[name],np.concatenate([xyz,corner,array[:,:,3:]],axis=-1)

def sculpt():
    art=Sculpture()
    profile=[
        (-2.891,.073,None),(-2.968,.088,'ink'),(-3.026,.111,'charcoal'),
        (-3.04,.119,'steel'),(-3.04,.137,'silver'),(-3.029,.146,'graphite'),
        (-2.993,.151,'steel'),(-2.982,.153,'charcoal'),(-2.971,.158,'silver'),
        (-2.727,.171,None),(-2.638,.177,None),(-2.605,.186,'graphite'),
        (-2.551,.196,None),(-2.365,.244,None),(-2.216,.267,None),
        (-2.121,.270,None),(-2.112,.267,'steel'),(-2.103,.270,'silver'),
        (-1.516,.270,None),(-1.504,.273,None),(-1.493,.270,'steel'),(-1.117,.270,None),
        (-1.104,.272,'silver'),(-1.093,.270,'steel'),(-.709,.270,None),(-.694,.274,'silver'),
        (-.677,.274,'graphite'),(-.656,.270,None),(.434,.27,None),(.446,.273,'silver'),
        (.461,.273,'steel'),(.473,.270,'graphite'),(1.622,.27,None),(1.63,.268,'steel'),
        (1.642,.270,'silver'),(2.346,.27,None),(2.356,.268,'steel'),(2.369,.27,'silver'),
        (2.498,.27,None),(2.55,.268,None),(2.556,.264,'graphite'),(2.565,.264,'steel'),
        (2.592,.264,None),(2.675,.256,None),(2.756,.237,None),(2.826,.211,None),
        (2.896,.173,None),(2.956,.133,None),(3.001,.089,None),(3.028,.051,None),
        (3.039,.021,None),(3.04,.009,None)]
    art.rings([(z,r,0.,p) for z,r,p in profile],32,'body')
    art.rings([
        (-2.224,(.047,.032),-.225,None),(-2.117,(.087,.053),-.243,None),
        (-1.897,(.122,.068),-.272,None),(-1.721,(.145,.080),-.294,None),
        (-1.491,(.149,.083),-.316,None),(-1.354,(.149,.086),-.321,None),
        (-1.331,(.151,.086),-.321,'steel'),(-1.313,(.152,.087),-.321,'silver'),
        (-1.305,(.148,.084),-.321,'steel'),(-1.304,(.126,.067),-.321,'charcoal'),
        (-1.326,(.122,.061),-.321,'ink'),(-1.375,(.108,.049),-.321,'ink')
    ],20,'chin')
    for s in (-1,1):
        for direction in ((s,0),(0,s)):
            art.wing(direction,[
                (.104,-2.531,-2.965,.032,None),(.228,-2.584,-2.970,.026,'steel'),
                (.253,-2.596,-2.971,.025,'charcoal'),(.275,-2.604,-2.971,.024,'silver'),
                (.523,-2.717,-2.987,.016,None),(.541,-2.73,-2.984,.011,'trim')
            ],VANE)
        # Both decorative wings have a leading-edge pivot slightly inside the
        # body. Folding the artwork around local Y keeps it within the silhouette.
        art.wing((s,0),[
            (.223,.310,-.255,.047,None),(.265,.288,-.239,.041,'steel'),
            (.277,.265,-.221,.029,'graphite'),(.281,.259,-.204,.023,'charcoal')
        ],FOIL)
    for s,side in [(-1,'port'),(1,'starboard')]:
        art.node('Wing '+side,(s*.208,0,.235))
        art.wing((s,0),[
            (.208,.247,-.197,.015,None),(.288,.236,-.196,.021,'graphite'),
            (.322,.232,-.196,.021,'steel'),(.352,.228,-.196,.021,None),
            (1.251,.091,-.227,.012,None),(1.313,.079,-.228,.012,None),
            (1.342,.057,-.226,.009,'trim')
        ],FOIL)
    return list(art.geometry())

def tomahawks():
    surfaces=sculpt()
    for key,letter in enumerate('BC',1):
        atlas(letter,key)
        m=Model()
        for name,pivot,art in surfaces:
            m.add(name,pivot,key,art)
        m.write('tomahawk-'+letter.lower(),prefix='tomahawk')

def standard_vls():
    # Keep CG-47's existing prop byte-identical. The new decoration has its
    # own transform so the game can turn it off independently.
    model = Model()
    shape = Draw()
    shape.group('Standard', (0,0,0))
    display(shape, 'Standard')
    shape.group('Booster', (0,0,0))
    g = _Miniature(shape, (0,0,0), 0)
    g.skin([
        (-3.54,.132,None),(-3.52,.164,'steel'),(-3.475,.182,'silver'),
        (-3.438,.182,'charcoal'),(-3.42,.19,'silver'),(-3.393,.19,'light'),
        (-3.382,.183,'steel'),(-3.12,.183,'white'),(-3.1,.183,'silver'),
        (-2.72,.183,'white'),(-2.688,.183,'orange'),(-2.575,.183,'white'),
        (-2.565,.191,'silver'),(-2.532,.191,'light'),(-2.512,.183,'steel'),
        (-2.4,.183,'white'),(-2.352,.151,'light'),(-2.329,.146,'rail')
    ],'charcoal')
    for i in range(4):
        t = i*tau/4
        g.paint(t,.1846,-2.962,.069,.154,'light')
        g.paint(t,.1852,-2.962,.029,.114,'rail')
        g.paint(t,.1846,-3.285,.031,.067,'silver')
    shape.flush(model.add,46)
    model.write('standard-vls')


if __name__=='__main__':
    tomahawks()
    standard_vls()
