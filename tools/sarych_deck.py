"""Prj.956 deck houses, terraces, deck furniture, service boats and stern gear.
Details use CWNP's palette and tools. Each gallery, small boat and segment of
rail follows its own section of the ship when the model breaks up in the game."""
from math import ceil,cos,sin,tau
from itertools import pairwise
import numpy as np
from tico_draw import unit
from tico_towers import door,vents,safety,ladder,stair
from orlan_towers import (house,raised,profile,portholes,cross_pipes,raft,windows,
                          thread,col, LINO, SIDES)
from orlan_deck import bulwark
from sarych_hull import STERN, width, deck, side_x, transom_z

UP=(0,1,0)
SLATE='#778995'
PLATFORM='#854b41'


def islands(g):
    # The aft deckhouse has a wedge at the stern and a wider upper landing.
    g.group('Quarterdeck gallery')
    shape=[(-2.31,-48.86),(2.31,-48.86),(6.07,-42.25),(6.07,-34.2),(-6.07,-34.2),(-6.07,-42.25)]
    raised(g,4.52,7.165,shape)
    raised(g,7.165,7.29,[(x*1.018,z-.05) for x,z in shape],c='light',top=LINO)
    g.group('Flight deck lower')
    house(g,-34.4,-13.40,6.07,4.52,7.29,cut=.45,r=.11)
    g.group('Flight deck')
    # Flat, dark touchdown platform with tie-down rails leading to the
    # hangar. This upper slab is aft of the two stepped side galleries.
    shape=[(-3.3,-39.55),(3.3,-39.55),(6.07,-34.34),(6.07,-13.45),(-6.07,-13.45),(-6.07,-34.34)]
    raised(g,7.25,9.78,shape)
    raised(g,9.775,9.92,[(x*1.02,z-.04) for x,z in shape],c='light',top=LINO)
    raised(g,9.918,9.935,[(x*.98,min(z,-25.99)) for x,z in shape],c=PLATFORM,top=PLATFORM)
    for s in SIDES:
        g.box((s*2.35,9.95,-29.68),(.11,.025,7.1),'silver')
        g.box((s*2.46,9.95,-29.68),(.07,.025,7.1),'rail')
        g.box((s*4.85,9.947,-31.37),(.105,.025,8.52),'cream')
        for z in np.arange(-35.,-27.,1.16):
            g.rod((s*4.52,9.935,z),(s*4.52,9.961,z),.086,'charcoal',6)
        g.beam((s*4.85,9.95,-35.63),(s*2.96,9.95,-39.21),.108,.023,'cream')
        g.box((s*.922,9.978,-33.16),(.32,.021,2.52),'white')
        g.box((s*3.86,9.99,-33.16),(.72,.02,.096),'white')
    g.box((0,9.989,-33.16),(1.72,.026,.32),'white')
    g.box((0,9.949,-39.21),(6.01,.021,.12),'cream')
    g.box((0,9.953,-27.1),(9.72,.021,.1),'cream')
    for i in range(56):
        def path(j,r):
            t=tau*j/56
            return (cos(t)*r,9.967,sin(t)*r-33.16)
        g.face([path(i,3.54),path(i+1,3.54),path(i+1,3.72),path(i,3.72)],'cream',UP)
    g.group('Midships trunk')
    house(g,-13.68,15.48,4.08,4.50,7.29,cut=.27,r=.09)
    g.group('Forecastle terrace')
    shape=[(-4.08,15.3),(4.08,15.3),(4.08,37.88),(2.04,42.59),
           (-2.04,42.59),(-4.08,37.88)]
    raised(g,4.65,9.51,shape)
    raised(g,9.51,9.63,[(x*1.02,z+.03) for x,z in shape],c='light',top=LINO)
    for s,side in zip(SIDES,['port','starboard']):
        g.group('Aft wing '+side)
        foot=[(s*x,z) for x,z in [(5.9,-28.08),(6.83,-28.08),(8.64,-26.68),
                (8.64,-23.25),(6.15,-19.81),(5.9,-19.81)]]
        raised(g,9.71,9.92,foot,c='haze',top=LINO)
        for z in (-26.5,-25.,-23.4):
            q=[(6*s,7.36,z),(8.5*s,9.73,z),(6*s,9.73,z)]
            g.loft(q,np.add(q,(0,0,.12)),SLATE)
        for y in (7.14,9.71):
            g.box((6.105*s,y,-30.68),(.15,.13,7.2),'light')
        safety(g,6.07*s,-29.13,8.39,True)
        door(g,s*6.07,-27.77,7.29)
        door(g,s*6.07,-28.41,4.7)
        door(g,s*6.07,-38.75,4.7)
        portholes(g,s*6.07,8.74,(-33.4,-31.4,-30.1))
        portholes(g,s*6.07,6.18,(-26.5,-25.4,-22.3,-20.4,-19.73,-18.95,-16.3,-14.5),.136)
        vents(g,s*6.07,-36.3,5.99,2,1.08,.88,1.21,6)
        vents(g,s*6.07,-23.18,8.74,2,1.01,1.18,1.39,6)
        cross_pipes(g,s*6.07,-26.1,-15.58,5.21)
        ladder(g,s*6.23,-34.8,4.63,7.80)
        safety(g,s*6.07,-40.3,6.1,True)
        g.rail([(2.32*s,7.29,-48.8),(6*s,7.29,-42.22),(6*s,7.29,-39.1)],'light',.90,1.76,.026)
        g.rail([(6.12*s,9.92,-27.99),(6.83*s,9.92,-27.99),(8.49*s,9.92,-26.63)],'light',.62,1.53,.022)
        # Flared safety mesh below the sides of the raised landing area.
        for j in range(3):
            z=-34.98+j*2.36
            for k in (0,1):
                g.beam((6.11*s,9.77,z+k*2.21),(7.13*s,10.05,z+k*2.21),.066,.066,'light')
            for k in range(6):
                t=k/5
                thread(g,((6.11+1.02*t)*s,9.77+.28*t,z),((6.11+1.02*t)*s,9.77+.28*t,z+2.21),
                       .019 if k<5 else .039,'rail' if k<5 else 'light')
            for k in range(1,7):
                t=z+k*2.21/7
                thread(g,(6.11*s,9.77,t),(7.13*s,10.05,t),.016,'rail')
        g.group('Aft utility '+side)
        for i in range(4):
            z=-30.7-i*1.42
            raft(g,s*7.72,4.69,z)
            raft(g,s*7.72,5.64,z)
            g.beam((s*7.37,4.6,z),(s*7.37,6.48,z),.11,.12,'steel')
        g.block((7.22*s,5.03,-38.75),(.84,.72,4.53),'haze',.12,'light')
        g.box((s*7.67,5.17,-38.75),(.055,.175,3.98),'steel')
        g.group('Forward companionway '+side)
        portholes(g,s*4.08,8.68,(26.16,28.27,29.03,31.04,32.19,35.04),.157)
        vents(g,4.08*s,36.73,8.67,1,.95,.83,1.,7)
        door(g,s*4.08,30.05,7.61)
        safety(g,s*4.08,34.07,8.57,True)
        cross_pipes(g,s*4.08,27.3,36.9,9.11)
        g.rail([(4.10*s,9.63,26.31),(4.10*s,9.63,37.82),(2*s,9.63,42.56)],
               'light',.88,1.83,.027)
        stair(g,s*1.21,44.52,deck(44.52),42.57,9.63)
        for v in (0,1):
            x=s*(2.62+v*.78)
            g.beam((x,deck(42.86),42.86),(x,8.99,42.86),.114,.10,'steel')
            g.rod((x,8.91,42.86),(x,9.06,42.86),.169,'haze',8)


