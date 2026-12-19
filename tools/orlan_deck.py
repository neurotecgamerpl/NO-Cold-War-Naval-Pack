"""Orlan • deck edge, forecastle, hangar lift and underwater fittings.

All positions in metres, with positive Z towards the bow. Short runs of
railings and individual deck fixtures follow their local damage sections.
"""
from math import ceil, sin, cos, tau
import numpy as np
from orlan_hull import deck, width, side_x, STERN
from tico_draw import unit

UP = (0, 1, 0)
PAD = '#284941'
SEAM = '#293c39'
COVER = '#914d40'
RIM = '#643b32'


def stripe(g, start, end, size, height, colour='white'):
    """Lay a strip on the local sheer, keeping it off neighbouring paint."""
    x0,z0 = start
    x1,z1 = end
    u,v = unit(np.array((z1-z0, x0-x1)))*size*.5
    n = max(1, ceil(abs(z1-z0)/1.5))
    def point(j,k):
        x,z = x0+(x1-x0)*j/n+u*k, z0+(z1-z0)*j/n+v*k
        return (x,deck(z)+height,z)
    for i in range(n):
        g.face([point(i,-1),point(i,1),point(i+1,1),point(i+1,-1)],colour,UP)


def stern_gear(g, s, side):
    # The blades are swept in opposite directions and centred on their hubs.
    x,y,z = s*7.96, -7.09, -107.62
    g.group('Shaft alley '+side)
    def shaft(k):
        return (x,y+.035*(k-z),k)
    g.rod(shaft(z+.34),shaft(-85.),.255,'bottom',12,.45)
    for k in (-103.75,-97.55):
        for a in (-1,1):
            g.beam(shaft(k),(x+a*1.41,-.24,k+.76),.264,.51,'bottom')
        g.rod(shaft(k-.61),shaft(k+.61),.476,'bottom',10)
    g.rod(shaft(-94.3),shaft(-87),.47,'bottom',10,.95)
    g.rod((x,-4.04,-112.86),(x,-.12,-112.86),.31,'bottom',10)
    g.group('Rudder '+side,(x,-3.86,-112.86))
    def profile(h,w,lead,chord):
        return [(x+u*w,h,lead-t*chord) for u,t in (
            (0.,0.),(.71,.03),(1.,.22),(.94,.44),(.46,.79),(.138,1.),
            (-.138,1.),(-.46,.79),(-.94,.44),(-1.,.22),(-.71,.03))]
    g.loft(profile(-9.24,.185,-111.95,2.52),profile(-2.39,.31,-110.94,3.83),'bottom')
    g.group('Screw '+side,(x,y,z))
    for a,b,r0,r1 in ((-1.42,-.8,0.,.44),(-.8,.31,.44,.55),(.31,.89,.55,.38)):
        g.rod((x,y,z+a),(x,y,z+b),r0,'brass',14,r1,caps=False)
    g.rod((x,y,z+.89),(x,y,z+.94),.38,'brass',14)
    for j in range(5):
        rims = []
        # Ring sections have a convex leading edge and a sharpened trailing edge.
        for r,q,angle,pitch in ((.365,.29,-.09,.92),(.96,.50,.02,.71),(1.78,.74,.12,.58),
                                 (2.43,.73,.265,.43),(2.81,.49,.42,.33),(2.99,.19,.53,.27),
                                 (3.02,.022,.56,.25)):
            t = j*tau/5+s*angle
            rims.append([(x+r*cos(t)-q*a*sin(t),y+r*sin(t)+q*a*cos(t),
                          z+q*(s*pitch*a+.107*b)) for a,b in (
                              (-1,0),(-.45,.88),(.58,.69),(1,0),(.72,-.83),(-.55,-.67))])
        for a,b in zip(rims,rims[1:]):
            g.loft(a,b,'brass',top=b is rims[-1] and 'brass',bottom=False)


