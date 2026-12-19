"""USS Kidd DDG-993 topsides. All stations in metres, Y up, bow along +Z."""
from math import cos, sin, tau

import numpy as np


def deckhouse(g, x, z, width, length, floor, roof, *, corner=.38, lean=0, aft=0,
              wall='haze', top='deck'):
    def footprint(y,w,l,mid):
        w,l=w*.5,l*.5
        cut=min(w*.7,l*.7,corner)
        return [(x+u,y,mid+v) for u,v in
                ((-w+cut,-l),(-w,-l+cut),(-w,l-cut),(-w+cut,l),
                 (w-cut,l),(w,l-cut),(w,-l+cut),(w-cut,-l))]
    g.loft(footprint(floor,width,length,z),footprint(roof,width-2*lean,length-2*lean,z-aft),wall,top)


def edge(g,x,z,width,length,y,colour='light'):
    deckhouse(g,x,z,width,length,y-.09,y+.04,corner=.31,wall=colour)


def pipe(g,a,b,r=.075,material='steel',r2=None):
    g.rod(a,b,r,material,6,r2,caps=False)


def door(g,x,y,z):
    side=1 if x>0 else -1
    g.box((x,y+.94,z),(.11,1.88,.84),'steel')
    g.box((x+side*.065,y+.94,z),(.06,1.73,.73),'light')
    g.box((x+side*.123,y+.91,z-.18),(.08,.053,.23),'charcoal')


def louvres(g,x,z,y,w,h,n=6):
    side=1 if x>0 else -1
    g.box((x+.02*side,y,z),(.075,h+.10,w+.10),'steel')
    g.box((x+.07*side,y,z),(.04,h,w),'charcoal')
    for i in range(n):
        yy=y+(i+.5-n*.5)*h/n
        g.box((x+.105*side,yy,z),(.06,.046,w),'haze')


def rake_mast(g,z,bottom,top,base_half,top_half,colour,offset):
    """Four open-cornered mast faces, with bracing carried between matching stations."""
    def corner(x,s,t):
        w=base_half+(top_half-base_half)*t
        return np.array((x*w,bottom+t*(top-bottom),z+offset*t+s*w*.72))
    levels=(0,.235,.47,.70,.86,1)
    sides=((-1,-1),(-1,1),(1,1),(1,-1))
    for j in range(len(levels)-1):
        a,b=levels[j:j+2]
        mat=colour if a>.22 else 'haze'
        for i,(x,s) in enumerate(sides):
            nx,ns=sides[(i+1)%4]
            pa,pb,qa,qb=corner(x,s,a),corner(x,s,b),corner(nx,ns,a),corner(nx,ns,b)
            pipe(g,pa,pb,.14-.054*a,mat,.14-.054*b)
            pipe(g,pa,qa,.065,mat)
            pipe(g,pa if (i+j)%2==0 else qa,qb if (i+j)%2==0 else pb,.063,mat)
        if b==1:
            for i,(x,s) in enumerate(sides):
                nx,ns=sides[(i+1)%4]
                pipe(g,corner(x,s,b),corner(nx,ns,b),.065,mat)


def yard(g,z,y,span):
    g.block((0,y,z),(span,.22,.46),'steel',.12,top='deck')
    for side in (-1,1):
        pipe(g,(side*.32,y-1.91,z),(side*span*.39,y-.09,z),.075,'charcoal')
        pipe(g,(span*side*.17,y-.45,z),(span*side*.48,y-.45,z),.036)
        for t in (.18,.32,.47):
            pipe(g,(span*side*t,y-.48,z),(span*side*t,y,z),.034)
        pipe(g,(span*.41*side,y+.06,z),(span*.41*side,y+1.94,z),.042,'silver',.018)


def exhaust(g,x,z,floor):
    """Paired stacks set into the offset rectangular intake casing on each deckhouse."""
    deckhouse(g,x,z,5.63,8.35,floor,20.05,corner=.68,lean=.16)
    deckhouse(g,x,z,5.38,8.08,19.93,20.20,corner=.63,wall='steel')
    for side in (-1,1):
        for d in (-2.37,0,2.37):
            louvres(g,x+side*2.74,z+d,18.05,1.83,2.05)
    # The uptake clusters are drawn with their galleries in kidd_upper_detail.
    side=1 if x>0 else -1
    g.block((x+side*2.82,20.09,z),(1.05,.20,3.55),'haze',.12,top='deck')
    g.rail([(x+side*2.62,20.20,z-1.62),(x+side*3.23,20.20,z-1.62),
            (x+side*3.23,20.20,z+1.62),(x+side*2.62,20.20,z+1.62)],r=.025)