def launch(g,s,x,y,z,length,beam,style):
    # CWNP tender silhouette with a raised roof. The sides narrow and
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
        start=(s*bx,7.25,az)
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


def bitts(g,x,z):
    y = deck(z)
    g.block((x,y+.035,z),(.78,.18,1.65),'steel',.118)
    for v in (-.436,.436):
        g.rod((x,y+.11,z+v),(x,y+.655,z+v),.185,'charcoal',8,.178,caps=False)
        g.rod((x,y+.65,z+v),(x,y+.716,z+v),.229,'steel',8)


def hatch(g,x,z,size=1.):
    y = deck(z)
    g.block((x,y+.066,z),(1.15*size,.25,1.61*size),'steel',.163,'haze')
    g.block((x,y+.205,z),(1.03*size,.11,1.5*size),'light',.139,'haze')
    g.box((x,y+.275,z),(.291,.063,.071),'silver')
    for k in (-1,1):
        g.box((x+.48*size,y+.196,z+k*.42*size),(.19,.109,.137),'rail')


def capstan(g,x,z,r=.485):
    y = deck(z)
    for a,b,r0,r1,colour in ((-.096,.12,1.16,1.05,'steel'),(.12,.27,1.,.84,'haze'),
                              (.27,.86,.716,.716,'charcoal'),(.86,.932,.82,1.,'light'),
                              (.932,.98,1.,1.,'steel')):
        g.rod((x,y+a,z),(x,y+b,z),r*r0,colour,12,r*r1,caps=b in (.12,.27,.932,.98))