def bulwark(g, path, height):
    """Folded strip with painted cap. Input path runs along the outer edge."""
    path = np.asarray(path)
    last = None
    for i,(x,y,z) in enumerate(path):
        outward = unit(np.array((x,0.,0.))) if x else np.array((0.,0.,1.))
        tangent = path[min(i+1,len(path)-1)]-path[max(0,i-1)]
        inward = unit(np.cross(tangent,UP))
        if inward@outward > 0:
            inward *= -1
        rim = np.array((x,y,z))
        section = np.array([rim+inward*u+(0,h,0) for u,h in (
            (0,-.08),(0,height),(.11,height),(.11,-.08))])
        if last is not None:
            g.loft(last,section,'haze',bottom=i==1 and 'haze',top=i==len(path)-1 and 'haze')
            g.beam((last[1]+last[2])*.5,(section[1]+section[2])*.5,.21,.076,'light')
        if i%2==1:
            g.beam(rim+inward*.286,rim+inward*.11+(0,height-.07,0),.09,.094,'steel')
        last = section


def edge_rails(g,s,side):
    def p(z):
        return (s*(width(z)-.072),deck(z),z)
    # Allow for the sloped coaming at the aft break and a short vertical
    # step at the forward end of the waist.
    for j,(a,b) in enumerate(((-102.1,-86.),(-86.,-82.5),(-82.5,-67.),(-67.,-46.),
                              (-46.,-23.),(-23.,-2.),(-2.,20.),(20.,42.),(42.,64.),(64.,69.8))):
        g.group(f'Waist guard {side} {j}')
        count = ceil((b-a)/2.19) if a!=-86 else 5
        points = [p(z) for z in np.linspace(a,b,count+1)]
        # Keep the upper handrail pale against the water.
        for i,(x,y,z) in enumerate(points):
            if i<count or b==69.8:
                g.rod((x,y-.065,z),(x,y+1.02,z),.039,'light',5,caps=False)
        for a0,b0 in zip(points,points[1:]):
            for h,r,c in ((.52,.021,'rail'),(1.02,.034,'light')):
                g.rod(np.add(a0,(0,h,0)),np.add(b0,(0,h,0)),r,c,5,caps=False)
            g.beam(np.add(a0,(0,.048,0)),np.add(b0,(0,.048,0)),.14,.129,'steel')
    g.group('Quarter bulwark '+side)
    bulwark(g,[p(z) for z in (STERN+.095,-124.,-123.,-122.,-121.,-120.,
                              -118.,-116.,-114.,-112.,-110.,-108.,-106.,-104.,-102.1)],1.00)
    for i,(a,b) in enumerate(((70.1,83.),(83.,103.),(103.,124.97))):
        g.group(f'Forecastle bulwark {side} {i}')
        bulwark(g,[p(z) for z in np.linspace(a,b,ceil((b-a)/1.6)+1)],1.02)
    g.group('Forecastle landing '+side)
    # Close the exposed side of the step between the two runs of handrail.
    g.box((s*12.474,11.86,70.029),(.169,3.682,.239),'haze')
    g.beam((s*12.47,13.674,70.089),(s*12.544,10.971,69.25),.082,.071,'light')
    x = s*10.48
    for e in (-.48,.48):
        g.beam((x+e,deck(67.16)-.075,67.16),(x+e,deck(70.25)-.06,70.25),.095,.18,'haze')
        g.rail([(x+e,deck(67.16),67.16),(x+e,deck(70.25),70.25)],'light',.94,1.62,.029)
    for j in range(11):
        z = 67.27+j*.269
        g.box((x,10.06+.261*j,z),(1.05,.079,.308),'steel')
    for a,b in ((9.23,9.82),(11.14,12.41)):
        g.rail([(s*a,deck(70.24),70.24),(s*b,deck(70.24),70.24)],'light',1.,2.05,.03)


