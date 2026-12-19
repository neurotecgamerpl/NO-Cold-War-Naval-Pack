"""Orlan upper works. All coordinates here are hand-drawn in ship space.
The two broad arrays, the two hooded reflectors and their fixed bases are
independent mesh islands so that the animation origins need no postprocessing.
"""
from math import cos, sin, tau, sqrt
from itertools import pairwise
import numpy as np

from orlan_hull import deck
from tico_towers import door, vents, stair, safety, ladder

SIDES = (-1, 1)
LINO = '#975344'
CAP = '#667e82'
DOME = '#7c8871'
WINDOW = '#274a58'
SHADE = '#748791'


def col(g, x,y,z, r,h,c, n=12, r2=None):
    g.rod((x,y,z),(x,y+h,z),r,c,n,r2)


def thread(g,a,b,r=.028,c='steel'):
    g.rod(a,b,r,c,4,caps=False)


def profile(w,a,b,cut,x=0):
    return [(x+u,v) for u,v in ((-w+cut,a),(w-cut,a),(w,a+cut),(w,b-cut),
                                 (w-cut,b),(-w+cut,b),(-w,b-cut),(-w,a+cut))]


def raised(g,low,high,foot,head=None,c='haze',top=LINO):
    lower=[(x,low,z) for x,z in foot]
    upper=[(x,high,z) for x,z in (head or foot)]
    g.loft(lower,upper,c,top,'steel')


def house(g,a,b,w,base,roof,cut=.44,x=0,r=.16,upper=None,c='haze',top=LINO):
    # A thin band along each fascia separates the decks at long distances.
    bottom=profile(w,a,b,cut,x)
    h,l,t=upper or (w,a,b)
    upper=profile(h,l,t,cut,x)
    raised(g,base,roof-.135,bottom,upper,c)
    raised(g,roof-.136,roof,profile(h+r,l-r,t+r,cut+r*.53,x),c='light',top=top)


def windows(g,a,b,y,h,count,nx,nz):
    """Glazed panels around the corners of the pilothouse."""
    p,q=np.asarray(a),np.asarray(b)
    def point(u,v,w):
        xx,zz=p+(q-p)*u
        return (xx+nx*w,y+h*v,zz+nz*w)
    def panel(lo,hi,bt,tp,d,c):
        g.face([point(u,v,d) for u,v in ((lo,bt),(hi,bt),(hi,tp),(lo,tp))],
               c,(nx,0,nz))
    # Return the frame into the sloped wall, avoiding a detached glazing strip.
    def back(depth):
        return [point(u,v,depth) for u,v in ((0,-.12),(1,-.12),(1,1.07),(0,1.07))]
    inset=.59 if y==21.39 else .27 if y>=14.0 else .152
    g.loft(back(-inset),back(.024),'haze','steel',bottom=False)
    for j in range(count):
        u=(j+.065)/count
        v=(j+.935)/count
        panel(u,v,0,1,.04,'glass')
        panel(u+.02/count,v-.02/count,.56,.94,.045,WINDOW)
        g.face([point(u,.13,.048),point(v,.81,.048),point(v,.92,.048),
                point(u,.22,.048)],'#355765',(nx,0,nz))
    for v in (-.075,1.04):
        g.beam(point(0,v,.065),point(1,v,.065),.087,.08,'light')


def portholes(g,x,y,locations,r=.178):
    side=1 if x>0 else -1
    for z in locations:
        g.rod((x-.25*side,y,z),(x+.063*side,y,z),r,'steel',8,caps=False)
        ring=[(x+.063*side,y+r*cos(k*tau/8),z+r*sin(k*tau/8)) for k in range(8)]
        g.face(ring,'glass',(side,0,0))
        g.beam((x+.08*side,y+r,z-r),(x+.08*side,y+r,z+r),.058,.09,'light')


def cross_pipes(g,x,a,b,h):
    s=1 if x>0 else -1
    for y in (h,h+.18):
        t=x+s*.17
        thread(g,(t,y,a),(t,y,b),.063,'light')
        for z in (a,b):
            thread(g,(x,y-.25,z),(t,y,z),.065,'steel')
    for z in np.linspace(a+.2,b-.2,max(2,round((b-a)/2))):
        g.box((x+.092*s,h+.09,z),(.27,.40,.044),'steel')


def raft(g,x,y,z):
    # Cylindrical flotation canisters, each on a tipped steel cradle.
    g.box((x,y+.10,z),(.92,.20,1.07),'steel')
    for b in (-.47,.47):
        g.box((x,y+.28,z+b),(.91,.18,.07),'charcoal')
    g.rod((x,y+.54,z-.59),(x,y+.54,z+.59),.39,'cream',8)
    for i in (-.36,.36):
        g.rod((x,y+.54,z+i-.038),(x,y+.54,z+i+.038),.412,'steel',8,caps=False)


def aerial_pod(g,x,y,z,r,shade='light'):
    col(g,x,y,z,.77*r,.52*r,'steel',10)
    g.ball((x,y+.78*r,z),(r,.94*r,r),shade,12,7)
    col(g,x,y+.50*r,z,.993*r,.11*r,'silver',12)


def pedestal(g,x,y,z,s=1,k=1):
    """Small exposed dish silhouette with a raised edge and a three-leg support."""
    def pt(a,b,d):
        return np.array([x+a*k,y+b*k,z+d*k*s])
    g.rod(pt(0,0,0),pt(0,.84,0),.32*k,'haze',10,.21*k)
    g.rod(pt(0,.87,-.54),pt(0,.87,.19),.29*k,'steel',10,.21*k)
    g.box(pt(0,.9,-.35),(.77*k,.46*k,.51*k),'light')
    center=pt(0,1.02,.15)
    edge=[pt(.83*cos(t),1+.77*sin(t),.4-.26*sin(t)) for t in np.arange(16)*tau/16]
    for i in range(len(edge)):
        g.face([center,edge[i-1],edge[i]],CAP,(0,.34,s),both=True)
        thread(g,edge[i-1],edge[i],.046*k,'silver')
        if i%5==1:
            thread(g,edge[i],pt(0,1.41,1.14),.036*k,'light')
    g.rod(pt(0,1.38,1.),pt(0,1.50,1.26),.125*k,'rail',7)


def opening(g,x,z):
    # The actual well runs down to the hull deck. The outer wall is
    # square and the circular lip also leaves room for the retracting prop.
    def ring(r,h,box=False):
        for i in range(32):
            a=tau*i/32
            s,t=cos(a),sin(a)
            d=r/max(abs(s),abs(t)) if box else r
            yield x+d*s,h,z+d*t
    for r,s,y,t,c,square_a,square_b in [
            (2.37,2.37,9.07,13.83,'haze',True,True),
            (2.37,2.37,13.83,14,'light',True,True),
            (2.37,1.80,14,14,LINO,True,False),
            (1.80,1.80,14,9.13,'charcoal',False,False)]:
        a,b=list(ring(r,y,square_a)),list(ring(s,t,square_b))
        for i in range(len(a)):
            u,v=a[i],b[i]
            direction=(0,1,0) if y==t else ((u[0]-x)*(t-y),0,(u[2]-z)*(t-y))
            g.face([a[i-1],u,v,b[i-1]],c,direction)