def forward_house(g):
    g.group('Kidd structure Forward superstructure')
    deckhouse(g,0,18.62,12.42,30.50,7.05,13.21,corner=.64)
    deckhouse(g,0,19.83,12.28,27.36,13.18,16.05,corner=.77,lean=.21)
    # The outer signal galleries on the sides of the raised pilot house are open aft.
    for s in (-1,1):
        g.block((s*6.79,13.20,27.49),(2.43,.25,9.42),'haze',.36,top='deck')
        g.rail([(s*7.9,13.33,23.15),(s*7.9,13.33,31.72),(s*6.19,13.33,32.13)],r=.026)
        for z in (24.0,26.8,29.3,31.55):
            g.beam((s*6.12,12.14,z),(s*7.78,13.14,z),.12,.15,'steel')
        for z in (9.16,12.76,16.58,20.13,22.17):
            if z in (9.16,16.58):
                louvres(g,s*6.23,z,9.07,1.28,1.29)
            else:
                door(g,s*6.22,7.24,z)
        for z in (22.52,24.04,25.58,27.13,28.66,30.22):
            g.box((s*6.12,15.10,z),(.12,.79,1.19),'steel')
            g.box((s*6.19,15.11,z),(.041,.61,1.04),'glass')
        g.rail([(s*6.21,16.07,8.85),(s*6.21,16.07,16.73)],r=.025)
        g.box((s*5.61,16.53,31.45),(1.05,.89,2.8),'haze')
        g.rod((s*5.82,16.94,31.9),(s*5.82,17.04,31.9),.29,'steel',8)
        g.rod((s*5.82,17.02,31.9),(s*5.82,17.25,31.9),.19,'green' if s>0 else 'red',8)
    # Forward bridge face, inclining in plan around the sides; each pane is individually inset.
    deckhouse(g,0,28.48,10.43,10.21,13.20,16.08,corner=1.22,lean=.08)
    for i in range(-4,5):
        x=i*.82
        g.box((x,15.10,33.54),(.727,.78,.111),'steel')
        g.box((x,15.12,33.61),(.653,.59,.041),'glass')
    edge(g,0,28.51,10.53,10.34,16.10)
    deckhouse(g,0,28.53,4.14,11.31,16.07,18.53,corner=1.05,lean=.11)
    g.rod((0,18.51,32.40),(0,19.15,32.40),1.08,'haze',16,.85)
    # Offset forward stack, plus an air intake and machinery room immediately aft of the mast.
    deckhouse(g,3.10,20.00,5.63,4.85,16.03,19.11,corner=.16)
    deckhouse(g,-1.56,16.93,3.06,8.4,16.03,18.51,corner=.18)
    for z in (18.6,20.0,21.36):
        louvres(g,5.91,z,17.61,.91,1.55)
    exhaust(g,3.36,12.89,16.03)
    # Forward Phalanx gallery and pedestal.
    g.block((-4.57,16.02,30.67),(3.25,.25,3.89),'haze',.40,'deck')
    g.rod((-4.57,16.10,30.67),(-4.57,16.92,30.67),.84,'haze',14,.74)
    g.rod((-4.57,16.88,30.67),(-4.57,16.98,30.67),.82,'steel',14)
    # Low waist carries the two independent quad canister groups.
    g.group('Kidd structure Waist')
    deckhouse(g,0,1.41,12.40,9.89,7.12,13.27,corner=1.32)
    g.rail([(-6.07,13.28,-2.16),(-6.07,13.28,.45)],r=.026)
    g.rail([(6.07,13.28,-2.16),(6.07,13.28,.45)],r=.026)
    for s in (-1,1):
        louvres(g,s*6.2,1.27,9.04,1.81,1.44)
        door(g,s*6.21,7.23,3.32)