def bitts(g,x,z):
    y = deck(z)
    g.block((x,y+.035,z),(.78,.18,1.65),'steel',.118)
    for v in (-.436,.436):
        g.rod((x,y+.11,z+v),(x,y+.655,z+v),.185,'charcoal',8,.178,caps=False)
        g.rod((x,y+.65,z+v),(x,y+.716,z+v),.229,'steel',8)


def mooring(g,s,side):
    # Batch small deck hardware into its existing rail section.
    def local(z):
        if z < -102.1:
            g.group('Quarter bulwark '+side)
        elif z > 70.:
            g.group(f'Forecastle bulwark {side} {int(z>83.)+int(z>103.)}')
        else:
            i = int(np.searchsorted([-86.,-82.5,-67.,-46.,-23.,-2.,20.,42.,64.],z))
            g.group(f'Waist guard {side} {i}')
    for z in (-120.55,-112.62,-103.7,-80.06,-53.8,-36.8,-7.3,18.92,49.1,61.7,86.13,101.26,105.45):
        local(z)
        bitts(g,s*(width(z)-(2.00 if z<-110 else 1.12)),z)
    for z in (-119.1,-110.5,-104.46,97.83,108.36,120.21):
        local(z)
        y = deck(z)+.53
        x = s*(width(z)-.116)
        d = s*(width(z+.35)-width(z-.35))/.7
        t = unit(np.array([d,0.,1.]))
        n = unit(np.array([s,0.,-s*d]))
        centre = np.array((x,y,z))
        # A dark, inset slot and a rolled lip on both faces of the rail.
        for across in (-.11,.105):
            spline = [centre+n*across+t*u+(0,h,0) for u,h in (
                (-.55,0),(-.46,-.146),(-.34,-.188),(.34,-.188),(.46,-.146),(.55,0),
                (.46,.146),(.34,.188),(-.34,.188),(-.46,.146))]
            g.face(spline,'charcoal',n*across)
            for a,b in zip(spline,spline[1:]+spline[:1]):
                g.rod(a,b,.045,'light',4,caps=False)
    for z in (-76.12,-43.1,-16.2,12.62,48.15):
        local(z)
        x,y = s*(width(z)-.088),deck(z)+.57
        g.ring((x,y,z),.327,.074,'orange',12,(s,0,0),4)
        for k in (-1,1):
            g.box((x,y+.32*k,z),(.16,.15,.147),'white')
            g.box((x,y,z+.32*k),(.16,.147,.15),'white')


def capstan(g,x,z,r=.485):
    y = deck(z)
    for a,b,r0,r1,colour in ((-.096,.12,1.16,1.05,'steel'),(.12,.27,1.,.84,'haze'),
                              (.27,.86,.716,.716,'charcoal'),(.86,.932,.82,1.,'light'),
                              (.932,.98,1.,1.,'steel')):
        g.rod((x,y+a,z),(x,y+b,z),r*r0,colour,12,r*r1,caps=b in (.12,.27,.932,.98))


def windlass(g,s,side):
    g.group('Windlass '+side)
    x = s*1.72
    z = 104.22
    capstan(g,x,z,.64)
    capstan(g,s*6.38,93.86,.644)
    g.block((s*1.46,deck(105.75)+.183,105.75),(1.06,.53,.94),'steel',.115,'light')
    g.rod((s*1.05,deck(105.75)+.62,105.75),(s*2.08,deck(105.75)+.62,105.75),.223,'charcoal')
    g.group('Chain and hawse '+side)
    # Interlocking links alternate their plane along the short run on deck.
    def point(t):
        dz=105.82+12.05*t
        return (s*(1.72-.11*t),deck(dz)+.145+.68*max(0.,1-t*6)**2,dz)
    for i in range(37):
        c = np.array(point(i/36))
        a = np.array([1.,0.,0.]) if i%2 else np.array([0.,1.,0.])
        b = unit(np.subtract(point((i+.5)/36),point((i-.5)/36)))
        shape = [c+a*(.122*cos(j*tau/6))+b*(.228*sin(j*tau/6)) for j in range(6)]
        for p,q in zip(shape,shape[1:]+shape[:1]):
            g.rod(p,q,.049,'charcoal',4,caps=False)
    y = deck(117.86)
    g.block((1.60*s,y+.089,117.86),(.944,.376,2.1),'steel',.24,'haze')
    g.rod((1.60*s,y+.275,117.86),(1.60*s,y+.298,117.86),.376,'charcoal',12)
    g.ring((1.60*s,y+.306,117.86),.39,.066,'light',14,m=4)
    # Stockless anchor resting against the curved shell, flukes swept up.
    z = 117.05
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