def fore_gallery(g):
    g.group('Orlan structure Fore gallery')
    house(g,11.8,26.83,5.87,9.06,14.46,.88,upper=(5.57,11.8,26.53))
    house(g,12.77,25.24,3.98,14.43,16.58,.51,upper=(3.82,13.3,25.05))
    house(g,14.03,23.2,2.68,16.48,18.05,.50,upper=(2.51,14.03,22.95))
    for s in SIDES:
        x=8.93*s
        opening(g,x,16.92)
        house(g,19.36,24.78,2.27,9.05,12.07,.36,x=8.76*s,r=.085)
        house(g,14.42,19.47,.46,9.06,13.72,.1,x=6.17*s,r=.045)
        g.rail([(11.08*s,12.07,19.46),(11.08*s,12.07,24.45),
                (10.59*s,12.07,24.84),(6.65*s,12.07,24.84)],height=.89)
        g.rail([(11.2*s,14,14.66),(11.2*s,14,19.16)],height=.87)
        g.beam((x,9.15,19.44),(x,11.99,23.1),.12,.17,'steel')
        stair(g,s*7.37,24.55,12.07,20.06,14.00,.89)
        g.block((7.37*s,13.925,19.60),(1.2,.15,.98),'haze',.12,LINO)
        g.rail([(6.2*s,14.46,21.3),(6.2*s,14.46,25.5),
                (5.33*s,14.46,26.41),(2.28*s,14.46,26.41)],height=.88)
        # Catwalk stringer below the outboard rail
        g.beam((5.75*s,14.35,21.12),(5.75*s,14.35,25.95),1.1,.18,'haze')
        for z in (20.36,21.9,23.44):
            raft(g,10.36*s,12.07,z)
        portholes(g,11.04*s,10.58,(20.21,21.78,23.36))
        vents(g,x+2.37*s,16.83,11.20,2,h=1.61,w=1.27)
        col(g,4.52*s,14.46,24.9,.61,.48,'steel',12)
        pedestal(g,4.52*s,14.94,24.9,1,1.06)
        g.rod((s*5.25,14.45,22.4),(s*5.25,21.5,22.4),.065,'steel',6,.034)
        g.box((s*4.3,14.82,20.76),(.75,.72,.95),'light')
    # Face of the lower observation gallery
    for y,z in ((15.64,25.21),(17.36,23.17)):
        windows(g,(-1.96,z),(1.96,z),y,.41,5,0,1)
    col(g,0,16.58,24.28,.6,.77,'steel')
    pedestal(g,0,17.35,24.28,1,.94)
    col(g,0,18.05,21.11,.61,1.19,'steel',12,.38)
    pedestal(g,0,19.24,21.11,1,.96)


def bridge(g):
    g.group('Orlan structure Bridge')
    house(g,-10.16,14.45,9.26,8.85,12.11,.81)
    house(g,-9.6,14.36,8.02,12.05,14.72,.66)
    house(g,-9.16,13.54,6.42,14.57,17.78,.76,upper=(5.8,-9.08,13.21))
    house(g,-8.84,12.93,5.82,17.69,20.32,1.19,upper=(5.58,-8.64,12.72))
    # Back-raked glass front and the projecting roof over it.
    house(g,-4.21,12.79,5.65,20.24,23.44,1.88,
          upper=(5.89,-4.34,13.43),r=.24)
    g.group('Orlan bridge fittings')
    windows(g,(-3.79,13.46),(3.79,13.46),21.39,1.07,9,0,1)
    for s in SIDES:
        windows(g,(s*4.09,13.39),(s*5.9,11.58),21.39,1.07,3,.707*s,.707)
        windows(g,(s*5.92,11.42),(s*5.92,-1.62),21.39,1.07,13,s,0)
        windows(g,(s*5.87,11.42),(s*5.87,3.20),18.74,.61,9,s,0)
        portholes(g,9.26*s,10.81,[-8.26,-6.69,-5.24,-3.79,-2.36,-.9,.54,1.95,3.48])
        cross_pipes(g,8.03*s,.2,4.44,13.82)
        door(g,s*8.01,2.37,12.12)
        col(g,s*4.57,23.44,8.3,.32,.4,'steel')
        g.rod((s*4.57,23.84,8.3),(s*4.57,27.39,8.3),.065,'haze',6,.037)
        g.rail([(s*5.85,23.44,7.15),(s*5.85,23.44,11.53),
                (s*4.10,23.44,13.51),(s*.91,23.44,13.51)],height=.81)
        # Bridge wings with distinct lights, outer beams and bracing.
        house(g,-7.3,-3.01,3.61,19.08,19.54,.65,7.92*s)
        g.box((11.38*s,20.09,-5.12),(.23,1.18,3.5),'haze')
        g.box((11.38*s,20.71,-5.12),(.33,.10,3.61),'light')
        g.box((s*8.81,20.05,-3.19),(5.20,1.04,.18),'haze')
        g.rail([(11.22*s,19.54,-6.78),(10.75*s,19.54,-7.30),(6.18*s,19.54,-7.3)])
        for z in (-6.6,-4.93,-3.6):
            g.beam((s*6,15.92,z),(s*11.39,19.18,z),.19,.15,'steel')
        g.box((s*11.49,20.22,-4.29),(.19,.62,1.06),'rail')
        g.box((s*11.6,20.21,-4.29),(.10,.31,.76),'green' if s>0 else 'red')
        # Wide lower gallery carries the off-white spheres and the two
        # articulated search display bases, each on a raised octagonal raft.
        g.group('Orlan structure Navigation wing '+str(s))
        house(g,4.99,11.03,3.73,9.04,14.69,.75,10.32*s)
        house(g,6.,9.36,1.77,14.63,16.96,.81,9.53*s,r=.05)
        for z in (5.50,8.11,10.51):
            g.beam((s*9.23,9.52,z),(s*13.85,14.46,z),.22,.19,'steel')
        g.rail([(s*12.23,14.69,5.15),(s*13.36,14.69,5.15),(14*s,14.69,5.79),
                (14*s,14.69,10.20),(s*13.25,14.69,10.98),(s*11.51,14.69,10.98)],height=.94)
        aerial_pod(g,s*12.74,14.69,6.88,1.04,'silver')
        door(g,s*14.05,8.03,9.28)
        vents(g,14.05*s,8.02,12.92,3,h=1.38,w=1.07,step=1.31,ribs=8)
        safety(g,14.05*s,9.59,10.56,True)
        ladder(g,14.23*s,6.43,9.15,14.69)
        for z in (11.98,13.36):
            raft(g,11.8*s,deck(z),z)
        g.group('Orlan bridge fittings')
    house(g,-1.19,6.56,3.9,23.41,24.07,1.08)
    col(g,0,24.07,3.19,2.59,.46,'haze',24,2.36)
    col(g,0,24.53,3.19,2.32,.08,'rail',24)
    col(g,0,23.44,12.3,.45,1.1,'haze',10,.21)
    g.box((0,24.63,12.3),(2.12,.18,.41),'light')
    for s in SIDES:
        aerial_pod(g,s*2.88,23.44,10.46,.51)
    house(g,-9.38,-2.08,3.99,20.31,25.94,.97,upper=(3.77,-9.27,-2.42))
    for s in SIDES:
        g.box((s*3.80,24.43,-6.06),(.33,1.73,4.14),'haze')
        vents(g,s*3.97,-6.06,24.43,3,h=1.48,w=1.17,step=1.4)
    for x in (-1.84,1.84):
        g.block((x,26.41,-5.73),(3.2,1.01,4.80),'charcoal',.64,'black',.29)
        for j in range(7):
            g.box((x,26.94,-7.21+j*.49),(2.65,.08,.105),'steel')