def flight_deck(g):
    g.group('Kidd structure Flight deck')
    # Genuine raised fantail flight deck; clipped aft corners expose the narrower weather deck.
    deckhouse(g,0,-40.58,13.44,21.95,7.07,10.03,corner=1.62)
    for s in (-1,1):
        g.block((s*7.21,9.95,-32.62),(1.79,.16,6.12),'haze',.22,'deck')
        g.rail([(s*8.01,10.04,-29.68),(s*8.01,10.04,-35.33),(s*6.78,10.04,-35.60)],r=.024)
    # New painted polygons follow the clipped after edge of the raised roof.
    # The crossing stripes continue beyond the rectangular landing area to
    # the hangar. Their centre is a solid dot inside the landing circle.
    y = 10.052
    centre = -41.58
    def stripe(a,b,width,height):
        direction=np.subtract(b,a)
        side=np.array((-direction[1],direction[0]))*(width/(2*np.linalg.norm(direction)))
        outline=(a+side,b+side,b-side,a-side)
        g.face([(x,height,z) for x,z in outline],'cream',normal=(0,1,0))

    def outline(inset):
        half=6.54-inset
        aft=-51.34+inset
        fore=-35.59-inset
        cut=1.48-inset*(2-2**.5)
        return [(-half,fore),(-half,aft+cut),(-half+cut,aft),
                (half-cut,aft),(half,aft+cut),(half,fore)]
    outer,inner=outline(0),outline(.28)
    for i in range(len(outer)):
        g.face([(x,y,z) for x,z in (outer[i-1],outer[i],inner[i],inner[i-1])],
               'cream',normal=(0,1,0))
    for sign in (-1,1):
        start=np.array((sign*5.00,-51.20))
        end=np.array((-sign*5.00*(-30.55-centre)/(centre+51.20),-30.55))
        stripe(start,end,.30,y+.002)
    for i in range(64):
        a,b=tau*i/64,tau*(i+1)/64
        g.face([(r*cos(t),y+.004,centre+r*sin(t)) for r,t in
                ((4.11,a),(4.52,a),(4.52,b),(4.11,b))],'cream',normal=(0,1,0))
    g.face([(.80*cos(tau*i/40),y+.006,centre+.80*sin(tau*i/40)) for i in range(40)],
           'cream',normal=(0,1,0))
    # Short T-shaped marks cross the deck on the after side of the circle.
    for i in range(-5,6):
        x=i*1.22
        stripe(np.array((x-.42,-44.12)),np.array((x+.42,-44.12)),.26,y+.007)
        stripe(np.array((x,-44.20)),np.array((x,-44.53)),.17,y+.008)
    for s in (-1,1):
        for i in range(4):
            x=s*5.85
            z=-37.1-3.56*i
            g.rod((x,10.036,z),(x,10.086,z),.12,'steel',8)
            g.rod((x,10.085,z),(x,10.109,z),.072,'cream',8)


def after_house(g):
    flight_deck(g)
    g.group('Kidd structure Helicopter hangar')
    deckhouse(g,0,-22.3,15.65,14.61,7.10,16.06,corner=.28)
    # Paired sliding hangar shutters in a common recessed frame.
    for x in (-.11,3.61):
        g.box((x,12.71,-29.61),(3.71,5.43,.11),'steel')
        g.box((x,12.70,-29.70),(3.42,5.08,.087),'haze')
        for j in range(13):
            g.box((x,10.30+j*.396,-29.76),(3.39,.044,.035),'steel')
    g.box((1.75,15.31,-29.76),(7.52,.23,.34),'light')
    for s in (-1,1):
        door(g,s*7.84,7.18,-25.15)
        door(g,s*7.84,7.18,-18.74)
        louvres(g,s*7.84,-22.68,13.32,2.46,1.53)
        g.rail([(s*7.65,16.08,-28.96),(s*7.65,16.08,-15.60)],r=.025)
    deckhouse(g,-3.73,-26.80,5.70,4.73,16.02,19.07,corner=.17)
    for z in (-28.0,-26.7,-25.36):
        louvres(g,-6.59,z,17.53,1.02,1.52)
    exhaust(g,-3.83,-19.69,16.03)
    g.block((5.95,16.03,-26.65),(3.2,.19,3.65),'haze',.41,'deck')
    g.rod((5.95,16.11,-26.65),(5.95,16.89,-26.65),.84,'haze',14,.74)
    g.rod((5.95,16.88,-26.65),(5.95,16.96,-26.65),.82,'steel',14)
    # The aft deckhouse shoulders step down towards two open boat galleries.
    deckhouse(g,0,-9.41,6.76,12.26,7.09,16.03,corner=.31)
    for s in (-1,1):
        g.block((s*5.58,9.95,-11.54),(4.4,.18,7.93),'steel',.40,'deck')
        door(g,3.39*s,10.07,-12.13)
    # Below the after antenna the long centreline booth supports the second dish, well aft of the mast.
    deckhouse(g,0,-9.51,4.99,7.51,16.02,21.98,corner=.47,lean=.94)
    g.rod((0,21.96,-11.36),(0,22.65,-11.36),1.04,'haze',14,.79)


