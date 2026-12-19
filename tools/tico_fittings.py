"""Small craft, deck park and flight deck. All dimensions in model metres."""
from math import sin, cos, tau, ceil

BASE = 7.12
TOP = 9.94


def flight_marks(g):
    """Boundary lines, cross-deck T marks, a landing circle and recessed tie-downs."""
    white='white'
    up=(0,1,0)

    # Coplanar intersecting marking strips can flicker at distance.
    layer=.008
    def stripe(a,b,c,d):
        g.face([(x,TOP+layer,z) for x,z in (a,b,c,d)],white,up)
    def line(x,z,dx,dz):
        stripe((x-dx/2,z-dz/2),(x+dx/2,z-dz/2),(x+dx/2,z+dz/2),(x-dx/2,z+dz/2))

    line(0,-35.28,13.25,.354)
    line(0,-50.83,10.36,.355)
    layer=.011
    line(0,-43.05,.34,15.28)
    for side in (-1,1):
        layer=.011
        line(6.45*side,-42.38,.354,14.05)
        layer=.013
        stripe((6.274*side,-49.3),(6.626*side,-49.38),(5.18*side,-51),(5.09*side,-50.65))
    layer=.015
    for k in range(-5,6):
        w=.93 if abs(k)<5 else .57
        x=1.255*k
        line(x,-43.58,w,.29)
        line(x,-43.87,.19,.29)
    def ring(t,r):
        return r*cos(t*tau/56), -41.03+r*sin(t*tau/56)
    layer=.018
    for t in range(56):
        stripe(ring(t,3.98),ring(t+1,3.98),ring(t+1,4.42),ring(t,4.42))
    g.rod((0,TOP,-41.03),(0,TOP+.024,-41.03),.804,white,28)
    for i in range(-3,3):
        for j in range(-3,4):
            if (i+j)%2:
                continue
            x, z = j*1.67,-39.24+3.33*i
            g.rod((x,TOP,z),(x,TOP+.02,z),.157,'rail',8)
            for sx,sz in ((.215,.041),(.041,.215)):
                g.box((x,TOP+(.026 if sx>sz else .03),z),(sx,.015,sz),'light')
    for s in (-1,1):
        for z in (-49.2,-42.44,-35.44):
            g.rod((s*6.45,TOP,z),(s*6.45,TOP+.043,z),.068,'blue',6)
    for z in (-46.8,-42.89,-38.99,-35.09):
        g.rod((2.83,TOP,z),(2.83,TOP+.027,z),.071,'cream',6)


def catch_net(g, a, b, offset):
    """Open mesh strips with raised outer frames and folding supports."""
    x,z = a
    u,v = b[0]-x,b[1]-z
    dx,dz = offset
    length=(u*u+v*v)**.5
    def p(i,j):
        return x+u*i+j*dx, TOP-.13+j*.33, z+v*i+j*dz
    g.beam(p(0,1),p(1,1),.065,.06,'light')
    frames = ceil(length/1.94)
    for i in range(frames+1):
        g.beam(p(i/frames,0),p(i/frames,1),.064,.06,'light')
    for j in range(1,6):
        g.face([p(0,j/6),p(1,j/6),p(1,j/6+.019),p(0,j/6+.019)],'steel',both=True)
    for i in range(1,9*frames):
        if i%9:
            t=i/(9*frames)
            g.face([p(t,0),p(t,1),p(t+.025/length,1),p(t+.025/length,0)],'steel',both=True)


