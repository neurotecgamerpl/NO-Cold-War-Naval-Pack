"""CG-47 deckhouses, bridge, gallery walks and stack casings, built in ship space."""
from math import ceil, cos, sin, tau


def slab(g, x0, x1, z0, z1, base, roof, wall='haze', top='deck',
         upper=None, chamfer=0):
    """Four limits in plan. Optionally slope the walls by giving a second plan."""
    def polygon(left, right, aft, fwd, y):
        r = chamfer
        if not r:
            return [(left, y, aft), (right, y, aft), (right, y, fwd), (left, y, fwd)]
        return [(left+r, y, aft), (right-r, y, aft), (right, y, aft+r),
                (right, y, fwd-r), (right-r, y, fwd), (left+r, y, fwd),
                (left, y, fwd-r), (left, y, aft+r)]
    g.loft(polygon(x0, x1, z0, z1, base),
           polygon(*(upper or (x0, x1, z0, z1)), roof), wall, top=top)


def octagon(g, p, a, b, d, w=3.55, h=3.55):
    """Inset corner panels on the sloping surfaces of the upper houses."""
    def plane(depth, width, height):
        return [tuple(p[i] + depth*d[i] + u*width*a[i] + v*height*b[i] for i in range(3))
                for u,v in ((-.23,-.5),(.23,-.5),(.5,-.295),(.5,.295),
                            (.23,.5),(-.23,.5),(-.5,.295),(-.5,-.295))]
    g.loft(plane(-.08,w+.24,h+.24),plane(.14,w+.24,h+.24),'steel','light')
    g.loft(plane(.14,w,h), plane(.19,w-.08,h-.08),'light','panel')


def ladder(g, x, z, y0, y1, width=.6):
    for side in (-1,1):
        g.box((x,(y0+y1)/2,z+side*width/2),(.08,y1-y0,.075),'steel')
        for y in (y0+.23,y1-.5):
            g.box((x-(.06 if x>0 else -.06),y,z+side*width/2),(.18,.06,.085),'steel')
    n=ceil((y1-y0)/.34)
    for i in range(1,n):
        g.box((x,y0+i*(y1-y0)/n,z),(.047,.046,width),'light')


def vents(g, x, z, y, count, h=2.1, w=1.08, step=1.47, ribs=11, side=None):
    if side is None:
        side=1 if x>0 else -1
    for j in range(count):
        mid=z+step*(j-(count-1)*.5)
        g.box((x+side*.025,y,mid),(.085,h+.12,w+.12),'steel')
        g.box((x+side*.074,y,mid),(.035,h,w),'charcoal')
        for k in range(1,ribs):
            yy=y+(k/ribs-.5)*h
            g.face([(x+side*a, yy+b, mid+c) for a,b,c in
                    ((.085,.025,-.5*w),(.136,-.03,-.5*w),(.136,-.03,.5*w),(.085,.025,.5*w))],
                   'steel',normal=(side,0,0))
        if w>.8:
            g.box((x+side*.14,y,mid),(.035,h,.032),'haze')


def door(g,x,z,y):
    side=1 if x>0 else -1
    g.box((x+.021*side,y+.98,z),(.09,1.87,.88),'steel')
    g.box((x+.07*side,y+.98,z),(.07,1.74,.77),'haze')
    g.box((x+.12*side,y+1,z-.15),(.058,.04,.32),'rail')
    for dy in (.48,1.48):
        g.box((x+.115*side,y+dy,z+.36),(.055,.16,.07),'silver')


def safety(g,x,z,y,ring=False):
    s=1 if x>0 else -1
    if ring:
        g.box((x+.025*s,y,z),(.08,.81,.81),'steel')
        g.ring((x+.135*s,y,z),.4,.085,'orange',n=16,m=4,axis=(1,0,0))
        for dy,dz in ((.395,0),(-.395,0),(0,.395),(0,-.395)):
            g.box((x+.14*s,y+dy,z+dz),(.18,.17 if dy else .091,.092 if dy else .17),'cream')
    else:
        g.box((x+.064*s,y,z),(.16,.68,.67),'red')
        for a,b in ((.38,.115),(.115,.38)):
            g.box((x+.15*s,y,z),(.023,a,b),'white')