def hood(g,name,y,z):
    g.group(name,(0,y,z))
    col(g,0,y,z,2.24,.31,'steel',24,2.2)
    col(g,0,y+.31,z,2.17,.77,'haze',24,1.98)
    col(g,0,y+1.08,z,1.99,.11,'light',24)
    g.block((0,y+1.95,z+.56),(3.36,1.74,2.44),'haze',.39,CAP,.21)
    # Revolve a shallow domed front over the tapered hood.
    d=np.array([0,.454,-.891])
    v=np.array([0,.891,.454])
    o=np.array([0,y+3.45,z-.34])
    def p(depth,a=0,b=0):
        return o+d*depth+v*b+(a,0,0)
    for r,t,h,c,r2 in [
        (1.51,-2.36,.42,'steel',1.81),(1.82,-1.94,1.82,'haze',2.57),
        (2.59,-.12,.22,'light',2.63),(2.62,.10,.06,'charcoal',2.62),
        (2.61,.16,.17,'steel',2.56),(2.55,.33,.13,'silver',2.53)]:
        g.rod(p(t),p(t+h),r,c,28,r2)
    # A continuous curved skin with smooth corner normals and one thin bead.
    ring=np.linspace(0,tau,28,endpoint=False)
    for j in range(10):
        b=j*tau/36
        depth=.45+1.79*sin(b)
        rr=2.53*cos(b)
        current=[p(depth,rr*cos(a),rr*sin(a)) for a in ring]
        n=np.array([(cos(a),0,0)+v*sin(a) for a in ring])*cos(b)/2.53+d*sin(b)/1.79
        n/=np.linalg.norm(n,axis=1)[:,None]
        if j:
            for i in range(len(ring)):
                g.put((last[i-1],current[i-1],last[i]),DOME,(old[i-1],n[i-1],old[i]))
                if j<9:
                    g.put((last[i],current[i-1],current[i]),DOME,(old[i],n[i-1],n[i]))
        last,old=current,n
    for s in SIDES:
        g.rod(p(-1.41,s*1.52,-.16),p(-1.41,s*2.15,-.16),.48,'light',12)
        g.rod(p(-1.41,s*2.15,-.16),p(-1.41,s*2.23,-.16),.26,'steel',10)
        g.beam((s*1.43,y+1.12,z+.44),p(-1.43,s*1.76,-.22),.28,.32,'haze')
        for q in (1.15,1.54):
            thread(g,p(-1.83,s*q,.82),p(-.05,s*q,2.14-q*.22),.082,'light')
    g.rod(p(-2.39),p(-2.79),1.08,'light',16,.92)
    g.rod(p(-2.79),p(-2.85),.78,'rail',16)


def lattice_screen(g,origin,w,h,sign,tilt,style,steps):
    """Faceted bowed screens with open mesh rather than transparent quads."""
    ox,oy,oz=origin
    angle=tilt*tau/360
    def p(u,v,d=0):
        z=d+.49*u*u
        return np.array([ox+w*.5*u,oy+v*h*.5*cos(angle)+z*sin(angle),
                         oz+sign*(z*cos(angle)-v*h*.5*sin(angle))])
    def span(v):
        if style=='trapezoid':
            return 1-.22*max(0.,abs(v)-.68)/.32
        if style=='oval':
            return sqrt(max(0.,1-v*v*.92))
        return 1-.55*max(0.,abs(v)-.16)/.84
    slices=(-1,-.68,.68,1) if style=='trapezoid' else (-1,-.16,.16,1)
    if style=='oval':
        slices=np.linspace(-1,1,13)
    rim=[(s*span(v),v) for s in SIDES for v in (slices if s==1 else slices[::-1])]
    for k,(u,v) in enumerate(rim):
        a,b=rim[k-1]
        for depth,color in [(0,'light'),(-.24,'haze')]:
            path=4 if v==b else 1
            q=np.linspace(a,u,path+1)
            t=np.linspace(b,v,path+1)
            for i in range(path):
                thread(g,p(q[i],t[i],depth),p(q[i+1],t[i+1],depth),.075,color)
        thread(g,p(u,v),p(u,v,-.24),.053,'steel')
    # Fine, two-sided strips are legible at grazing angles. They do not
    # consume a dedicated alpha material or make the whole dish opaque.
    for i,v in enumerate(np.linspace(-.97,.97,steps)):
        half=span(v)
        loc=np.linspace(-half,half,7)
        for a,b in pairwise(loc):
            s=.04/h
            g.face([p(a,v-s),p(a,v+s),p(b,v+s),p(b,v-s)],
                   'rail' if i%4 else 'steel',both=True)
    for u in np.linspace(-.968,.968,steps):
        if style=='oval':
            b=min(1.,sqrt(max(0.,(1-u*u)/.92)))
        elif style=='trapezoid':
            b=min(1.,.68+.32*(1.-abs(u))/.22)
        else:
            b=min(1.,.16+.84*(1.-abs(u))/.55)
        a=.046/w
        g.face([p(u-a,-b),p(u+a,-b),p(u+a,b),p(u-a,b)],'rail',both=True)
    # Reinforcement members on the rear frame and the interrupted feed arm.
    for u in (-.36,0,.36):
        b=min(1,sqrt((1-u*u)/.92)) if style=='oval' else 1
        thread(g,p(u,-b,-.24),p(u,b,-.24),.066,'haze')
    for v in (-.64,0,.64):
        q=np.linspace(-span(v),span(v),7)
        for a,b in pairwise(q):
            thread(g,p(a,v,-.24),p(b,v,-.24),.065,'steel')
    for s in SIDES:
        for t in SIDES:
            thread(g,p(.38*s,t*.79,-.24),p(0,0,-1.12),.096,'light')
            thread(g,p(.38*s,t*.79,-.24),p(.75*s,t*.09,-.24),.059,'haze')
    g.rod(p(0,0,-.96),p(0,0,-.25),.29,'haze',10,.57)
    for t in (-.62,.62):
        thread(g,p(.38,t),p(0,0,1.6),.053,'haze')
        thread(g,p(-.38,t),p(0,0,1.6),.053,'haze')
    g.rod(p(0,0,1.49),p(0,0,1.89),.16,'light',8,.19)
    g.rod(p(0,0,1.88),p(0,0,1.99),.19,'charcoal',8,.13)
    return p(0,0,-.95)