def windlass(g,s,side):
    g.group('Windlass '+side)
    x = s*1.72
    z = 63.71
    capstan(g,x,z,.64)
    capstan(g,s*3.91,44.22,.49)
    g.block((s*1.46,deck(64.95)+.183,64.95),(1.06,.53,.94),'steel',.115,'light')
    g.rod((s*1.05,deck(64.95)+.62,64.95),(s*2.08,deck(64.95)+.62,64.95),.223,'charcoal')
    g.group('Chain and hawse '+side)
    # Interlocking links alternate their plane along the short run on deck.
    def point(t):
        dz=65.02+8.54*t
        return (s*(1.72-.55*t),deck(dz)+.145+.68*max(0.,1-t*6)**2,dz)
    for i in range(28):
        c = np.array(point(i/27))
        a = np.array([1.,0.,0.]) if i%2 else np.array([0.,1.,0.])
        b = unit(np.subtract(point((i+.5)/27),point((i-.5)/27)))
        shape = [c+a*(.122*cos(j*tau/6))+b*(.228*sin(j*tau/6)) for j in range(6)]
        for p,q in zip(shape,shape[1:]+shape[:1]):
            g.rod(p,q,.049,'charcoal',4,caps=False)
    y = deck(73.56)
    g.block((1.17*s,y+.089,73.56),(.944,.376,2.1),'steel',.24,'haze')
    g.rod((1.17*s,y+.275,73.56),(1.17*s,y+.298,73.56),.376,'charcoal',12)
    g.ring((1.17*s,y+.306,73.56),.39,.066,'light',14,m=4)
    # Stockless anchor resting against the curved shell, flukes swept up.
    z = 73.06
    y = deck(z)-1.96
    def p(h,v,offset):
        return (s*(side_x(z+v,y+h)+offset),y+h,z+v)
    axis = np.array([s,-.26,.33])
    g.rod(p(0,0,-.24),p(0,0,.138),.651,'steel',16)
    g.rod(p(0,0,.131),p(0,0,.172),.487,'charcoal',16)
    g.ring(p(0,0,.154),.542,.1,'haze',16,axis,5)
    g.beam(p(.03,0,.04),p(-1.06,-.2,.37),.29,.35,'rail')
    for k in (-1,1):
        a,b = p(-1.03,-.20,.36),p(-.95,k*.68-.2,.35)
        g.beam(a,b,.31,.342,'steel')
        g.beam(b,p(-.49,k*.881-.2,.31),.29,.297,'rail')
        def fluke(offset):
            return [p(h,k*v-.2,off+offset) for h,v,off in (
                (-.74,.64,.34),(-.76,1.04,.34),(.012,.962,.193),(-.18,.74,.18))]
        g.loft(fluke(-.063),fluke(.07),'steel')


def driveline(g):
    g.group('Rudder',(0,-3.0,-71.05))
    g.rod((0,-3.11,-71.05),(0,-.8,-71.05),.178,'bottom',10)
    def section(y,a,b,w):
        return [(u*w,y,a+(b-a)*t) for u,t in [(-.09,0),(.09,0),(.54,.42),(.91,.67),
                 (1,.81),(.77,.94),(0,1),(-.77,.94),(-1,.81),(-.91,.67),(-.54,.42)]]
    g.loft(section(-5.65,-73.72,-70.29,.17),section(-1.69,-73.43,-69.43,.22),'bottom')
    for s,side in zip(SIDES,['port','starboard']):
        screw(g,s,side)