def stair(g, x, z0, y0, z1, y1, width=.8):
    n=ceil((y1-y0)/.235)
    for i in range(n):
        t=(i+1)/n
        g.box((x,y0+(y1-y0)*t-.039,z0+(z1-z0)*(i+.5)/n),
              (width,.078,abs(z1-z0)/n+.075),'steel')
    for side in (-.5,.5):
        a,b=(x+side*width,y0,z0),(x+side*width,y1,z1)
        g.beam(a,b,.057,.18,'haze')
        g.rail([a,b],height=.85,spacing=2.7)


def bridge(g):
    g.group('Tico structure Forward house')
    g.loft([(-8.13,7.03,22.6),(8.13,7.03,22.6),(7.894,7.03,33.7),(-7.894,7.03,33.7)],
           [(-8.13,13.89,22.6),(8.13,13.89,22.6),(8.13,13.89,33.7),(-8.13,13.89,33.7)],
           'haze')
    slope=5.23
    slab(g,-8.13,8.13,22.6,33.7,13.89,19.12,
         upper=(-7.14,7.14,22.6,32.13),chamfer=.11)
    # Narrow horizontal stringers and stiffening bands break up the tall front.
    for y in (13.88,16.58,19.12):
        t=max(0,(y-13.89)/slope)
        x=8.13-.99*t
        z=33.7-1.57*t
        g.box((0,y,z),(2*x,.085,.13),'light')
        for s in (-1,1):
            g.box((s*x,y,(z+22.6)/2),(.136,.082,z-22.6),'light')
    octagon(g,(3.2,16.92,32.79),(1,0,0),(0,.958,-.288),(0,.288,.958),3.7,3.8)
    octagon(g,(7.561,16.89,27.56),(0,0,1),(-.189,1,0),(1,.189,0),3.54,3.74)
    for z in (25.35,29.8):
        g.beam((8.14,13.93,z),(7.15,19.12,z),.115,.11,'light')
    for x in (-5.35,0,5.35):
        g.box((x,11.69,33.74),(.63,.39,.2),'steel')
        g.box((x,11.73,33.9),(.45,.29,.26),'light')
        g.box((x,11.71,34.04),(.38,.17,.036),'glass')
    for s in (-1,1):
        for x,col in ((6.67,'steel'),(6.67,'haze'),(5.58,'red')):
            w,h,d,offset=((.9,1.87,.075,.02) if col=='steel' else
                          (.77,1.73,.095,.074) if col=='haze' else (.52,.63,.12,.08))
            g.box((x*s,8.18,33.7+offset),(w,h,d),col)
        g.box((s*8.096,11.25,27.9),(.075,.35,.52),'charcoal')
        # Running light recesses.
        g.box((s*8.075,14.38,23.91),(.25,.55,1.43),'steel')
        g.box((s*8.22,14.4,23.91),(.088,.37,1.23),'green' if s>0 else 'red')
        g.box((s*8.24,14.7,23.91),(.37,.067,1.49),'light')
        for z,r in ((24.59,.13),(25.1,.12),(25.88,.18)):
            g.rod((s*7.44,17.4,z),(s*7.565,17.42,z),r,'steel',8)
        # Bridge wing platforms, screens and knee braces.
        xx0,xx1=sorted((4.3*s,8.56*s))
        slab(g,xx0,xx1,18.86 if s<0 else 21.49,30.23,19.061,19.34,chamfer=.31)
        g.box((8.41*s,19.96,27.75),(.16,1.25,4.27),'haze')
        g.box((8.41*s,20.56,27.75),(.25,.088,4.36),'light')
        g.box((6.41*s,20,29.91),(4.13,1.31,.15),'haze')
        for z in (23.17,25.5,29.16):
            g.beam((7.32*s,17.24,z),(8.38*s,19.16,z),.13,.14,'steel')
        g.rail([(8.4*s,19.34,25.59),(8.4*s,19.34,21.8),(4.33*s,19.34,21.8)])
        if s<0:
            g.rail([(-8.4,19.34,21.78),(-8.4,19.34,19.23),(-4.33,19.34,19.23)])
            for z in (19.34,21.24):
                g.beam((-6.15,15.88,z),(-8.16,19.12,z),.16,.19,'steel')
    for x in (-5.61,-4.95,-4.26):
        g.rod((x,18.21,32.33),(x,18.24,32.5),.136,'steel',8)
        g.rod((x,18.24,32.5),(x,18.245,32.515),.099,'charcoal',8)
    for s in (-1,1):
        for z,y in ((30.89,17.79),(31.45,17.28)):
            x=s*(8.13-.19*(y-13.89))
            g.box((x+s*.37,y,z),(.981,.092,1.135),'steel')
            g.beam((x+s*.71,y,z),(x+s*.068,y-.69,z),.094,.12,'haze')
    g.group('Tico structure Bridge and signal deck')
    # Recessed strip glazing, framed panes and an overhanging visor.
    slab(g,-4.43,4.43,22.55,30.01,19.11,21.78,chamfer=.16)
    g.box((0,20.91,30.03),(8.61,.85,.094),'steel')
    for j in range(10):
        x=(j-4.5)*.844
        g.box((x,20.94,30.093),(.729,.642,.065),'glass')
        g.box((x,21.279,30.15),(.817,.05,.22),'light')
        g.box((x,20.61,30.134),(.784,.055,.15),'haze')
    slab(g,-4.59,4.59,22.41,30.25,21.76,21.93,'light',chamfer=.22)
    for s in (-1,1):
        for z in (24.07,25.08,26.12,28.59,29.37):
            g.box((s*4.454,20.94,z),(.092,.73,.789),'steel')
            g.box((s*4.506,20.94,z),(.031,.607,.681),'glass')
        door(g,s*4.43,27.38,19.34)
        g.rod((s*2.15,21.926,29.38),(s*2.15,22.13,29.38),.274,'steel')
        g.rod((s*2.15,22.08,29.38),(s*2.22,24.76,31.98),.067,'light',6,.037)
        g.rod((s*2.15,22.08,29.24),(s*2.22,24.72,31.8),.05,'steel',6,.027)
        g.rail([(s*3.23,21.93,25.71),(s*3.23,21.93,29.91),(s*.45,21.93,29.91)])
        g.rod((s*3.4,21.91,23.5),(s*3.4,22.54,23.5),.87,'haze',14,.74)
        g.rod((s*3.4,22.43,23.5),(s*3.4,22.57,23.5),1.69,'steel',20)
        g.rod((s*3.4,22.57,23.5),(s*3.4,22.94,23.5),.89,'haze',16)
        circular_rail(g,3.4*s,22.56,23.5,1.62)
    slab(g,-1.62,1.62,17.49,22.61,15.83,21.4,chamfer=.18)
    slab(g,-4.25,4.25,20.84,22.62,15.84,20.5,chamfer=.14)
    for s in (-1,1):
        if s>0:
            stair(g,5.3,18.56,15.92,21.58,19.34,.83)
        else:
            stair(g,-5.845,17.41,15.92,19.18,19.34,.58)
        g.rod((7.07*s,19.33,24.5),(7.07*s,20.71,24.5),.09,'rail',6)
        g.box((7.09*s,20.66,24.5),(.51,.196,.49),'steel')
        for z in (24.36,24.64):
            g.rod((6.82*s,20.7,z),(7.485*s,20.81,z),.086,'charcoal',8,.126)
        g.box((5.72*s,19.57,29.673),(1.2,.37,.31),'steel')