def boats(g):
    g.group('Kidd boat davits and launches')
    for s in (-1,1):
        x,z=6.32*s,-10.03+(.3 if s>0 else 0)
        def hull(y,ws,length):
            return [(x+a*ws,y+b,z+c*length) for a,b,c in
                    ((-.45,.22,-.50),(-.86,.05,-.36),(-1.,0.,-.12),(-.88,.06,.24),(-.51,.19,.41),
                     (0,.39,.50),(.51,.19,.41),(.88,.06,.24),(1,0.,-.12),(.86,.05,-.36),(.45,.22,-.50))]
        g.loft(hull(10.73,.54,7.13),hull(11.62,1.14,8.24),'steel','cream')
        g.loft(hull(11.61,1.14,8.24),hull(11.74,1.16,8.27),'light','deck')
        for dz in (-2.25,1.99):
            g.block((x,11.87,z+dz),(1.71,.19,.44),'tan',.08)
        if s>0:
            g.block((x,12.08,z+.34),(1.65,.71,2.75),'cream',.13,top='haze')
            g.block((x,12.60,z+.54),(1.50,.50,1.83),'glass',.14,top='haze')
            g.block((x,12.91,z+.54),(1.71,.12,2.04),'light',.15)
        else:
            g.block((x,12.04,z+.43),(1.34,.59,1.56),'cream',.17)
        for dz in (-2.80,2.76):
            pipe(g,(x-s*2.04,10.03,z+dz),(x-s*2.04,13.60,z+dz),.11,'haze')
            pipe(g,(x-s*2.04,13.60,z+dz),(x-s*.67,14.18,z+dz),.11,'haze')
            pipe(g,(x-s*.67,14.18,z+dz),(x,13.69,z+dz),.102,'steel')
            pipe(g,(x,13.68,z+dz),(x,11.99,z+dz),.026,'rail')
            for offset in (-.50,.50):
                pipe(g,(x,12.62,z+dz),(x+offset,11.78,z+dz),.025,'rail')


def reflector(g,position,sign,rotating=True,index=0):
    """An exterior reflector and yoke centred on their animation pivots."""
    x,y,z=position
    if rotating:
        g.group('Dish base '+str(index),(x,y,z))
    g.rod((x,y-1.38,z),(x,y-.97,z),.72,'steel',12,.59)
    g.rod((x,y-.99,z),(x,y-.36,z),.52,'haze',12,.38)
    for s in (-1,1):
        g.beam((x+s*.34,y-.72,z),(x+s*.67,y,z),.17,.23,'haze')
    g.rod((x-.72,y,z),(x+.72,y,z),.21,'steel',12)
    if rotating:
        g.group('Dish '+str(index),(x,y,z))
    axis=np.array([0.,.42,.91*sign])
    axis/=np.linalg.norm(axis)
    axis_y=np.array([0.,abs(axis[2]),-sign*axis[1]])
    axis_x=np.array([1.,0.,0.])
    center=np.array(position)+axis*.21
    def p(i,r,back=0):
        radial=axis_x*cos(tau*i/18)+axis_y*sin(tau*i/18)
        return center+radial*r+axis*(.29*r*r+back)
    radius=1.47 if rotating else 1.17
    for i in range(18):
        for a,b in ((0.,.37),(.37,.73),(.73,1.)):
            u,v=a*radius,b*radius
            g.face([p(i-1,u),p(i-1,v),p(i,v),p(i,u)],'silver',normal=axis)
            g.face([p(i-1,u,-.065),p(i-1,v,-.065),p(i,v,-.065),p(i,u,-.065)],
                   'haze',normal=-axis)
        pipe(g,p(i-1,radius),p(i,radius),.054,'light')
        if i%3==0:
            pipe(g,p(i,radius*.98,-.079),center-.30*axis,.045,'steel')
        if i%6==0:
            pipe(g,p(i,radius*.91),center+axis*1.52,.031,'rail')
    pipe(g,center,center+axis*1.6,.077,'steel',.038)