def flight_deck(g):
    g.group('Tico structure Flight deck')
    g.block((0,8.48,-40.38),(11.54,2.76,21.32),'haze',cut=1.17,top='steel')
    def slab(path):
        g.loft([(x,TOP-.18,z) for x,z in path],[(x,TOP,z) for x,z in path],'light',top='deck',bottom='steel')
    slab([(-5.21,-51.15),(5.21,-51.15),(6.7,-49.54),(6.7,-29.22),(-6.7,-29.22),(-6.7,-49.54)])
    for side in (-1,1):
        slab([(side*6.7,-35.56),(side*8.15,-35.56),(side*8.15,-29.22),(side*6.7,-29.22)])
        catch_net(g,(side*6.68,-49.52),(side*6.68,-35.65),(side*1.34,0))
        catch_net(g,(side*5.22,-51.12),(side*6.65,-49.58),(side*.93,-.9))
        catch_net(g,(side*.8,-51.11),(side*5.12,-51.11),(0,-1.32))
        catch_net(g,(side*8.11,-35.47),(side*8.11,-29.56),(side*1.29,0))
        for z in (-35.35,-32.42,-29.62):
            g.box((side*7.9,8.46,z),(.125,2.71,.135),'light')
        g.box((side*7.24,10.24,-34.9),(1.2,.6,1.15),'haze')
        g.box((side*7.24,10.56,-34.9),(1.26,.084,1.21),'light')
        for z in (-49.6,-47.4,-45.2,-43,-40.8,-38.6,-36.4):
            g.beam((side*5.63,9.12,z),(side*6.57,9.79,z),.091,.089,'steel')
    flight_marks(g)
    g.box((-7.183,10.48,-32.6),(1.55,1.12,2.96),'haze')
    g.box((-7.183,11.06,-32.6),(1.61,.092,3.04),'light')
    # Low observation booth, angled dark glazing at the rear.
    g.block((4.43,10.31,-31.92),(2.1,.76,2.36),'light',.38, 'haze',.155)
    for x in (4.132,4.734):
        g.face([(x+sx,TOP+h,-33.114+.20*h) for sx,h in ((-.28,.12),(.28,.12),(.28,.66),(-.28,.66))],'glass',(0,0,-1))
    for s in (-1,1):
        x=.399*s
        g.beam((x,BASE,-52.87),(x,TOP,-51.06),.078,.1,'light')
        a=(x,TOP+1,-51.05)
        g.beam((x,BASE+.1,-52.81),a,.047,.05,'rail')
        g.beam(a,(x,TOP,-50.48),.047,.05,'rail')
    for j in range(10):
        g.box((0,7.263+j*.273,-52.8+j*.174),(.815,.064,.23),'steel')
    # Locker covers on the aft bulkhead below the landing platform.
    for x in (-3.81,-2.36,2.36,3.81):
        g.box((x,8.448,-51.058),(1.205,1.959,.12),'steel')
        g.box((x,8.448,-51.136),(1.101,1.836,.055),'haze')
        g.box((x+.313,8.407,-51.206),(.18,.06,.093),'rail')
    for x in (-1.396,1.396):
        for j,c in enumerate(('red','blue','red')):
            g.rod((x,7.667+j*.58,-51.03),(x,7.667+j*.58,-51.16),.15,c,8)