def aerials(g):
    hood(g,'Top Dome',24.61,3.19)
    hood(g,'Top Dome 2',21.75,-49.68)
    g.group('Fore aerial',(0,40.09,-15.32))
    col(g,0,40.09,-15.32,.93,4.78,'haze',16,.77)
    for h in (40.33,43.89,44.72):
        col(g,0,h,-15.32,.99,.14,'steel',16)
    p=lattice_screen(g,(0,45.04,-12.66),9.14,8.94,1,18,'octagon',37)
    q=lattice_screen(g,(0,43.92,-18.48),6.69,4.27,-1,25,'oval',23)
    g.rod((0,43.95,-15.32),p,.39,'steel',10)
    g.rod((0,43.95,-15.32),q,.31,'steel',10)
    for s in SIDES:
        thread(g,(s*.58,42.11,-15.32),(s*1.3,42.42,-12.16),.16,'light')
        thread(g,(s*.58,43.65,-15.32),(s*1.11,45.49,-17.24),.14,'steel')
    g.rod((0,44.74,-15.32),(0,50.89,-15.32),.157,'haze',8,.098)
    thread(g,(0,50.01,-15.32),(0,49.12,-13.68),.113)
    g.ball((0,50.89,-15.32),.133,'red',8,5)
    g.group('Aft aerial',(0,29.7,-41.36))
    col(g,0,29.7,-41.36,.67,2.12,'haze',12,.46)
    col(g,0,30.83,-41.36,.68,.26,'rail')
    p=lattice_screen(g,(0,31.76,-39.96),5.72,4.06,1,15,'trapezoid',22)
    g.rod((0,31.61,-41.36),p,.30,'steel',8)
    g.beam((0,31.51,-41.36),(0,31.63,-43.27),.43,.43,'light')
    pedestal(g,0,31.28,-43.05,-1,.91)


def mainmast(g):
    g.group('Orlan structure Main tower')
    house(g,-34.74,-10.,7.14,8.73,12.08,.54)
    house(g,-34.52,-9.41,6.97,12.04,14.67,.67)
    house(g,-23.21,-8.86,6.64,14.57,22.58,2.13,
          upper=(5.57,-22.16,-9.86),r=.068)
    house(g,-22.16,-9.86,5.57,22.42,31.32,2.13,
          upper=(4.34,-21.45,-11.12),r=.08)
    house(g,-21.45,-11.12,4.34,31.14,37,1.85,
          upper=(2.44,-19.35,-12.34),r=.14)
    # Raked uptake casing at the aft edge of the large tower
    raised(g,14.59,32.85,profile(3.21,-23.88,-17.31,.53),
           profile(2.16,-24.99,-17.83,.41),c=SHADE)
    raised(g,32.74,36.64,profile(2.2,-25.1,-17.83,.41),
           profile(1.97,-22.38,-17.88,.41),c='haze',top='charcoal')
    raised(g,36.58,37.14,profile(2.06,-22.45,-17.88,.41),
           profile(2.24,-22.99,-17.68,.41),c='steel',top='black')
    for j in range(6):
        g.box((0,37.18,-22.17+j*.71),(3.52,.083,.162),'rail')
    # A continuous walkway atop the canted sides, with the mast bearing.
    house(g,-19.07,-12.06,4.45,36.8,37.24,1.28,r=.03,top='steel')
    house(g,-23.23,-7.07,2.39,37.04,37.95,.68,r=.10,top='steel')
    col(g,0,37.93,-15.32,1.94,1.68,'haze',16,1.03)
    col(g,0,39.61,-15.32,1.04,.48,'steel',16)
    for z in (-20.65,-9.17):
        col(g,0,37.93,z,1.24,.87,CAP,16,.91)
        col(g,0,38.80,z,.91,.086,'light',16)
    g.group('Orlan tower galleries')
    for s in SIDES:
        # Thick compound spars and signal yards, deliberately without flags.
        g.beam((s*3.48,30.37,-12.25),(s*6.41,31.41,-10.65),.37,.54,'steel')
        g.beam((0,30.85,-10.81),(s*10.08,31.44,-7.51),.52,.41,'haze')
        g.beam((0,31.55,-10.98),(s*10.08,31.44,-7.51),.19,.25,'light')
        g.beam((0,31.52,-7.51),(s*10.08,31.52,-7.51),.38,.49,'haze')
        g.beam((0,30.48,-7.51),(s*10.08,30.48,-7.51),.17,.17,'steel')
        for j in range(6):
            a=s*1.67*j
            b=s*1.67*(j+1)
            g.beam((a,31.49,-7.51),(b,30.48,-7.51),.084,.093,'steel')
            g.beam((a,30.48,-7.51),(b,31.49,-7.51),.084,.093,'haze')
            thread(g,(b,30.48,-7.51),(s*(6.26+.73*j),19.49,-6.84),.018,'rail')
        g.rod((s*10,30.38,-7.51),(s*10,35.22,-7.51),.079,'steel',6,.045)
        g.ball((s*10,35.22,-7.51),.109,'red',7,4)
        g.rod((s*8.46,31.47,-7.51),(s*8.46,33.05,-7.51),.095,'haze',6,.051)
        # Repeated projecting electronics shelves with real gaps between decks.
        for x,y,z,d,r in [(7.01,17.92,-17.52,6.8,.7),(7.13,20.18,-15.82,4.67,.72),
                          (7.07,22.17,-15.82,4.67,.72),(6.75,26.06,-14.16,3.42,.84),
                          (6.59,28.09,-14.16,3.42,.84),(5.19,32.20,-15.24,3.54,.56),
                          (4.25,34.53,-15.66,2.38,.46)]:
            reach=x+1.06*r
            low=x-2.65
            g.block((s*(low+reach)*.5,y-.124,z),(reach-low,.247,d),'haze',.33,'steel')
            g.box((s*reach,y+.26,z),(.11,.75,d-.47),'haze')
            g.box((s*reach,y+.665,z),(.15,.06,d-.37),'light')
            for k in (-1,1):
                g.beam((s*(low+.47),y-1.11,z+k*.28*d),
                       (s*(reach-.11),y-.20,z+k*.28*d),.14,.11,'steel')
            if y>=26:
                aerial_pod(g,s*x,y,z,r,CAP)
            elif y>=20:
                g.rod((s*(x-1.16),y+.69,z),(s*(x+1.02),y+.92,z),.71,'haze',12,.77)
                g.rod((s*(x+1.02),y+.92,z),(s*(x+1.11),y+.93,z),.77,CAP,12,.69)
                g.rod((s*(x+1.11),y+.93,z),(s*(x+1.18),y+.94,z),.47,'light',12,.45)
            else:
                g.block((s*x,y+.74,z),(1.01,1.62,2.46),'haze',.21,'light')
                vents(g,s*(x+.51),z,y+.82,2,h=1.09,w=.7,step=.91,ribs=6)
        house(g,-18.11,-12.35,1.96,36.84,37.2,.28,x=2.65*s,r=.03,top='steel')
        col(g,3.92*s,37.2,-15.32,.29,1.43,'haze',9,.15)
        g.box((3.92*s,38.65,-15.32),(1.74,.22,.46),'light')
        g.rail([(s*4.22,37.25,-14.48),(s*4.22,37.25,-13.5),
                (s*3.08,37.25,-12.28),(s*2.48,37.25,-12.28)],height=.85)
        # Tall slender rods and the aerial stays extending down to the quarterdeck.
        for x,y,z,top in [(5.47,14.66,-30.41,27.92),(4.25,14.66,-29.52,28.45),
                          (7.18,20.18,-17.68,25.88)]:
            col(g,x*s,y,z,.139,.96,'steel',8,.083)
            col(g,x*s,y+.96,z,.075,top-y-.96,'light',6,.029)
        thread(g,(s*4.17,31.86,-20.4),(s*5.47,27.92,-30.41),.018,'rail')
        for z in (-43.6,-39.41):
            thread(g,(s*3.39,32.98,-21.59),(s*5.41,19.41,z),.023,'rail')
        portholes(g,s*7.14,10.48,(-32.8,-31.12,-29.44,-27.76,-26.08))
        door(g,s*7.14,-23.54,8.97)
        cross_pipes(g,s*6.97,-31.62,-25.54,13.43)
        vents(g,s*6.97,-19.95,13.43,4,h=1.52,w=1.36,step=1.56)
        g.rail([(s*7.05,14.67,-34.25),(s*7.05,14.67,-30.84),(s*7.05,14.67,-23.34)])
    g.beam((0,30.53,-7.52),(0,35.37,-7.52),.46,.46,'haze')
    g.box((0,35.37,-7.52),(2.1,.37,.69),'steel')
    g.beam((0,31.51,-7.51),(0,30.24,-11.24),.41,.63,'haze')
    g.beam((0,34.81,-7.51),(0,33.65,-11.81),.24,.38,'haze')
    for z in (-26.42,-32.19):
        aerial_pod(g,0,14.67,z,1.04,'silver')