def screw(g,s,side):
    x,y,z=s*3.48,-4.47,-66.54
    def axle(t):
        return (x,y+.033*(t-z),t)
    g.group('Shaft alley '+side)
    g.rod(axle(-66.43),axle(-38.3),.188,'bottom',10,.29)
    for k in (-64.98,-59.2):
        for j in SIDES:
            g.beam(axle(k),(x+j*1.48,-.63,k+.44),.16,.33,'bottom')
        g.rod(axle(k-.61),axle(k+.61),.38,'bottom',10)
    g.rod(axle(-45.2),axle(-37.1),.31,'bottom',12,.82)
    # Opposite rotations, blade roots buried into the spindle.
    g.group('Screw '+side,(x,y,z))
    for a,b,r0,r1 in ((-.97,-.57,0.,.30),(-.57,.22,.30,.40),(.22,.62,.40,.28)):
        g.rod((x,y,z+a),(x,y,z+b),r0,'brass',14,r1,caps=False)
    g.rod((x,y,z+.62),(x,y,z+.67),.28,'brass',14)
    for j in range(5):
        rims = []
        # Ring sections have a convex leading edge and a sharpened trailing edge.
        for r,q,angle,pitch in ((.365,.29,-.09,.92),(.96,.50,.02,.71),(1.78,.74,.12,.58),
                                 (2.43,.73,.265,.43),(2.81,.49,.42,.33),(2.99,.19,.53,.27),
                                 (3.02,.022,.56,.25)):
            r,q=r*.706,q*.706
            t = j*tau/5+s*angle
            rims.append([(x+r*cos(t)-q*a*sin(t),y+r*sin(t)+q*a*cos(t),
                          z+q*(s*pitch*a+.107*b)) for a,b in (
                              (-1,0),(-.45,.88),(.58,.69),(1,0),(.72,-.83),(-.55,-.67))])
        for a,b in zip(rims,rims[1:]):
            g.loft(a,b,'brass',top=b is rims[-1] and 'brass',bottom=False)


def service_deck(g,s,side):
    g.group('Companionway '+side)
    # Projecting wing at the base of the boat handling equipment.
    foot=[(s*x,z) for x,z in [(4.02,-13.6),(5.18,-13.6),(5.5,-13.27),
           (5.5,-9.41),(8.56,-6.8),(8.56,.91),(4.02,.91)]]
    raised(g,7.11,7.29,foot,c='haze',top=LINO)
    for x,z in ((5.27,-12.76),(5.27,-9.66),(8.18,-6.51),(8.18,-4.4),(8.18,-1.47)):
        g.rod((s*x,4.59,z),(s*x,7.21,z),.097,'haze',6)
        g.beam((s*x,5.25,z),(s*(x-.88),7.17,z),.086,.12,'steel')
    door(g,4.08*s,-4.79,4.71)
    door(g,4.08*s,11.38,4.73)
    vents(g,4.08*s,-8.25,5.99,2,1.54,.87,1.15,8)
    vents(g,4.08*s,13.35,6.14,2,1.13,.97,1.22,7)
    safety(g,s*4.08,-3.74,5.86,True)
    portholes(g,s*4.08,6.24,[-11.26,-10.65,-6.06,-5.64,-2.14,-1.25,1.36,3.87,4.94,6.89,8.94,9.82])
    ladder(g,4.24*s,14.4,4.67,7.29)
    # Spare drums and the hatch to the lower passage.
    for z in (-10.37,-8.51):
        hatch(g,6.73*s,z,.96)
    for x in (6.09,7.24):
        g.rod((x*s,5.44,-1.19),(x*s,5.44,2.52),.41,'steel',10)
        for z in (-1.14,-.24,1.61,2.35):
            g.rod((x*s,5.44,z),(x*s,5.44,z+.1),.43,'light',10)
            g.box((x*s,4.94,z),(.88,.52,.11),'haze')
    g.rail([(5.40*s,7.29,-11.46),(5.40*s,7.29,-9.4),(8.43*s,7.29,-6.8),(8.43*s,7.29,.91)],
           'light',.93,1.69,.026)
    g.group('Motor launch '+side)
    launch(g,s,6.19,7.81,-3.72,8.19,2.31,.81)
    for j in range(5):
        raft(g,7.9*s,7.29,-5.94+j*1.35)
    g.group('Side crane '+side)
    x,z=s*4.75,-13.02
    house(g,-13.38,-12.29,.53,7.29,9.87,.11,x=x,r=.06,top='steel')
    col(g,x,9.82,z,.43,.62,'haze',12,.36)
    col(g,x,10.43,z,.38,.16,'steel')
    col(g,x,10.59,z,.36,.91,'light',10,.27)
    g.block((x,11.35,z),(.95,.90,1.06),'haze',.14,'steel')
    g.rod((x-.58,11.48,z),(x+.58,11.48,z),.289,'rail',10)
    def pt(t,a,b):
        return np.array([x+a*(.31-.149*t),11.47+t*4.02+b*(.33-.19*t),z+t*9.59])
    for j in range(7):
        a,b=j/7,(j+1)/7
        for sign in SIDES:
            for k in SIDES:
                g.rod(pt(a,sign,k),pt(b,sign,k),.052,'haze',5,caps=False)
            g.beam(pt(a,sign,-1),pt(a,sign,1),.058,.061,'light')
            g.beam(pt(a,-1,sign),pt(a,1,sign),.058,.061,'light')
            g.beam(pt(a,sign,(-1)**j),pt(b,sign,(-1)**(j+1)),.063,.059,'steel')
    col(g,x,11.52,z-.38,.154,2.79,'haze',8,.089)
    for sign in SIDES:
        tip=(x+sign*.16,14.31,z-.38)
        g.beam(tip,pt(.24,sign,1),.08,.068,'haze')
        thread(g,tip,pt(1,sign,1),.027,'rail')
        thread(g,pt(1,sign,0),pt(1,0,-12),.021,'rail')
    g.rod(pt(1,-1.41,0),pt(1,1.41,0),.224,'steel',10)
    g.ball(pt(1,0,-12),.104,'brass',7,5)
    g.ring(pt(1,0,-13.2),.098,.037,'steel',10,(1,0,0),4)