def circular_rail(g,x,y,z,r):
    g.rail([(x+r*cos(a*tau/12),y,z+r*sin(a*tau/12)) for a in range(13)],
           height=.94, r=.018)


def exhaust(g,x,z,y,sign):
    # Twin exhaust uptakes plus a smaller satellite stack; black coaming under the rims.
    slab(g,x-2.31,x+2.31,z-4.3,z+4.3,y-.09,y+5.0,chamfer=1.29)
    slab(g,x-2.35,x+2.35,z-4.34,z+4.34,y+4.99,y+5.51,'charcoal','charcoal',chamfer=1.31)
    for s in (-1,1):
        vents(g,x+s*2.31,z,17.57 if sign<0 else 17.31,4,w=1.04,step=1.42,h=2.19 if sign<0 else 1.94,side=s)
    for d,r in ((-3.1,.475),(-.98,1.153),(1.83,1.153)):
        zz=z+d
        for lo,hi,rad,col in ((5.5,9.19,r,'haze'),(5.52,5.68,r+.035,'steel'),
                              (9.06,9.2,r+.063,'steel'),(9.16,9.55,r+.079,'haze'),
                              (9.51,9.604,r+.108,'light'),(9.598,9.61,r-.087,'black')):
            g.rod((x,y+lo,zz),(x,y+hi,zz),rad,col,18 if r>1 else 10)
    # Outboard service platform.
    xs=x+sign*2.31
    xlo,xhi=sorted((xs-sign*.45,xs+sign*.99))
    slab(g,xlo,xhi,z-1.33,z+1.33,y+5.31,y+5.53,chamfer=.13)
    g.rail([(xs,y+5.53,z-1.22),(xs+sign*.85,y+5.53,z-1.22),
            (xs+sign*.85,y+5.53,z+1.22),(xs,y+5.53,z+1.22)],height=.82)
    for zz in (z-1.09,z+1.09):
        g.rod((xs+sign*.81,y+5.5,zz),(xs+sign*.81,y+14.57,zz),.064,'light',6,.023)
        g.beam((xs,y+4.4,zz),(xs+sign*.74,y+5.4,zz),.095,.095,'steel')