def lift_and_pad(g):
    g.group('Hangar lift')
    g.block((0,6.239,-92.96),(7.48,.117,13.64),'steel',.29,'charcoal')
    for s in (-1,1):
        g.block((s*1.823,6.319,-92.96),(3.592,.066,13.34),RIM,.135,COVER)
        for j in range(8):
            g.box((s*3.36,6.364,-98.92+j*1.69),(.103,.018,.819),'cream')
        for j in range(4):
            z = -98.+3.34*j
            g.box((s*.193,6.365,z),(.236,.027,.69),RIM)
            g.box((s*.17,6.397,z),(.068,.067,.37),'steel')
            g.box((s*3.582,6.381,z),(.271,.093,.891),'steel')
            g.rod((s*3.594,6.433,z-.325),(s*3.594,6.433,z+.325),.062,'light',6)
        g.beam((s*3.672,6.37,-99.48),(s*3.672,6.37,-86.34),.071,.054,'haze')
    g.group('Flight deck markings')
    center = -111.32
    # A non-slip octagonal patch, broken into strips to follow the sheer.
    for j in range(-12,12):
        def p(k,s):
            d = k*.493
            z = center+d
            return (s*min(6.13,9.76-abs(d)),deck(z)+.023,z)
        g.face([p(j,-1),p(j,1),p(j+1,1),p(j+1,-1)],PAD,UP)
    def ring(r,w,n):
        def p(i,k):
            t = tau*i/n
            z = center+sin(t)*(r+w*k)
            return ((r+w*k)*cos(t),deck(z)+.057,z)
        for i in range(n):
            g.face([p(i,0),p(i,1),p(i+1,1),p(i+1,0)],'white',UP)
    ring(4.63,.233,64)
    ring(1.307,.224,36)
    for s in (-1,1):
        stripe(g,(s*6.37,center),(s*10.47,center),.207,.035)
        for k in (-1,1):
            stripe(g,(s*5.08,center+k*5.08),(s*7.9,center+k*7.9),.197,.039)
        for j in range(5):
            stripe(g,(s*1.4,center+j*.823+.132),(s*1.4,center+j*.823+.762),.184,.061)
    # Recessed transport guides and their bare metal borders.
    for x in (-3.63,0.,3.63):
        end = -100.04 if x==0 else -92.17
        stripe(g,(x,-118.67),(x,min(-99.75,end)),.236,.073,SEAM)
        for sign in (-1,1):
            u = x+sign*.121
            stripe(g,(u,-118.67),(u,min(-99.75,end)),.033,.08,'steel')
        if x:
            g.group('Hangar lift')
            g.box((x,6.366,-95.965),(.207,.034,7.77),'rail')
            g.group('Flight deck markings')
        g.box((x,deck(-118.67)+.10,-118.67),(.29,.146,.11),'steel')
    for s in (-1,1):
        for j in range(6):
            z = -118.55+j*2.85
            x = s*(7.67+.26*(j%2))
            if j in (0,5):
                x = s*5.24
            y = deck(z)
            g.rod((x,y+.006,z),(x,y+.038,z),.155,'rail',8)
            g.box((x,y+.053,z),(.21,.036,.048),'light')
            g.box((x,y+.049,z),(.048,.038,.21),'light')
        for j in (-1,1):
            for x0,d in ((6.92,1.66),(6.92,4.117),(4.20,6.84)):
                x,z = s*x0,center+j*d
                y = deck(z)
                g.rod((x,y-.035,z),(x,y+.062,z),.133,'steel',8)
                g.rod((x,y+.059,z),(x,y+.118,z),.089,'green',8,.061)