def rails(g,s,side):
    def p(z):
        return (s*(width(z)-.087),deck(z),z)
    g.group('Stern coaming '+side)
    bulwark(g,[p(z) for z in (STERN+.03,-77.67,-77.36,-76.9,-76.2,-75,-73,-71,-69,-67,-65,-63,-61.8)],1.00)
    g.group('Bow coaming '+side)
    bulwark(g,[p(z) for z in np.r_[np.arange(68.,77.5,.87),77.69,77.84]],.94)
    # Short, separate runs keep the railing attached to the local damage plate.
    runs=[(-61.8,-52.),(-52.,-40.),(-40.,-29.),(-29.,-16.),(-16.,-2.),(-2.,11.),
          (11.,24.91),(26.87,39.),(39.,53.),(53.,68.)]
    for j,(a,b) in enumerate(runs):
        g.group(f'Side rail {side} {j}')
        count=ceil((b-a)/2.16)
        pts=[p(z) for z in np.linspace(a,b,count+1)]
        for k,pos in enumerate(pts):
            if k<count or b in (24.91,68.):
                g.rod(np.add(pos,(0,-.05,0)),np.add(pos,(0,.92,0)),.033,'light',5,caps=False)
        for v,w in pairwise(pts):
            for h,r,c in ((.46,.019,'steel'),(.92,.03,'light')):
                g.rod(np.add(v,(0,h,0)),np.add(w,(0,h,0)),r,c,5,caps=False)
            g.beam(np.add(v,(0,.044,0)),np.add(w,(0,.044,0)),.137,.13,'steel')
    for z in (-72.58,-59.64,-49.1,-43.,32.9,42.72,57.56,63.77,69.01):
        j=next((i for i,(a,b) in enumerate(runs) if a<=z<=b),None)
        g.group(('Stern coaming ' if z<0 else 'Bow coaming ')+side if j is None else f'Side rail {side} {j}')
        bitts(g,s*(width(z)-1.04),z)
    for z in (-64.9,-60.2,-51.18,-35,-16.5,37.9,49.12,53.42,60.17,71.96):
        j=next((i for i,(a,b) in enumerate(runs) if a<=z<=b),None)
        g.group(('Stern coaming ' if z<0 else 'Bow coaming ')+side if j is None else f'Side rail {side} {j}')
        x,y=s*(width(z)-.46),deck(z)
        g.block((x,y+.163,z),(.41,.37,1.44),'steel',.09,'light')
        for d in (-.47,.47):
            col(g,x,y+.31,z+d,.099,.46,'charcoal',8)
            col(g,x,y+.77,z+d,.124,.104,'haze',8)
        g.rod((x,y+.78,z-.45),(x,y+.78,z+.45),.074,'light',7)


