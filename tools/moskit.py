"""Original CWNP miniature matching the supplied prop's grey finish and X silhouette.

Only the visible game artwork is generated here. The UV atlas, illustrated panels,
paintwork and two meshes are independent of the reference files.
"""
from collections import Counter
from math import cos, sin, tau

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from tico_textures import ASSETS, noise
from ticonderoga import Model

N = 1024
MATERIAL = 49
COLOURS = {
    'ink': '#19242b', 'anthracite': '#303b42', 'slate': '#56636b',
    'tin': '#819099', 'alloy': '#b3bdc0', 'edge': '#dbdfdb',
    'accent': '#b63124', 'brown': '#493d37', 'gold': '#c08a4d',
}
def swatch(name):
    k = list(COLOURS).index(name)
    return 792 + k%3*89, 718 + k//3*113

def belt(z, t):
    return 512+104*z, 304-280*t

def lobe(z, t):
    return 914 + 189*z, 604-242*t

def paint():
    rng = np.random.default_rng(956270)
    image = Image.new('RGB', (N,N), '#a3aeb3')
    d = ImageDraw.Draw(image)
    def font(n):
        return ImageFont.truetype('DejaVuSans-Bold.ttf',n)
    def strip(x, y0, y1, width, tint):
        x = round(x)
        d.rectangle((x,y0,x+width-1,y1),fill=tint)
    def rib(x,y,y1):
        for dx,w,c in [(-2,4,'#959fa4'),(-1,1,'#69777f'),(0,1,'#ccd4d4')]:
            strip(x+dx,y,y1,w,c)
        for k in range(y+4,y1-1,12):
            d.point((x+3,k),fill='#57666e')
            d.point((x-4,k),fill='#67767e')
    def cover(x,y,w,h,slats=False):
        x,y = round(x),round(y)
        d.rounded_rectangle((x,y,x+w,y+h),radius=4,outline='#6c7b84',fill='#acb6b9')
        for xx in (x+3,x+w-3):
            for yy in (y+3,y+h-3):
                d.point((xx,yy),fill='#3a4b55')
        if slats:
            for i in range(x+8,x+w-4,5):
                d.line((i,y+5,i-2,y+h-5),fill='#617079',width=2)
                d.line((i+1,y+5,i-1,y+h-5),fill='#d3d8d8')
    for s,e,c in [(-4.7,-4.43,'#818b91'),(-4.43,-3.04,'#919ea5'),
                  (-3.04,-1.62,'#a7b2b9'),(-1.62,-.23,'#9eaab2'),
                  (-.23,1.8,'#b4bec2'),(1.8,2.52,'#adb8bd'),(2.52,4.7,'#c6cdcd')]:
        strip(belt(s,0)[0],0,324,round((e-s)*104)+1,c)
    for z in (-4.44,-3.79,-3.04,-2.36,-1.62,-.23,.57,1.80,2.27,2.52):
        rib(round(belt(z,0)[0]),0,324)
    for z,w,c in [(-4.41,4,'#495156'),(-3.13,3,'#454e52'),(-1.69,2,'#d7dcde'),
                  (.60,4,'#aa332b'),(.67,2,'#aa332b'),(2.24,2,'#546066'),
                  (2.43,5,'#485a60'),(2.48,2,'#e1e3df')]:
        strip(belt(z,0)[0],0,324,w,c)
    # Opposite sides of the wrap have independent stencil orientations.
    for i in range(4):
        y = 24 + 70*i
        for off in (-17,17):
            d.line((49,y+off,765,y+off),fill='#87959c')
            d.line((49,y+off+1,765,y+off+1),fill='#c9d0d1')
        cover(151,y-10,32,20,True)
        cover(275,y-12,54,24)
        cover(421,y-11,49,22,True)
        if i%2==0:
            cover(615,y-10,43,20,True)
        for k in range(3):
            d.line((288,y-4+k*3,309+4*k,y-4+k*3),fill='#576769')
    for t in (.25,.75):
        v = round(belt(1.,t)[1])
        tile=Image.new('RGBA',(96,26))
        brush=ImageDraw.Draw(tile)
        brush.text((0,0),'П-270',font=font(18),fill='#384850',anchor='lt')
        brush.rectangle((1,18,57,20),fill='#a9392c')
        brush.polygon([(69,0),(86,0),(78,15)],fill='#ad3b2e')
        brush.polygon([(73,2),(82,2),(78,10)],fill='#d8d7ce')
        for k in range(2):
            brush.line((66,18+k*3,86+5*k,18+k*3),fill='#49575a')
        if t>.5:
            tile=tile.transpose(Image.Transpose.ROTATE_180)
        image.paste(tile,(595,v-11),tile)
        cover(708,v-11,30,22,True)
    # Side panels on each long raised shoulder. One island is shared four times.
    d.rectangle((0,334,1024,631),fill='#9daab2')
    for y in (385,545):
        d.rectangle((10,y,997,y+35),fill='#87959d')
    for z in (-4.48,-3.71,-3.05,-2.35,-1.64,-.79,-.29,.17):
        rib(round(lobe(z,0)[0]),336,626)
    for j in range(2):
        y=435+j*95
        cover(602,y-12,95,24)
        cover(385,y-11,36,22,True)
        for dx,w,c in [(0,63,'#35424a'),(2,27,'#c9cecd'),(35,21,'#b33830')]:
            strip(619+dx,y-4,y+4,w,c)
        for k in range(6):
            strip(746+k*4,y-8,y+7,2,'#4e5e67')
    for xx in (847,859):
        strip(xx,347,615,5,'#a4372e')
    # Each blade receives a double-painted edge and restrained tip stripes.
    for x0,x1 in ((18,426),(459,720)):
        d.rectangle((x0-12,640,x1+12,1016),fill='#b4bdbf')
        for y,w,c in [(680,3,'#87949b'),(722,2,'#66757c'),(725,2,'#d4d7d4'),
                      (944,9,'#a93d33'),(965,3,'#a93d33'),(985,14,'#738189')]:
            d.rectangle((x0-8,y,x1+8,y+w),fill=c)
        for x in [x0+31,x1-40]:
            strip(x,642,1008,2,'#808c91')
            strip(x+3,642,1008,2,'#dde0db')
        for x in range(x0+12,x1-2,24):
            d.ellipse((x,731,x+2,733),fill='#676f75')
    for name,c in COLOURS.items():
        x,y=swatch(name)
        d.rectangle((x-36,y-46,x+36,y+46),fill=c)
    film=noise(rng,N,N,59,46)*1.8 + noise(rng,N,N,215,51)*1.2 + noise(rng,N,N,N,N)*2.
    pixels=np.clip(np.asarray(image)+film[:,:,None],0,255).astype('uint8')
    Image.fromarray(pixels).save(ASSETS/'moskit-49.png')