def aft_house(g):
    g.group('Orlan structure After gallery')
    # The upper after gun sits directly on the low tapered extension.
    house(g,-69.04,-54.7,5.75,8.79,12.75,1.34,
          upper=(5.23,-68.93,-54.92),r=.27)
    house(g,-60.72,-34.06,7.86,8.80,14.68,1.58,
          upper=(7.22,-60.30,-34.28))
    house(g,-56,-34.93,6.53,14.55,17.22,.84,
          upper=(6.18,-55.76,-35.25),r=.24)
    house(g,-57.79,-47.73,3.8,17.08,18.19,.79,r=.12)
    house(g,-53.48,-45.58,4.27,17.09,21.16,.83,
          upper=(3.34,-52.25,-46.13),r=.23)
    col(g,0,21.15,-49.68,2.77,.43,'haze',20,2.51)
    col(g,0,21.58,-49.68,2.5,.17,'steel',20)
    g.group('Orlan after fittings')
    col(g,0,18.18,-56.56,1.12,.46,'haze',14,.97)
    pedestal(g,0,18.64,-56.56,-1,1.47)
    windows(g,(-2.87,-57.81),(2.87,-57.81),17.37,.48,7,0,-1)
    for s in SIDES:
        x=s*5.77
        house(g,-45.86,-42.87,1.43,17.20,17.44,.63,x,r=.06)
        pedestal(g,x,17.44,-44.3,-1,1.09)
        g.rail([(s*4.68,12.75,-67.61),(s*4.68,12.75,-62.51),
                (s*4.16,12.75,-60.78)],height=.89,spacing=1.6)
        g.rail([(s*4.19,17.22,-55.63),(s*5.67,17.22,-55.63),
                (s*6.28,17.22,-54.97),(s*6.28,17.22,-46.33)])
        g.rail([(s*6.28,17.22,-42.37),(s*6.28,17.22,-36.53),
                (s*5.12,17.22,-35.26),(s*3.51,17.22,-35.26)])
        g.rail([(s*3.51,21.16,-46.73),(s*3.51,21.16,-51.17),
                (s*2.83,21.16,-52.14),(s*1.43,21.16,-52.14)],height=.78)
        # Reverse-raked lower walk each side of the aft house
        house(g,-55.94,-40.12,1.01,11.50,11.86,.34,x=s*8.01,r=.10)
        g.rail([(s*8.02,11.86,-55.85),(s*8.91,11.86,-55.4),
                (s*8.91,11.86,-40.69),(s*8.22,11.86,-40.11)],height=.94)
        for z in np.arange(-54.9,-40.1,2.17):
            g.beam((7.74*s,10.43,z),(8.86*s,11.6,z),.13,.14,'steel')
        for z in (-54.09,-42.68):
            stair(g,s*9.39,z-2.86,deck(z-2.86),z,11.86)
            g.box((9.22*s,11.78,z+.17),(1.36,.16,.76),'haze')
        # Wide bank of portholes, vents and vertically staggered ladders
        portholes(g,s*7.77,10.19,(-57.04,-55.52,-53.97,-46.13,-44.59,-43.05))
        portholes(g,s*7.50,13.43,(-57.30,-55.71,-54.12,-52.56,-50.98))
        portholes(g,s*6.45,15.92,(-53.23,-51.71,-50.13,-48.55,-46.99))
        g.box((s*7.31,13.50,-47.21),(.34,1.37,3.54),'haze')
        vents(g,s*7.48,-47.21,13.52,3,h=1.09,w=.95,step=1.2,ribs=7)
        vents(g,s*7.65,-37.76,11.02,3,h=2.24,w=1.26,step=1.54)
        ladder(g,s*7.76,-38.46,12.19,14.68)
        for h in (12.36,14.16):
            g.box((s*7.42,h,-38.46),(.65,.063,.76),'haze')
        ladder(g,s*7.84,-52.22,8.92,11.86)
        ladder(g,s*7.77,-42.07,11.86,14.7)
        g.box((s*7.4,13.29,-44.92),(.34,.91,.91),'haze')
        safety(g,7.55*s,-44.92,13.29,True)
        door(g,s*7.68,-40.93,9.13)
        door(g,s*7.62,-50.11,9.13)
        door(g,s*6.37,-37.08,14.71)
        cross_pipes(g,s*6.29,-42.56,-38.97,16.18)
        windows(g,(s*3.81,-56.82),(s*3.81,-53.66),17.42,.47,4,s,0)
        # Equipment locker on the side of the low roof
        g.block((s*4.28,13.07,-62.18),(1.22,.64,1.84),'haze',.15,'light')
        g.box((s*4.28,13.42,-62.18),(1.04,.063,1.52),'steel')
        for z in (-65.38,-63.5,-61.62):
            g.rod((s*5.4,10.37,z),(s*5.68,10.37,z),.19,'rail',8)
        col(g,3*s,17.22,-53.96,.14,4.83,'haze',6,.052)
        col(g,3*s,22.05,-53.96,.061,4.09,'rail',6,.024)