def fittings(g):
    g.group('Transom edge')
    x=width(STERN)-.10
    g.box((0,5.397,STERN+.068),(2*x,.98,.14),'haze')
    g.box((0,5.91,STERN+.068),(2*x,.087,.19),'light')
    # Relief on the raked transom, laid out on the actual curved surface.
    y=4.07
    def badge(x,dy,d):
        return np.array([x,y+dy,transom_z(y+dy)-d])
    for s in SIDES:
        g.beam(badge(0,-.28,.05),badge(.84*s,.015,.05),.067,.064,'brass')
        g.beam(badge(0,-.12,.05),badge(.76*s,.152,.05),.067,.064,'brass')
        g.beam(badge(.22*s,-.18,.05),badge(.22*s,-.18,-.21),.074,.12,'steel')
    for radius,d,c in [(.42,.095,'cream'),(.35,.113,'red')]:
        p=badge(0,.11,d)
        edge=[]
        for i in range(10):
            t=tau*i/10
            r=radius*(.46 if i%2 else 1)
            edge.append(badge(r*sin(t),.11+r*cos(t),d))
        for i,v in enumerate(edge):
            g.face([p,edge[i-1],v],c,(0,0,-1))
    g.rod(badge(0,.11,-.18),badge(0,.11,.08),.163,'steel',10)
    g.group('Aft seamanship')
    for s in SIDES:
        capstan(g,5.1*s,-75.37,.68)
        capstan(g,5.51*s,-64.13,.52)
        hatch(g,s*2.39,-62.14,.91)
        hatch(g,s*1.19,-67.8,1.06)
        g.rod((s*1.41,deck(-76.67),-76.67),(0,6.57,-77.44),.057,'haze',6)
        for j in (-.26,.26):
            chain=[(s*a+j,deck(t)+.038,t) for a,t in [(3.38,-77.68),(3.38,-74.7),(3.61,-70.07),
                (4.,-66),(4.8,-61.31),(5.65,-56.),(6.39,-51.52),(6.9,-48.9)]]
            for a,b in pairwise(chain):
                g.beam(a,b,.096,.073,'steel')
        g.block((s*5.56,5.23,-69.65),(1.66,.94,1.21),'haze',.13,'steel')
        g.rod((s*4.5,5.68,-69.65),(s*6.61,5.68,-69.65),.37,'rail',10)
        for v in (4.51,4.73,6.4,6.62):
            g.rod((s*v,5.68,-69.65),(s*(v+.067),5.68,-69.65),.49,'haze',12)
    g.rod((0,4.84,-77.44),(0,8.3,-78.15),.067,'steel',6,.044)
    g.group('Bow access')
    g.box((0,10.12,77.826),(.67,1.05,.118),'haze')
    g.box((0,10.66,77.824),(.684,.082,.177),'light')
    g.rod((0,9.54,77.2),(0,13.64,77.2),.08,'light',7,.048)
    for s in SIDES:
        g.rod((s*.49,9.67,76.22),(0,11.68,77.2),.049,'steel',6)
        hatch(g,s*2.91,60.68,.78)
        p0=(0,deck(56.48),56.48)
        p1=(5.82*s,deck(51.5),51.5)
        low=[p0,p1,np.add(p1,(0,0,.187)),np.add(p0,(0,0,.187))]
        g.loft(low,np.add(low,(0,1.16,-.21)),'haze','light')
        for t in np.linspace(.22,.96,5):
            p=np.add(np.array(p0)*(1-t),np.array(p1)*t)
            g.beam(p+(0,.11,-.85),p+(0,1.11,-.17),.077,.096,'steel')
    g.block((0,8.63,54.95),(2.83,1.06,2.16),'haze',.23,'steel',.028)
    g.box((0,9.18,54.95),(2.92,.1,2.26),'light')


def build(g):
    islands(g)
    driveline(g)
    for s,side in zip(SIDES,['port','starboard']):
        rails(g,s,side)
        service_deck(g,s,side)
        windlass(g,s,side)
    fittings(g)