def boat(g,side):
    """Clinker-like hull strakes, narrow wooden rubrail and a fitted canvas cover."""
    g.group('Deck tender '+('starboard' if side>0 else 'port'))
    x=side*6.15
    z=-10.15 if side>0 else -9.24
    def p(u,v,w):
        return x+u,v,z+w
    # Distance along the keel, half beam, rise of the sheer.
    profile=[(-4,.88,.13),(-3.46,1.12,.028),(-1.9,1.21,0),(.25,1.19,.02),
             (1.72,.96,.092),(2.95,.49,.204),(3.92,.037,.393)]
    def rib(width,depth,height,rise):
        return [p(turn*w*width,height+h*rise,v*depth) for turn in (-1,1)
                for v,w,h in (profile if turn==1 else profile[::-1])]
    skins=[rib(.2,.765,10.84,0),rib(.735,.93,11.175,.68),
           rib(.94,.988,11.526,.82),rib(1.,1.,11.961,1.),
           rib(1.05,1.,12.06,1.),rib(.986,1.,12.134,1.)]
    for i,c in enumerate(('rust','#692e26','cream','tan','#a78562')):
        g.loft(skins[i],skins[i+1],c,top=False,bottom='rust' if i==0 else False)
    crest=rib(.028,.975,12.472,1.) if side>0 else rib(.36,.727,12.91,.54)
    # Fold the canvas at its supporting ribs so it has a distinct fabric silhouette.
    from numpy import asarray
    low, high=asarray(skins[-1]),asarray(crest)
    folds=.52*low+.48*high
    for i,v in enumerate(folds):
        v[1]-=.039+.021*cos(i*2.13)
    g.loft(low,folds,'#bca88f',top=False,bottom=False)
    g.loft(folds,high,'#c7b39a',top='#d2c0a9',bottom=False)
    for i in range(1,6):
        for j in (i,len(crest)-1-i):
            g.rod(skins[-1][j],crest[j],.019,'cream',4,caps=False)
    g.rod(crest[1],crest[5],.035,'tan',5,caps=False)
    if side<0:
        g.block(p(0,12.84,.64),(1.45,.99,1.78),'#c6af92',.19,'#cfbda6',.214)
    for w in (-2.45,1.91):
        for sign in (-1,1):
            g.beam(p(sign*.68,9.84,w),p(sign*.42,11.24,w),.112,.139,'light')
        g.box(p(0,9.82,w),(3.47,.202,.171),'steel')
        g.box(p(0,10.77,w),(1.29,.185,.165),'steel')
        g.box(p(side*1.67,8.48,w),(.152,2.79,.187),'haze')
        if side<0:
            g.beam(p(-1.67,9.84,w),p(-1.59,10.54,w),.119,.136,'light')
            g.beam(p(-1.59,10.54,w),p(-.51,11.5,w),.119,.136,'light')
        else:
            g.beam(p(1.43,9.87,w),p(.651,11.353,w),.114,.149,'light')
    g.box(p(-side*1.93,8.46,0),(1.96,2.73,8.28),'steel')
    g.box(p(-side*.53,9.839,0),(4.57,.202,8.28),'steel')
    g.box(p(side*1.693,9.836,0),(.202,.204,8.28),'light')
    for sign in (-1,1):
        g.box(p(side*1.67,8.48,sign*4),(.126,2.77,.177),'haze')
    g.box(p(-side*.87,8.27,-1.61),(.22,1.42,1.245),'red')
    for w in (-1.94,-1.56,-1.19):
        g.box(p(-side*.748,8.27,w),(.056,1.34,.039),'rail')
    g.rail([p(side*1.693,TOP,-4),p(side*1.693,TOP,4)],height=.753)
    if side>0:
        # Sloped access steps on the inboard edge of the tender platform.
        for i in range(10):
            g.box(p(.07,TOP-.109-.29*i,4.14+.195*i),(.71,.059,.245),'steel')
        for u in (-.287,.426):
            g.beam(p(u,TOP,4),p(u,BASE,6.03),.078,.068,'haze')
            g.beam(p(u,TOP+.66,4),p(u,BASE+.66,6.03),.047,.048,'rail')
            for k in (0,.5,1.):
                g.box(p(u,TOP+.317-(TOP-BASE)*k,4+2.03*k),(.05,.722,.05),'rail')


def rafts(g,x,y,z,n,s):
    for i in range(n):
        k=z+1.794*i
        g.box((x+s*.345,y-.273,k),(1.46,.125,1.231),'steel')
        g.box((x,y-.16,k),(.467,.186,1.121),'steel')
        for j in (0,1):
            a=x+s*.674*j
            b=y+.124*(1-j)
            g.rod((a,b,k-.674),(a,b,k+.674),.265,'silver',8)
            for t in (-1,1):
                g.rod((a,b,k+.674*t),(a,b,k+.733*t),.259,'light',8,.172)
                g.rod((a,b,k+.398*t),(a,b,k+.452*t),.28,'steel',8,caps=False)