def amidships(g):
    g.group('Tico structure Galleries')
    slab(g,-6.25,6.25,1.31,22.605,7.035,12.88,chamfer=.22)
    slab(g,-6.15,6.15,1.31,22.586,12.79,13.165,chamfer=.20)
    for s in (-1,1):
        xl,xr=sorted((5.95*s,8.05*s))
        slab(g,xl,xr,1.33,22.6 if s==1 else 10.96,12.77,13.18,chamfer=.29)
        for z in range(2,21 if s==1 else 11,2):
            g.face([(6.176*s,12.01,z),(7.91*s,12.79,z),(6.176*s,12.79,z)],'steel',both=True)
        for z in (5.55,15.7 if s>0 else 8.29):
            door(g,6.25*s,z,7.15)
        if s>0:
            vents(g,6.25,10.72,8.6,2,h=1.89,w=.795,step=.93,ribs=10)
            safety(g,6.25,3.54,8.61,True)
            safety(g,6.25,7.12,8.61)
            slab(g,6.21,8.05,19.37,22.609,9.55,12.83,chamfer=.16)
            g.box((7.14,9.47,20.78),(1.6,.18,2.4),'steel')
            for z in (9.21,13.97,14.23,18.19):
                g.rod((6.338,7.38,z),(6.338,12.93,z),.082,'light',6)
                for y in (8,10.2,12.13):
                    g.box((6.31,y,z),(.23,.081,.21),'steel')
        else:
            slab(g,-6.25,-3.15,10.76,22.59,12.86,15.91,chamfer=.22)
            ladder(g,-6.36,2.39,7.16,13.59)
            ladder(g,-6.36,12.04,10.97,16.33)
            safety(g,-6.25,10.08,8.82)
            safety(g,-6.25,14.47,8.46,True)
            g.box((-6.28,12.95,16.73),(.112,.12,11.72),'steel')
        for z in (12.27,12.87,17.63) if s>0 else (3.77,5.01,18.47,19.62):
            g.box((6.286*s,8.79,z),(.093,.75,.534),'steel')
            g.box((6.34*s,8.79,z),(.054,.662,.429),'glass')
        g.rail([(6.51*s,13.18,1.44),(7.82*s,13.18,1.69),(7.82*s,13.18,22.49 if s>0 else 10.7)])
        # Port and starboard wing deck with outside opening directly above each support.
        x0,x1=sorted((1.28*s,7.42*s))
        slab(g,x0,x1,.16,8.43,15.49,15.92,chamfer=.91)
        for z in (1.42,6.97):
            g.rod((6.67*s,13.15,z),(6.67*s,15.55,z),.1,'steel',6)
            g.beam((6.67*s,14.71,z),(7.24*s,15.59,z),.086,.126,'steel')
        g.rail([(7.34*s,15.92,2.07),(7.34*s,15.92,1.12),(6.51*s,15.92,.25),(2.5*s,15.92,.25)])
        g.rail([(7.34*s,15.92,5.32),(7.34*s,15.92,7.49),(6.5*s,15.92,8.38),(6.18*s,15.92,8.38)])
        for k in (-1,1):
            # Two narrow stripes on the deck below the pedestal.
            g.box((6*s,15.933,3.64+1.39*k),(1.81,.018,.087),'yellow')
            g.box((s*(6+.905*k),15.933,3.64),(.088,.018,2.7),'yellow')
        door(g,s*5.8,12.37 if s>0 else 9.91,13.18)
    slab(g,-4.41,4.41,.84,8.34,12.81,15.55,chamfer=.6)
    slab(g,-5.80,5.80,8.03,20.92,12.89,15.8,chamfer=.19)
    slab(g,-6.24,6.24,8.29,22.591,15.59,15.915,chamfer=.1)
    slab(g,-2.16,2.16,.16,8.32,15.47,15.91,chamfer=.17)
    g.rail([(6.13,15.92,8.47),(6.13,15.92,12.02)])
    g.rail([(6.13,15.92,13.88),(6.13,15.92,21.98)])
    g.rail([(-6.14,15.92,8.44),(-6.14,15.92,9.77)])
    g.rail([(-6.14,15.92,17.58),(-6.14,15.92,19.31)])
    # Open-sided galleries, suspended canisters, access gratings and wash-down piping.
    for sign in (-1,1):
        for z in (3.0,3.73):
            for y in (13.73,14.41):
                g.rod((sign*5.31,y,z),(sign*7.37,y,z),.296,'light',8)
                for x in (5.61,6.86):
                    g.rod((sign*x,y,z),(sign*(x+.094),y,z),.318,'steel',8,caps=False)
                g.rod((sign*7.37,y,z),(sign*7.43,y,z),.263,'silver',8)
        for z in (2.59,4.15):
            for x in (5.67,6.86):
                g.box((sign*x,14.28,z),(.078,2.25,.078),'rail')
                g.box((sign*x,13.38,3.37),(.105,.078,1.7),'steel')
        for z in (5.69,6.54):
            g.box((sign*5.57,13.33,z),(1.64,.33,.68),'steel')
            for d in (-.22,.22):
                g.rod((sign*5.53,13.6,z+d),(sign*6.79,14.11,z+d),.169,'haze',7,.115)
                g.beam((sign*5.53,13.6,z+d),(sign*5.53,13.19,z+d),.095,.12,'steel')
        for z in (2.07,18.55):
            g.rod((sign*6.4,7.3,z),(sign*6.4,9.16,z),.082,'silver',7)
            g.rod((sign*6.4,9.16,z),(sign*6.4,9.49,z+.27),.082,'silver',7)
            g.rod((sign*6.4,9.49,z+.27),(sign*6.2,9.49,z+.27),.082,'silver',7)
            g.box((sign*6.34,7.79,z),(.32,.09,.19),'steel')
        g.rod((sign*6.33,11.26,2.01),(sign*6.33,11.26,9.44),.059,'light',6)
        for k in range(3):
            g.box((sign*6.29,11.26,2.18+3.33*k),(.21,.17,.061),'steel')
    for z in (13.05,16.77):
        g.box((5.836,14.56,z),(.135,2.89,.12),'light')
    safety(g,5.8,10.73,14.02)
    for z in (14.33,14.96):
        g.box((5.86,14.74,z),(.14,.41,.53),'cream')
        g.box((5.938,14.75,z),(.032,.077,.41),'steel')
    # Low ventilators beside the mast.
    for s in (-1,1):
        for i in range(2):
            g.block((s*2.7,16.38,2.93+1.32*i),(1.16,.93,1.12),'steel',.094,top='light')
            g.box((3.275*s,16.44,2.93+1.32*i),(.052,.51,.79),'charcoal')
        g.rail([(s*2.52,15.92,.23),(s*2.18 if s>0 else 0,15.92,.23)])
        # Thin painted arc and dashed boundary on the dark non-skid surface.
        for j in range(36):
            def arc(k,r):
                angle=tau*k/48+tau/8
                return s*(6+r*cos(angle)),15.935,3.64+r*sin(angle)
            g.face([arc(j,1.847),arc(j,1.957),arc(j+1,1.957),arc(j+1,1.847)],
                   'red' if j%4 else 'cream',normal=(0,1,0))
    for z in (18.16,19.42):
        g.block((2.29,16.43,z),(.94,1.04,1.17),'steel',.12,top='light')
    for x in (3.8,4.35):
        for y in (16.25,16.75):
            g.rod((x,y,18.28),(x,y,20.31),.238,'silver',8)
            for z in (18.64,19.95):
                g.rod((x,y,z),(x,y,z+.08),.257,'steel',8,caps=False)
    g.box((4.08,15.995,19.3),(1.23,.16,1.84),'steel')
    exhaust(g,-3.9,13.2,15.92,-1)
    slab(g,-5.51,-1.58,17.42,20.87,15.89,19.12,chamfer=.27)
    vents(g,-5.51,19.01,17.46,3,h=1.77,w=.73,step=.89,ribs=9)
    g.rail([(-5.09,19.12,17.56),(-5.37,19.12,17.93),(-5.37,19.12,19.03)])