def transom(g):
    from orlan_hull import transom_z
    g.group('Stern coaming')
    z = STERN+.093
    for s in (-1,1):
        x1 = width(z)-.094
        g.box((s*(x1+3.99)*.5,deck(z)+.46,z),(x1-3.99,1.08,.136),'haze')
        g.box((s*(x1+3.99)*.5,deck(z)+1.,z),(x1-3.96,.072,.177),'light')
        g.box((s*5.57,deck(z)+.48,z),(.972,.335,.16),'charcoal')
        for k in (-1,1):
            g.box((s*5.57,deck(z)+.48+.18*k,z),(1.044,.088,.173),'steel')
        g.rail([(s*.10,deck(z),z),(s*3.99,deck(z),z)],'light',1.,2.,.033)
    g.group('Stern access shutter')
    def at(x,h,d):
        return (x,h,transom_z(h)-d)
    # The transom rolls under the deck edge, so break the shutter into strips.
    levels = [1.32,1.95,2.4,2.97,3.55,4.17,4.74,5.08,5.49,5.72]
    for i,(y0,y1) in enumerate(zip(levels,levels[1:])):
        g.face([at(-2.44,y0,.084),at(2.44,y0,.084),at(2.44,y1,.084),at(-2.44,y1,.084)],
               'haze',(0,-.8,-1))
        if i%2==0:
            g.beam(at(-2.45,y0,.105),at(2.45,y0,.105),.072,.083,'steel')
        for s in (-1,1):
            x = s*2.476
            g.beam(at(x,y0,.09),at(x,y1,.09),.159,.169,'steel')
    g.box((0,6.324,z+2.18),(6.52,.252,4.14),RIM)
    g.group('Stern light staff')
    base = (0,6.392,-123.81)
    g.rod(base,(0,12.41,-125.31),.103,'haze',7,.047)
    g.rod((0,12.32,-125.287),(0,12.55,-125.34),.091,'cream',7)
    for s in (-1,1):
        g.rod((s*1.675,6.364,-120.63),(0,9.059,-124.48),.042,'steel',5)
        g.rod((s*3.56,6.401,-123.04),(0,11.081,-124.986),.018,'rail',4,caps=False)
        g.box((s*1.122,6.52,-122.246),(1.967,.167,2.49),COVER)
        g.box((s*1.122,6.61,-122.246),(1.866,.045,2.36),RIM)
        g.box((s*1.122,6.643,-122.246),(1.757,.039,2.221),COVER)


def hatch(g,x,z,size=1.):
    y = deck(z)
    g.block((x,y+.066,z),(1.15*size,.25,1.61*size),'steel',.163,'haze')
    g.block((x,y+.205,z),(1.03*size,.11,1.5*size),'light',.139,'haze')
    g.box((x,y+.275,z),(.291,.063,.071),'silver')
    for k in (-1,1):
        g.box((x+.48*size,y+.196,z+k*.42*size),(.19,.109,.137),'rail')