def funnel(g):
    g.group('Orlan structure After tower')
    house(g,-45.55,-36.83,4.47,17.14,20.01,1.30,
          upper=(3.84,-45.28,-37.08))
    house(g,-45.28,-37.08,3.84,19.86,24.34,1.16,
          upper=(2.88,-43.8,-38.41),r=.16)
    house(g,-43.8,-38.41,2.88,24.19,28.28,.97,
          upper=(1.34,-42.34,-40.11),r=.13)
    # Secondary upper platform on a dog-legged mast.
    house(g,-43.45,-36.47,2.13,28.18,29.45,.46,r=.08)
    col(g,0,29.43,-41.36,.97,.27,'steel',16,.78)
    raised(g,17.16,27.87,profile(1.13,-39.02,-37.61,.3),
           profile(.83,-37.01,-35.46,.22),'steel')
    g.block((0,30.14,-36.23),(1.67,5.18,1.56),'steel',.29,'haze',.14)
    col(g,0,32.62,-36.23,.56,1.46,'steel',10,.39)
    col(g,0,34.06,-36.23,1.68,.22,'charcoal',18,2.07)
    col(g,0,34.28,-36.23,2.23,.18,'haze',24)
    col(g,0,34.46,-36.23,2.10,.041,'steel',24)
    # Louver bands around the facets of the aft tower.
    g.group('Orlan after tower fittings')
    for s in SIDES:
        g.beam((0,27.92,-37.09),(s*4.85,28.05,-36.1),.23,.19,'haze')
        g.beam((0,20.65,-38.26),(s*4.85,28.05,-36.1),.17,.23,'steel')
        thread(g,(s*4.85,28.05,-36.1),(s*2.42,32.42,-36.1),.025,'light')
        thread(g,(s*2.42,32.42,-36.1),(0,32.42,-36.1),.05,'light')
        thread(g,(s*4.85,28.05,-36.1),(s*4.85,29.48,-36.1),.041,'light')
        g.beam((s*.25,33.11,-36.11),(s*1.93,34.27,-36.12),.095,.13,'light')
        for z in (-42.83,-39.78):
            g.beam((s*2.76,23.44,z),(s*1.46,27.96,-41.38+(z+41.38)*.33),.14,.11,'light')
        g.block((s*3.29,22.61,-41.21),(1.53,.27,3.39),'steel',.39,CAP)
        g.block((s*3.49,22.04,-41.21),(1.14,1.17,2.49),'steel',.37,CAP,.17)
        vents(g,s*4.02,-41.19,21.97,2,h=.7,w=.72,step=.91,ribs=5)
        g.block((s*2.63,24.26,-41.25),(1.26,.15,2.88),'steel',.23,'light')
        col(g,s*2.89,24.33,-41.25,.25,.65,'steel',8,.2)
        aerial_pod(g,2.89*s,24.98,-41.25,.49,'light')
        g.block((s*2.36,19.98,-44.98),(2.17,.22,1.45),'haze',.28,'steel')
        g.rail([(s*3.18,20.09,-44.94),(s*3.18,20.09,-45.56),
                (s*1.76,20.09,-45.56)],height=.83)
        thread(g,(s*1.05,29.29,-36.66),(s*3.41,18.25,-45.32),.025,'rail')
        thread(g,(s*5.41,19.41,-43.6),(s*4.7,17.18,-43.6),.055,'light')
        thread(g,(s*5.41,19.41,-39.41),(s*4.7,17.22,-39.41),.055,'light')
        for x in (2.24,2.88):
            col(g,x*s,17.22,-36.64,.18,2.73,'haze',8)
            col(g,x*s,19.95,-36.64,.23,.09,'steel',8)
    # Aft observation deck and stout offset whip
    g.beam((0,27.40,-41.88),(0,27.54,-46.63),.64,.42,'haze')
    g.beam((0,24.49,-43.43),(0,27.38,-46.43),.2,.22,'steel')
    col(g,0,27.73,-46.58,.12,4.79,'haze',7,.044)