def normal(v):
    return v / np.linalg.norm(v)

class Surface:
    def __init__(self):
        self.triangles=[]
    def triangle(self,vertices,uv,normals=None):
        p=np.asarray(vertices)
        v=np.cross(p[1]-p[0],p[2]-p[0])
        if np.linalg.norm(v)<1e-10:
            return
        if normals is None:
            normals=np.tile(normal(v),(3,1))
        if isinstance(uv,str):
            uv=[swatch(uv)]*3
        self.triangles.append(np.column_stack((p,normals,np.array(uv)/[N,-N]+[0.,1.])))
    def rings(self,loops,paints,uvfn):
        # Split the UV seam. Normals are shared within a smooth strip but
        # remain separate at sharp folds and at the back of the inset.
        count=len(loops[0])
        strips=[]
        for a,b in zip(loops,loops[1:]):
            across=np.roll(a+b,-1,axis=0)-np.roll(a+b,1,axis=0)
            n=np.cross(across,b-a)
            strips.append(n/np.linalg.norm(n,axis=1)[:,None])
        def shade(j,k,i):
            n=strips[j][i]
            if 0<=k<len(strips) and np.dot(n,strips[k][i])>.86:
                return normal(n+strips[k][i])
            return n
        for j,(a,b) in enumerate(zip(loops,loops[1:])):
            for i in range(count):
                q=(i+1)%count
                points=[a[i],a[q],b[q],b[i]]
                uv=[uvfn(p[2],(i+u)/count) for p,u in zip(points,(0,1,1,0))]
                ns=[shade(j,j-1,i),shade(j,j-1,q),shade(j,j+1,q),shade(j,j+1,i)]
                for ids in ((0,1,2),(0,2,3)):
                    self.triangle([points[k] for k in ids],paints[j] or [uv[k] for k in ids],
                                  [ns[k] for k in ids])
    def finish(self,model,name):
        mesh=np.asarray(self.triangles,dtype='<f4')
        xyz=mesh[:,:,:3]
        face=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
        assert (np.sum(face[:,None]*mesh[:,:,3:6],axis=2)>0).all()
        assert ((mesh[:,:,6:]>=0)&(mesh[:,:,6:]<=1)).all()
        edges=Counter((tuple(t[k-1]),tuple(t[k])) for t in xyz for k in range(3))
        assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items())
        assert (xyz[:,0]*face).sum()>0
        print(name,len(mesh),'triangles',xyz.min((0,1)),xyz.max((0,1)))
        model.add(name,(0,0,0),MATERIAL,mesh)