def masts(g):
    g.group('Kidd structure Foremast')
    rake_mast(g,25.40,18.50,29.03,2.22,1.04,'charcoal',.77)
    deckhouse(g,0,26.97,4.09,8.71,28.72,29.02,corner=.80)
    for s in (-1,1):
        g.beam((s*1.02,26.11,26.45),(s*5.98,29.0,26.44),.17,.21,'steel')
    yard(g,26.39,29.03,12.70)
    rake_mast(g,25.33,29.03,34.65,1.16,.52,'charcoal',-.55)
    deckhouse(g,0,25.58,2.30,5.38,34.51,34.77,corner=.56)
    yard(g,24.70,34.75,11.21)
    g.rod((0,34.72,24.71),(0,38.49,24.71),.18,'charcoal',10,.10)
    g.block((0,37.92,25.54),(1.10,.14,2.42),'haze',.22,top='deck')
    g.rod((0,37.99,26.36),(0,38.68,26.36),.13,'haze',8)
    # Small white scanner on the forward masthead.
    g.group('Navigation low',(0,38.72,26.36))
    g.box((0,38.72,26.36),(2.08,.16,.29),'light')
    g.box((0,38.70,26.50),(1.99,.076,.035),'white')
    g.group('Kidd structure Foremast')
    g.rod((0,29.01,28.56),(0,29.84,28.56),.77,'haze',12,.60)
    reflector(g,(0,30.96,28.56),1,False)
    for side in (-1,1):
        for end in (3.99,5.30):
            pipe(g,(side*end,29.00,26.39),(side*(end+.48),16.20,23.54),.017,'rail')
    g.group('Kidd structure Mainmast')
    rake_mast(g,-7.0,16.04,26.12,2.52,1.14,'charcoal',.31)
    deckhouse(g,0,-4.32,4.12,6.49,25.92,26.19,corner=.66)
    rake_mast(g,-6.70,26.17,34.68,1.11,.48,'charcoal',-.12)
    deckhouse(g,0,-6.73,2.40,5.32,34.47,34.81,corner=.49)
    yard(g,-6.72,34.78,13.34)
    for side in (-1,1):
        pipe(g,(side*6.3,34.72,-6.7),(side*6.4,17.25,-15.72),.022,'rail')
    g.rod((0,34.78,-6.71),(0,42.80,-6.71),.205,'charcoal',9,.068)
    g.rod((0,38.00,-6.71),(0,38.15,-6.71),1.0,'steel',12)
    for y in (38.84,40.44,41.94):
        g.rod((0,y-.26,-6.71),(0,y+.16,-6.71),.34,'charcoal',10,.31)
        g.rod((0,y+.12,-6.71),(0,y+.20,-6.71),.345,'steel',10,.32)
    g.rod((0,26.16,-2.55),(0,27.38,-2.55),.32,'haze',10,.23)
    g.group('Air search',(0,27.35,-2.55))
    g.box((0,27.40,-2.55),(1.52,.42,.71),'steel')
    def grid(u,v):
        # Slight backward slope and curved sides take the grate off a single flat plane.
        return (2.79*u,30.09+v*2.79,-2.29-v*.64-u*u*.24)
    for u in np.linspace(-1,1,15):
        pipe(g,grid(u,-1),grid(u,1),.064 if abs(u)>.99 else .032,'rail')
    for v in np.linspace(-1,1,14):
        pipe(g,grid(-1,v),grid(0,v),.066 if abs(v)>.99 else .047,'haze')
        pipe(g,grid(0,v),grid(1,v),.066 if abs(v)>.99 else .047,'haze')
    for u in (-.78,.78):
        pipe(g,(u*.76,27.48,-2.76),(u*2.79,30.24,-3.49),.087,'steel')
        pipe(g,(u*2.79,30.24,-3.49),grid(u,.91),.089,'light')
        pipe(g,(u*2.79,30.24,-3.49),grid(u,-.91),.089,'light')
    reflector(g,(0.,20.50,32.40),1,True,0)
    reflector(g,(0.,24.00,-11.36),-1,True,1)


def build(g):
    forward_house(g)
    after_house(g)
    boats(g)
    masts(g)