def waist(g):
    g.group('Tico structure Waist')
    slab(g,-3.33,3.33,-15.86,1.62,7.04,13.18,chamfer=.36)
    slab(g,-4,4,.34,1.71,7.05,13.17,upper=(-5.99,5.99,.34,1.71),chamfer=.31)
    for s in (-1,1):
        ladder(g,3.424*s,-3.94,7.18,13.53)
        door(g,s*3.33,-1.78,7.12)
        safety(g,3.33*s,-5.48,8.37)
        g.rail([(s*3.18,13.18,-15.58),(s*3.18,13.18,-4.37)])
        g.rail([(s*3.18,13.18,-3.49),(s*3.18,13.18,-.21),(s*4.85,13.18,.37)])
        g.beam((s*3.18,7.46,-1.21),(s*6,7.46,1.43),.14,.11,'steel')

        g.loft([(s*3.25,7.08,-1.49),(s*3.25,7.08,1.48),(s*6.19,7.08,1.48)],
               [(s*3.25,13.16,-1.49),(s*3.25,13.16,1.48),(s*6.19,13.16,1.48)],
               'haze','deck')
        for y in (11.93,12.21,12.49):
            g.box((4.69*s,y,-.089),(.087,.192,1.14),'charcoal',yaw=45*s)
        g.box((3.415*s,9.61,-5.41),(.31,.59,.78),'green')
        g.rod((3.42*s,9.86,-5.41),(3.42*s,12.92,-5.41),.058,'light',6)
    stair(g,1.67,-2.14,13.18,.235,15.92)
    stair(g,1.89,-10.97,13.18,-13.44,15.92)