def body(s):
    profile=[
        (-4.43,0,None),(-4.43,.186,'ink'),(-4.47,.228,'anthracite'),
        (-4.56,.252,'brown'),(-4.66,.301,'anthracite'),(-4.7,.314,'tin'),
        (-4.7,.333,'slate'),(-4.69,.351,'edge'),(-4.676,.379,'anthracite'),
        (-4.664,.391,'alloy'),(-4.586,.397,'tin'),(-4.56,.397,'slate'),
        (-4.535,.397,'alloy'),(-3.05,.397,None),(-.21,.397,None),
        (.57,.397,None),(1.32,.396,None),(1.82,.391,None),(2.29,.381,None),
        (2.48,.373,None),(2.515,.376,'edge'),(2.547,.372,'slate'),
        (2.915,.345,None),(3.24,.311,None),(3.6,.256,None),(3.96,.184,None),
        (4.34,.097,None),(4.62,.023,None),(4.68,.008,'tin'),(4.7,0.,'edge')]
    angle=np.arange(32)*tau/32-tau/4
    rings=[np.column_stack((r*np.cos(angle),r*np.sin(angle),np.full(32,z))) for z,r,c in profile]
    s.rings(rings,[c for z,r,c in profile[1:]],belt)

def ridge(s,r,t):
    # Four stylised raised panels with a recess, painted rim and dark centre.
    profile=[
        (-4.627,.355,0,0,None),(-4.627,.355,.129,.143,'slate'),
        (-4.60,.355,.137,.151,'edge'),(-4.542,.355,.131,.147,'tin'),
        (-4.496,.355,.128,.145,'anthracite'),(-4.464,.355,.132,.148,'alloy'),
        (-3.08,.355,.139,.15,None),(-2.39,.38,.16,.173,None),
        (-.80,.38,.16,.175,None),(-.225,.394,.174,.196,None),
        (.236,.394,.174,.196,None),(.28,.394,.174,.196,'tin'),
        (.32,.394,.173,.193,'alloy'),(.336,.394,.169,.187,'edge'),
        (.335,.394,.155,.171,'slate'),(.292,.394,.142,.159,'anthracite'),
        (.17,.394,.136,.152,'ink'),(.17,.394,.087,.09,'ink'),
        (.319,.394,.074,.078,'slate'),(.355,.394,.072,.076,'edge'),
        (.53,.394,.042,.044,'tin'),(.659,.394,0,0,'alloy')]
    angle=np.arange(16)*tau/16+tau/2
    rings=[np.outer(offset+w*np.cos(angle),r)+np.outer(h*np.sin(angle),t)+(0,0,z)
           for z,offset,w,h,c in profile]
    s.rings(rings,[v[-1] for v in profile[1:]],lobe)

def petal(s,r,t,large):
    # A closed, bevelled relief with an independent face on each side.
    if large:
        rows=[(.472,-1.426,-.037,.018),(.555,-1.414,-.13,.027),
              (.592,-1.412,-.19,.025),(.958,-1.366,-.848,.012),
              (.991,-1.352,-.91,.009)]
        x0,x1=18,426
    else:
        rows=[(.445,-4.521,-3.662,.017),(.52,-4.505,-3.786,.021),
              (.738,-4.467,-4.172,.012),(.772,-4.45,-4.228,.008)]
        x0,x1=459,720
    line=[(0,0),(.09,-.54),(.61,-1),(.93,-.42),(1.,0),(.93,.42),(.61,1),(.09,.54)]
    strips=[]
    for rad,back,front,w in rows:
        layer=[]
        for x,y in line:
            v=r*rad+t*y*w+[0.,0.,back+x*(front-back)]
            uv=(x0+x*(x1-x0),660+330*(rad-rows[0][0])/(rows[-1][0]-rows[0][0]))
            layer.append((v,uv))
        strips.append(layer)
    for a,b in zip(strips,strips[1:]):
        for i in range(len(line)):
            quads=(a[i-1],b[i-1],b[i],a[i])
            color='slate' if i in (0,1) else 'edge' if i in (4,5) else None
            for ids in ((0,1,2),(0,2,3)):
                s.triangle([quads[k][0] for k in ids],color or [quads[k][1] for k in ids])
    for cap in (strips[0],strips[-1][::-1]):
        for i in range(2,len(cap)):
            s.triangle([cap[j][0] for j in (0,i-1,i)],'alloy')

def build():
    main=Surface()
    fins=Surface()
    body(main)
    for i in range(4):
        a=tau*(.125+.25*i)
        r=np.array([cos(a),sin(a),0])
        t=np.array([-sin(a),cos(a),0])
        ridge(main,r,t)
        petal(fins,r,t,True)
        petal(fins,r,t,False)
    model=Model()
    main.finish(model,'Moskit')
    fins.finish(model,'Moskit fins')
    paint()
    model.write('moskit','moskit')

if __name__=='__main__':
    build()