def locker(g,x,y,z,s):
    g.box((x,y,z),(.159,.672,.677),'red')
    for h,w in ((.434,.1),(.1,.434)):
        g.box((x+.094*s,y,z),(.039,h,w),'white')


def hangar(g):
    g.group('Tico structure Hangar shutter')
    g.box((-1.87,12.53,-29.39),(7.81,5.24,.219),'rail')
    g.box((-1.87,12.514,-29.525),(7.496,5.06,.144),'steel')
    for x in (-1.84,-.687,.466,1.619):
        g.box((x,12.515,-29.619),(.188,5.06,.056),'white')
    for j in range(1,14):
        g.box((-1.87,9.986+j*.365,-29.598),(7.49,.029,.03),'rail')
    g.box((-.456,15.26,-29.62),(13.81,.221,.61),'haze')
    for x in (-6.85,-5.27,-4.75,-4.22,2.21,2.74,3.27,4.17,4.7,5.23):
        g.rod((x,15.508,-29.623),(x,15.346,-29.996),.125,'light',7)
        g.rod((x,15.346,-29.996),(x,15.337,-30.007),.105,'cream',7)
    for y,c in ((11.43,'red'),(12.74,'yellow'),(14.05,'green')):
        g.box((2.437,y,-29.44),(.38,.343,.337),'steel')
        g.rod((2.437,y,-29.61),(2.437,y,-29.72),.124,c,7)
    for x,z in ((4.763,-29.342),(-2.841,-29.65)):
        g.box((x,11.057,z),(.882,1.963,.128),'rail')
        g.box((x,11.057,z-.076),(.758,1.812,.112),'haze')
        g.box((x+.23,11,z-.164),(.205,.063,.078),'rail')
    g.group('Tico structure Flight deck galleries')
    for s in (-1,1):
        g.box((s*5.861,8.38,-38.173),(.224,2.32,3.88),'charcoal')
        for y in (7.527,8.366,9.201):
            g.rod((s*6.07,y,-39.95),(s*6.07,y,-36.35),.098,'steel',6)
        g.ring((s*6.185,8.52,-41.423),.447,.086,'orange',16,(1,0,0))
        g.box((s*5.922,8.56,-41.423),(.57,.154,.72),'steel')
        locker(g,s*5.853,8.71,-45.4,s)
        for k in (-43.62,-47.14,-48.221):
            g.box((s*5.792,8.347,k),(.105,1.963,.882),'steel')
            g.box((s*5.884,8.347,k),(.095,1.818,.754),'haze')
            g.box((s*5.973,8.347,k-.211),(.1,.051,.172),'rail')
    g.group('Starboard raft gallery')
    g.box((7.285,9.85,-22.705),(1.83,.178,14.219),'haze')
    for z in (-29,-25.5,-22,-18.5,-15.82):
        g.box((8.122,8.47,z),(.135,2.73,.135),'light')
    rafts(g,7.046,10.261,-25.87,6,1)
    g.box((6.757,8.33,-26),(.168,.53,.74),'steel')
    g.ring((6.83,8.33,-26),.441,.086,'orange',16,(1,0,0))
    g.box((8.271,7.956,-17.438),(.168,1.02,8.051),'steel')
    for z in (-21,-18,-15,-13.7):
        g.box((8.209,7.424,z),(.165,.678,.161),'haze')
    for j in range(21):
        g.box((8.35,7.956,-21.321+j*.387),(.095,.963,.123),'light')
    for y in (7.438,8.475):
        g.box((8.315,y,-17.438),(.124,.098,8.16),'light')


def build(g):
    flight_deck(g)
    hangar(g)
    for s in (-1,1):
        boat(g,s)
    g.group('Port raft bank')
    rafts(g,-6.62,10.36,13.23,3,-1)
    for z in (13.23,15.024,16.818):
        g.beam((-6.19,9.44,z),(-7.431,10.052,z),.084,.089,'steel')