def launch(g,s,x,y,z,length,beam,style):
    # Four distinct cabin boats. Stations narrow into the forefoot and
    # roll above the rub rail, with a sheer that rises rapidly near the stem.
    def q(u,v,t):
        return (s*x+u*beam*.5,y+v,z+t*length)
    frames=[(-.5,.74,.04),(-.38,.88,0),(-.15,.98,-.05),(.14,1,-.03),
            (.31,.81,.07),(.42,.49,.21),(.5,.041,.46)]
    rings=[]
    for a,w,rise in frames:
        c=rise*style
        rings.append([q(i*w,v*style+c,a) for i,v in (
            (0,.05),(-.74,.35),(-1,.94),(-.93,1.22),(.93,1.22),(1,.94),(.74,.35))])
    for j,(a,b) in enumerate(pairwise(rings)):
        g.loft(a,b,'cream',top=j==len(rings)-2 and 'light',bottom=j==0 and 'haze')
        for i in (2,5):
            g.rod(a[i],b[i],.091,'rubber',6,caps=False)
        for i in (1,6):
            thread(g,a[i],b[i],.08,'bottom')
    # Raised deck, pilothouse and cambered forepeak
    g.block(q(0,1.19*style,-.022),(beam*.82,.23,length*.69),'tan',.39,'cream')
    g.block(q(0,1.67*style,-.039),(beam*.72,1.06*style,length*.54),'white',.41,'light',.15)
    g.block(q(0,2.3*style,.051),(beam*.57,.80*style,length*.24),'haze',.22,'steel',.113)
    g.block(q(0,2.79*style,.051),(beam*.61,.18*style,length*.257),'white',.12,'cream')
    xx=s*x
    windows(g,(xx-.21*beam,z+.172*length),(xx+.21*beam,z+.172*length),
            y+2.17*style,.43*style,3,0,1)
    for u in SIDES:
        windows(g,(xx+u*.284*beam,z-.048*length),(xx+u*.284*beam,z+.14*length),
                y+2.17*style,.41*style,3,u,0)
        windows(g,(xx+u*.351*beam,z-.233*length),(xx+u*.351*beam,z+.15*length),
                y+1.67*style,.31*style,5,u,0)
        g.rail([q(u*.74,1.24*style,.24),q(u*.54,1.39*style,.36),
                q(u*.05,1.69*style,.48)],height=.46,spacing=1.05,r=.016)
    g.box(q(0,2.96*style,.02),(.58,.21,.36),'orange')
    g.rod(q(0,2.77*style,.10),q(0,3.69*style,.10),.048,'steel',5,.027)
    g.box(q(0,1.43*style,-.38),(1.03,.31,.71),'steel')
    # Cradles and davits with actual sheaves and suspension ropes
    for t in (-.34,.29):
        az=z+t*length
        g.block((s*x,y-.15,az),(beam*.78,.36,.25),'rail',.08,'rubber')
        for u in SIDES:
            g.beam(q(u*.66,-.19,t),q(u*.79,.50,t),.16,.16,'steel')
        bx=x-beam*.62
        start=(s*bx,deck(az)-.046,az)
        elbow=(s*(bx-.24),y+2.78*style,az)
        tip=(s*x,y+3.46*style,az)
        g.rod(start,elbow,.207,'haze',8,.156)
        g.rod(elbow,tip,.16,'haze',8,.093)
        g.rod((s*bx,y+1.17,az),tip,.082,'steel',6)
        g.rod((s*x,tip[1],az-.16),(s*x,tip[1],az+.16),.187,'rail',8)
        for u in (-.51,.51):
            thread(g,tip,q(u,1.21*style,t),.025,'rail')
        for h in (0.,.67):
            col(g,s*bx,start[1]+h,az,.32,.11,'steel')
        g.beam((s*bx,start[1]+.58,az),(s*x,y-.25,az),.24,.23,'haze')
        g.beam((s*(bx-.18),y-.26,az),(s*x,y-.26,az),.25,.21,'steel')


def davit(g,s):
    # Inclined side cranes. Box lattice booms keep open triangles visible
    # from both the front and sides, even with no transparent material.
    x=10.72*s
    z=-41.62
    h=deck(z)
    col(g,x,h-.035,z,.94,1.07,'haze',12,.85)
    col(g,x,h+1.035,z,.87,.23,'rail',12)
    col(g,x,h+1.265,z,.71,2.21,'light',12,.42)
    g.block((x,12.71,z),(1.68,1.22,2.31),'haze',.26,'steel')
    g.block((x,13.73,z-.49),(1.43,1.12,1.16),'light',.18,CAP)
    g.box((x+s*.712,13.88,z-.47),(.06,.45,.79),'glass')
    g.box((x,13.89,z+.086),(1.10,.47,.091),'glass')
    g.box((x,14.32,z-.51),(1.57,.097,1.35),'steel')
    def location(t,u,v):
        return np.array([s*(10.72-1.94*t+u*(.68-.43*t)),
                         13.47+3.86*t+v*(.54-.25*t),z+11.70*t])
    for i in range(8):
        a,b=i/8,(i+1)/8
        for sign in SIDES:
            for v in SIDES:
                g.rod(location(a,sign,v),location(b,sign,v),.066,'haze',5,caps=False)
            g.beam(location(a,sign,-1),location(a,sign,1),.095,.083,'light')
            g.beam(location(a,-1,sign),location(a,1,sign),.082,.071,'light')
            g.beam(location(a,sign,(-1)**i),location(b,sign,(-1)**(i+1)),.061,.07,'steel')
            g.beam(location(a,(-1)**i,sign),location(b,(-1)**(i+1),sign),.061,.07,'steel')
    for u in SIDES:
        tip=(x+u*.36,17.59,z-.49)
        g.rod((x+u*.64,13.21,z-.99),tip,.095,'haze',6)
        g.rod(location(.11,u,1),tip,.081,'haze',6)
        thread(g,tip,location(1,u,1),.024,'rail')
        thread(g,tip,location(.49,u,1),.027,'rail')
        thread(g,location(.99,u,-1),location(.99,0,-4),.024,'rail')
    g.rod(location(1,-1.34,0),location(1,1.34,0),.35,'steel',10)
    g.ball(location(.99,0,-4),.145,'brass',7,5)
    g.ring(location(.99,0,-4.76),.12,.041,'steel',12,(1,0,0),4)


def tenders(g):
    for s in SIDES:
        g.group('Orlan launches '+str(s))
        launch(g,s,12.82,11.71,-4.32,12.49,3.84,1.0)
        launch(g,s,12.74,10.51,-21.57,9.27 if s>0 else 10.96,2.93,.84)
        # Repeated life rafts at the boat deck edges
        for z in (-8.93,-7.12,-5.30,-3.48,-1.66,.16,1.98,3.8):
            raft(g,13.34*s,deck(z),z)
        for z in (-22.44,-20.71):
            raft(g,13.38*s,deck(z),z)
        g.group('Orlan structure Boat workshop '+str(s))
        house(g,-16.46,-11.57,2.96,8.91,12.18,.56,x=11.14*s)
        g.rail([(s*11.83,12.18,-16.51),(s*13.40,12.18,-16.51),
                (s*14.05,12.18,-15.86),(s*14.05,12.18,-12.14),
                (s*13.32,12.18,-11.52),(s*11.9,12.18,-11.52)],height=.88)
        aerial_pod(g,12.55*s,12.18,-13.68,1.04,CAP)
        door(g,s*14.1,-13.38,9.11)
        safety(g,s*14.1,-15.16,10.28,True)
        g.block((s*8.22,12.08,-12.47),(1.69,.2,1.13),'haze',.15,LINO)
        g.beam((s*8.18,10.06,-12.45),(s*7.47,12,-12.51),.21,.19,'steel')
        stair(g,s*8.13,-15.59,deck(-15.59),-12.77,12.18)
        g.group('Orlan boat crane '+str(s))
        davit(g,s)
        # Smaller open handling deck below the aft tower
        for z in (-33.38,-31.79):
            raft(g,12.14*s,deck(z),z)
        g.block((s*11.71,deck(-50.25)+.38,-50.25),(1.17,.81,2.78),'haze',.17,'steel')
        for z in (-51.01,-49.48):
            col(g,11.71*s,deck(z)+.76,z,.27,.39,'steel')
            col(g,11.71*s,deck(z)+1.15,z,.34,.08,'light')