def hangar(g):
    g.group('Tico structure Hangar')
    slab(g,-8.23,6.7,-29.3,-15.8,7.045,15.92,chamfer=.12)
    slab(g,-6.85,4.48,-15.83,-13.37,13.05,15.9,
         upper=(-6.43,3.33,-15.83,-13.37),chamfer=.28)
    for s in (-1,1):
        x=-8.23 if s<0 else 6.7
        for y in ((9.96,13.18,15.88) if s<0 else (15.885,)):
            g.box((x,y,-22.56),(.114,.1,13.28),'light')
        for z in (-28.54,-16.93):
            g.box((x+.05*s,12.08,z),(.116,.38,.48),'steel')
    vents(g,-8.23,-18.48,14.43,2,h=1.75,w=.699,step=.88,ribs=7)
    ladder(g,6.79,-26.49,9.94,16.34)
    door(g,6.7,-25.5,13.05)
    slab(g,6.65,7.97,-26.14,-17.29,12.84,13.055,chamfer=.085)
    g.rail([(6.72,13.055,-26.02),(7.89,13.055,-26.02),
            (7.89,13.055,-17.42),(6.72,13.055,-17.42)])
    for z in (-25.82,-23.85,-21.96,-20.07,-17.73):
        g.beam((6.67,12.13,z),(7.81,12.908,z),.068,.122,'steel')
    slab(g,1.83,7.59,-30.04,-22.46,15.65,15.93,chamfer=.2)
    g.rail([(3.1,15.92,-29.91),(7.36,15.92,-29.91),(7.36,15.92,-22.58),(6.65,15.92,-22.58)])
    # Raised ventilation chamber and starboard uptake.
    slab(g,.84,6.75,-29.05,-24.12,15.87,18.4,chamfer=.18)
    vents(g,6.75,-26.55,17.05,4,h=1.55,w=.92,step=1.13,ribs=7)
    # Search light and platform at the outboard aft corner.
    g.rod((5.79,18.38,-27.98),(5.79,19.16,-27.98),.16,'haze',8,.12)
    g.rod((5.79,19.13,-27.98),(5.79,19.24,-27.98),.84,'steel',16)
    g.rod((5.79,19.19,-27.98),(5.79,19.81,-27.98),.22,'haze',8)
    g.rod((5.55,19.86,-27.76),(6.12,20.1,-28.32),.318,'steel',14,.567)
    g.rod((6.12,20.1,-28.32),(6.15,20.11,-28.35),.495,'light',14)
    g.rod((6.15,20.11,-28.35),(6.16,20.12,-28.36),.373,'glass',14)
    g.rail([(1.09,18.4,-28.87),(6.5,18.4,-28.87),(6.5,18.4,-24.26)])
    exhaust(g,3.94,-19.86,13.62,1)
    g.rail([(6.55,15.92,-24.13),(6.55,15.92,-16.1),(3.25,15.92,-13.67)])
    # The upper house is offset to port with the roof stepping down towards the waist.
    g.group('Tico structure After house')
    slab(g,-8.22,.14,-29.28,-18.14,15.896,22.17,
         upper=(-6.89,-.14,-27.74,-18.14),chamfer=.1)
    slab(g,-8.21,.2,-18.16,-13.33,15.91,19.74,
         upper=(-7.4,.15,-18.16,-13.33),chamfer=.37)
    octagon(g,(-4.2,19.83,-28.33),(1,0,0),(0,1,.246),(0,.246,-1),3.7,3.71)
    octagon(g,(-7.369,19.924,-22.54),(0,0,1),(.212,1,0),(-1,.212,0),3.71,3.68)
    for z in (-24.86,-20.31):
        g.beam((-8.24,15.92,z),(-6.89,22.2,z),.11,.12,'light')
    g.rail([(-6.72,22.17,-18.31),(-6.72,22.17,-27.59),
            (-.26,22.17,-27.59),(-.26,22.17,-18.31),(-6.72,22.17,-18.31)])
    g.rail([(-7.21,19.74,-18.05),(-7.21,19.74,-13.86),(-6.86,19.74,-13.51),(.04,19.74,-13.51)])
    g.rod((-2.73,22.13,-24),(-2.73,22.57,-24),.83,'haze',16)
    g.rod((-5.1,22.11,-19.3),(-5.1,24.7,-19.3),1.11,'haze',16,1.02)
    g.rod((-5.1,24.51,-19.3),(-5.1,24.79,-19.3),1.08,'steel',16,2.36)
    g.rod((-5.1,24.79,-19.3),(-5.1,24.87,-19.3),2.36,'deck',20)
    g.rod((-5.1,24.85,-19.3),(-5.1,25.29,-19.3),.81,'haze',16)
    circular_rail(g,-5.1,24.86,-19.3,2.28)
    g.rod((-5.83,19.72,-15.72),(-5.83,21.35,-15.72),.116,'steel')
    g.rod((-5.83,21.31,-15.72),(-5.83,21.98,-15.72),.727,'haze',14)
    g.ball((-5.83,22.03,-15.72),(.72,.54,.72),'light',14,8)
    slab(g,-7.26,-5.91,-15.91,-13.63,13.32,15.98,chamfer=.14)
    vents(g,-7.26,-14.73,14.73,2,h=1.62,w=.74,step=.86,ribs=6)
    stair(g,.75,-13.65,15.92,-16.83,19.74)
    slab(g,.09,1.46,-18.52,-16.74,19.47,19.74,chamfer=.07)
    ladder(g,.185,-20.4,15.92,22.39)
    for y in (16.15,18.95,21.72):
        g.box((.012,y,-20.4),(.42,.07,.718),'steel')


def build(g):
    bridge(g)
    amidships(g)
    waist(g)
    hangar(g)