def wavebreak(g):
    g.group('Breakwater')
    def point(x,z,h):
        return np.array([x,deck(z)+h,z])
    for s in (-1,1):
        path = [(0.,102.41),(s*2.172,102.41),(s*6.989,97.72)]
        for a,b in zip(path,path[1:]):
            norm = unit(np.array([a[1]-b[1],0.,b[0]-a[0]]))*s
            def rim(x,z):
                return [point(x,z,h)+norm*u for u,h in ((0,-.117),(.171,-.117),(.033,1.024),(-.084,1.024))]
            g.loft(rim(*a),rim(*b),'haze')
            g.beam(point(*a,1.033),point(*b,1.033),.221,.067,'light')
            n = ceil(np.linalg.norm(np.subtract(a,b))/1.325)
            for i in range(n):
                x,z = np.array(a)+(np.subtract(b,a)*(i+.5)/n)
                g.beam(point(x,z,.038)-norm*.77,point(x,z,.901)-norm*.017,.115,.118,'steel')
        hatch(g,3.498*s,99.01,.795)
        for z in (96.31,97.37):
            g.rod((s*5.8,deck(z)-.037,z),(s*5.8,deck(z)+.41,z),.147,'haze',8)
            g.rod((s*5.8,deck(z)+.39,z),(s*5.8,deck(z)+.51,z),.223,'light',8,.155)


def forecastle(g):
    g.group('Bow stem')
    g.block((0,15.303,124.88),(.936,1.131,.27),'haze',.116,'light')
    g.rod((0,14.54,123.771),(0,18.48,124.213),.088,'light',7,.044)
    for s in (-1,1):
        g.rod((s*.851,14.712,121.58),(0,17.09,124.042),.027,'steel',5,caps=False)
    g.rod((0,18.37,124.201),(0,18.59,124.23),.084,'cream',7)
    bitts(g,0,117.98)
    g.group('Forecastle hatch cover')
    # A bevelled, raised pair of covers with a shadow gap at the centre.
    for s in (-1,1):
        x = s*2.177
        g.block((x,13.618,91.396),(4.281,.72,4.32),'haze',.293,'light',.182)
        g.block((x,14.002,91.396),(3.756,.101,3.887),'steel',.115,'deck')
        for j in range(5):
            g.box((x,14.064,89.818+j*.787),(3.61,.045,.086),'haze')
        for j in (-1,1):
            g.box((s*4.211,13.883,91.396+j*1.53),(.428,.234,.441),'steel')
        hatch(g,6.41*s,80.39)
        for z in (85.42,86.33):
            g.rod((s*7.152,deck(z)-.041,z),(s*7.152,deck(z)+.51,z),.226,'haze',8)
            g.rod((s*7.152,deck(z)+.476,z),(s*7.152,deck(z)+.645,z),.327,'light',8,.243)


def aft_access(g,s,side):
    g.group('Aft passage '+side)
    x = s*10.736
    # Handrails and narrow stair along the actual slope of the raised deck.
    for h in (-.503,.503):
        path = [(x+h,deck(z),z) for z in (-86.62,-86.,-85.2,-83.3,-82.49,-81.83)]
        g.rail(path,'light',.98,2.26,.027)
    for i in range(12):
        z = -85.976+i*.314
        g.box((x,deck(z)+.112,z),(1.112,.105,.342),'steel')
    g.group('Quarter bulwark '+side)
    capstan(g,s*9.36,-102.72,.504)
    g.group('Aft lockers '+side)
    hatch(g,s*7.61,-66.31,1.05)
    hatch(g,s*6.48,-74.7,.87)
    for j in range(2):
        u = s*(5.923+j*1.566)
        g.block((u,9.287,-70.53),(1.446,.902,2.544),'haze',.125,'steel',.057)
        g.box((u,9.797,-70.53),(1.36,.127,2.431),'light')
        for k in range(6):
            g.box((u,9.833,-71.48+k*.363),(1.154,.093,.201),'steel')


def build(g):
    for s,side in ((-1,'port'),(1,'starboard')):
        stern_gear(g,s,side)
        edge_rails(g,s,side)
        mooring(g,s,side)
        windlass(g,s,side)
        aft_access(g,s,side)
    lift_and_pad(g)
    transom(g)
    forecastle(g)
    wavebreak(g)