def skin_details(g):
    """External walkways, exhaust grilles, spares and service trunking."""
    for s in SIDES:
        g.group('Orlan machinery galleries '+str(s))
        # Isolated sections avoid a floating horizontal stripe between decks.
        for h,x,z,l in ((24.11,5.73,-18.05,3.98),(29.46,4.91,-17.29,4.02),
                        (32.72,3.89,-15.10,3.84)):
            g.block((s*x,h-.083,z),(2.12,.166,l),'haze',.19,'steel')
            g.rail([(s*(x+.48),h,z-l/2+.065),
                    (s*(x+1.01),h,z-l/2+.30),
                    (s*(x+1.01),h,z+l/2-.30),
                    (s*(x+.58),h,z+l/2-.065)],height=.79,spacing=1.84,r=.025)
            for u in (-1,1):
                g.beam((s*(x+.93),h-.10,z+u*l*.36),
                       (s*(x-.77),h-1.11,z+u*l*.36),.105,.113,'steel')
        for x,y,z in [(5.31,25.39,-18.51),(4.59,30.41,-18.4)]:
            g.box((s*(x-.12),y,z),(.39,1.56,1.26),'haze')
            vents(g,s*(x+.063),z,y,1,h=1.25,w=.99,ribs=10)
        # Chequered tall vent with an actual recessed louvre stack.
        for h,x,z,w,n in [(19.08,2.52,-23.48,1.73,2),(24.17,2.37,-23.90,1.18,2),
                          (29.71,2.26,-24.19,.86,2)]:
            g.block((s*(x-.29),h,z),(.99,3.79,w+.45),'haze',.089,'steel')
            for j in range(n):
                y=h+1.85*(j-(n-1)*.5)
                vents(g,s*(x+.21),z,y,1,h=1.53,w=w,ribs=9)
        for k in (-1,1):
            g.rod((s*5.87,14.61,-22.10+k*.23),(s*4.86,22.58,-21.0+k*.23),
                  .102,'light',7,.076)
            g.beam((s*4.86,22.58,-21.0+k*.23),(s*4.37,22.58,-20.56+k*.23),.18,.15,'steel')
            g.beam((s*5.87,14.61,-22.10+k*.23),(s*5.98,14.58,-22.16+k*.23),.17,.13,'steel')
        # Side ladders above the broad upper deck, a spare raft locker,
        # and a ventilation hood by the base of each short wire aerial.
        ladder(g,s*6.96,-19.79,14.67,18.05,.51)
        g.block((s*3.48,15.10,-26.44),(2.05,.92,3.31),'haze',.23,'light',.06)
        g.box((s*3.48,15.57,-26.44),(1.85,.09,3.11),'steel')
        for k in (-1,1):
            g.box((s*3.48,15.65,-26.44+k*.74),(1.78,.09,1.41),'light')
            g.box((s*4.31,15.72,-26.44+k*.74),(.08,.063,.34),'rail')
        g.block((s*3.26,14.97,-31.58),(2.94,.63,2.48),'steel',.17,'haze',.12)
        for j in range(7):
            g.box((s*3.26,15.32,-32.49+j*.30),(2.48,.082,.135),'rail')
        g.rod((s*1.41,14.64,-30.58),(s*1.41,15.84,-30.58),.25,'light',10)
        col(g,1.41*s,15.84,-30.58,.35,.19,'steel',10)

        g.group('Orlan bridge walk '+str(s))
        # Wraparound platforms in front of the bridge, with narrow illuminated
        # paint lines standing clear of the rust-coloured anti-skid surface.
        house(g,2.42,12.99,.84,17.42,17.83,.23,x=6.01*s,r=.10)
        g.rail([(6.73*s,17.83,2.81),(6.73*s,17.83,11.97),
                (6.32*s,17.83,12.94),(5.14*s,17.83,12.94)],
               height=.80,r=.024)
        for z in (3.03,5.87,8.71,11.55):
            g.beam((6.82*s,17.62,z),(5.95*s,16.54,z),.14,.11,'steel')
        for z in (5.20,11.03):
            g.box((s*6.05,16.11,z),(.44,1.77,1.13),'haze')
            vents(g,s*6.27,z,16.12,1,h=1.34,w=.83,ribs=8)
        g.block((s*6.01,19.94,.94),(.65,.39,1.34),'light',.08,'steel')
        g.beam((s*5.49,18.09,.94),(s*6.27,19.79,.94),.11,.16,'steel')
        thread(g,(s*6.05,20.05,.94),(s*6.05,24.76,.94),.039,'light')
        g.block((s*5.27,13.43,24.67),(1.13,1.29,1.65),'haze',.11,'light')
        # Face detail on the observation deck stepped down ahead of the bridge.
        x=s*3.02
        g.box((x,11.10,26.774),(1.22,2.25,.25),'steel')
        g.box((x,11.10,26.912),(1.04,2.05,.06),'haze')
        g.box((x,11.05,26.958),(.41,.07,.07),'rail')
        for z in (20.88,23.20):
            g.rod((s*3.77,15.45,z),(s*4.11,15.45,z),.19,'steel',8)
            g.rod((s*4.11,15.45,z),(s*4.14,15.45,z),.15,'glass',8)
        g.group('Orlan after fittings')
        for z in (-65.38,-63.5,-61.62):
            g.rod((s*5.66,10.37,z),(s*5.72,10.37,z),.14,'glass',8)
        # Pair of caged ladders on the low after face.
        g.group('Orlan after fittings')
        for q in (2.24,2.84):
            thread(g,(s*q,8.89,-69.15),(s*q,13.34,-69.15),.049,'light')
            for h in (9.35,11.17,12.52):
                thread(g,(s*q,h,-69.15),(s*q,h,-68.76),.046,'steel')
            thread(g,(s*q,13.34,-69.15),(s*q,13.34,-68.89),.049,'light')
        for h in np.arange(9.27,12.81,.32):
            thread(g,(s*2.24,h,-69.15),(s*2.84,h,-69.15),.034,'steel')
    g.group('Orlan bridge walk')
    for x in (-1.13,1.13):
        g.box((x,13.20,26.65),(1.92,.96,.30),'steel')
        for j in range(6):
            g.box((x,12.84+j*.14,26.82),(1.81,.079,.086),'haze')
    g.box((0,11.36,26.74),(1.44,.76,.32),'haze')
    g.box((0,11.39,26.92),(1.28,.39,.066),'glass')
    g.group('Orlan after fittings')
    g.box((0,10.32,-69.03),(1.34,2.32,.22),'steel')
    g.box((0,10.32,-69.16),(1.11,2.11,.10),'light')
    g.box((-.25,10.32,-69.23),(.36,.052,.09),'rail')


def build(g):
    fore_gallery(g)
    bridge(g)
    mainmast(g)
    aerials(g)
    aft_house(g)
    funnel(g)
    tenders(g)
    skin_details(g)
