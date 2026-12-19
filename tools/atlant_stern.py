"""Atlant aft superstructure, flight deck and ship's boats in ship coordinates."""
from math import cos, sin, pi
import numpy as np


def build(g):
    # Keep the original groups and their damage pivots.
    g.group('Stern fittings')
    g.nodes['Stern fittings'][1].clear()
    flight_deck(g)
    g.group('Hangar', (0, 8, -63))
    g.nodes['Hangar'][1].clear()
    hangar(g)
    g.group('Uptakes', (0, 13, -21))
    for side in (-1, 1):
        tender(g, side)


def web(g, a, b, depth, width, material='hull'):
    """A closed rectangular section between two points in a vertical plane."""
    a, b = g.V(a), g.V(b)
    v = g.unit(b-a)
    across = np.cross(v, (0, 1, 0))
    if np.linalg.norm(across) < 1e-6:
        across = g.V((0, 0, 1))
    u = g.unit(across)
    w = np.cross(u, v)
    profile = [w * (s * depth/2) + u * (t * width/2)
               for s,t in ((-1,-1),(-1,1),(1,1),(1,-1))]
    g.bridge([p+profile for p in (a,b)], material)


def spindle(g, x,y,z, radii, n=14):
    for (dy,r,_), (dy2,r2,material) in zip(radii, radii[1:]):
        g.cyl((x,y+dy,z), (x,y+dy2,z), r, material, n, r2)


def drum(g, x,y,z, sign):
    # Horizontal mooring-line reel with a pair of A-frames and coiled rope.
    ax = lambda u: (x+u*sign, y+.55, z)
    for dx in (-.43,.43):
        for dz in (-.35,.35):
            web(g, (x+dx*sign,y,z+dz), ax(dx), .105,.093)
        g.cyl(ax(dx-.044), ax(dx+.044), .195,'light',10)
    g.cyl(ax(-.54), ax(.54), .089,'steel',10)
    for dx in (-.33,.33):
        g.cyl(ax(dx-.026), ax(dx+.026), .448,'steel',16)
    for j in range(8):
        dx = -.311+.078*j
        g.cyl(ax(dx),ax(dx+.078),.333 if j%2 else .323,'brass',12,cap=False)
    g.box(x, y-.025,z,1.08,.089,.94,'steel')


def landing_marks(g):
    # Flat paint. Bands stop at the edge of each circle instead of crossing it.
    zc = -85.05
    def paint(points, y=7.657, color='foam'):
        g.face([(x,y,z) for x,z in points],color,(0,1,0))
    def band(x,w,a,b):
        # Clip stripe ends to the actual facets of the two painted rings.
        cuts=[x-w/2,x+w/2]
        def arc(r,n):
            angles = np.linspace(-pi/2,pi/2,n//2+1)
            u,v = r*np.sin(angles),zc+r*np.cos(angles)
            cuts.extend(u[(u>cuts[0]) & (u<cuts[1])])
            return lambda t: float(np.interp(t,u,v))
        lo,hi = arc(*a), arc(*b) if b else lambda t: -73.03
        cuts.sort()
        for u,v in zip(cuts,cuts[1:]):
            paint([(u,lo(u)),(v,lo(v)),(v,hi(v)),(u,hi(u))])
    for radius,width,steps in ((4.11,.204,84),(1.41,.148,56)):
        for i in range(steps):
            paint([(r*sin(j*2*pi/steps),zc+r*cos(j*2*pi/steps))
                   for j,r in ((i,radius-width/2),(i,radius+width/2),
                               (i+1,radius+width/2),(i+1,radius-width/2))])
    band(0,.37,(4.212,84),None)
    for s in (-1,1):
        band(s*1.41,.141,(1.484,56),(4.008,84))
        band(s*.855,.149,(4.212,84),None)
        # Chamfered safety border and short return at the shoulders.
        outline = [(0,-91.815),(3.36,-91.815),(4.97,-90.46),
                   (4.97,-79.30),(3.555,-77.79),(3.15,-77.79),(3.15,-77.43)]
        points = np.array(outline)
        normals = np.diff(points,axis=0)[:,::-1]*[1,-1]
        normals /= np.linalg.norm(normals,axis=1)[:,None]
        last = normals[0]
        for i,p in enumerate(points):
            nxt = normals[min(i,len(normals)-1)]
            miter = (last+nxt)*(.046/(1+np.dot(last,nxt)))
            if i:
                paint([(s*x,z) for x,z in (prev-offset,p-miter,p+miter,prev+offset)])
            last,prev,offset=nxt,p,miter
        for z in (-89.9,-88.05,-86.05,-84.05,-82.05,-80.05):
            x=s*4.685
            for r,h,m in ((.108,7.654,'edge'),(.061,7.66,'steel')):
                paint([(x+r*cos(k*pi/4),z+r*sin(k*pi/4)) for k in range(8)],h,m)


def safety_net(g, a, b, n):
    # Fold-out panels, lit from either side. Use thin flat strips for the mesh.
    a,b = g.V(a),g.V(b)
    v = g.unit(b-a)
    u = np.cross(v,(0,1,0))
    if u[0]*a[0]<0:
        u = -u
    u[1] = -.235
    a1, b1 = a+u*1.10,b+u*1.10
    for p,q in ((a,a1),(a1,b1),(b1,b)):
        web(g,p,q,.052,.054,'steel')
    for zwise,count in ((False,6),(True,n)):
        for i in range(1,count):
            if zwise:
                start = a+(b-a)*i/count
                end = start+1.1*u
                q = v
            else:
                start = a + (i*1.1/count)*u
                end = b + (i*1.1/count)*u
                q = u
            strip = [start-q*.012,start+q*.012,end+q*.012,end-q*.012]
            for sy in (-1,1):
                g.face(strip,'pipe',(0,sy,0))


def flight_deck(g):
    base = [(-92.1,3.54),(-90.7,5.17),(-79.15,5.17),(-77.42,3.58),
            (-74.44,3.58),(-73.03,2.60),(-72.72,2.60)]
    g.footprint(7.23,.32,base,'hull')
    g.footprint(7.55,.09,base,'deck')
    landing_marks(g)
    # Continuous aft deck house and exposed cantilever structure.
    g.footprint(5.42,1.813,[(-90.83,1.93),(-89.65,2.51),(-77.65,2.51),
                           (-76.63,3.44),(-74.55,3.44),(-73.36,2.50),
                           (-72.14,2.50)],'hull')
    for s in (-1,1):
        g.box(s*4.18,7.05,-84.92,.17,.205,11.44,'steel')
        for z in (-90.45,-88.1,-85.6,-83.12,-80.58,-79.2):
            g.box(s*3.48,7.02,z,3.26,.227,.152,'hull')
            web(g,(s*2.35,5.82,z),(s*4.82,7.145,z),.133,.118,'plate')
            g.box(s*2.47,5.42,z,.17,1.65,.18,'plate')
        for a,b in ((-90.52,-87.88),(-87.72,-85.11),(-84.95,-82.39),(-82.22,-79.56)):
            safety_net(g,(s*5.13,7.404,a),(s*5.13,7.404,b),14)
        safety_net(g,(s*3.6,7.404,-92.0),(s*5.10,7.404,-90.71),10)
        safety_net(g,(s*5.12,7.404,-79.18),(s*3.76,7.404,-77.67),10)
        for z in (-90.68,-85.03,-79.36):
            x = s*5.10
            g.box(x,7.385,z,.244,.25,.16,'steel')
            g.cyl((x,7.635,z),(x,7.742,z),.069,'brass',8)
        # Service ladder up the forward shoulder of each catwalk.
        x,z = s*3.75,-77.02
        g.ladder(x,5.43,z,2.21,s)
        for dz in (-.24,.24):
            for h in (5.66,6.52,7.36):
                g.box(s*3.58,h,z+dz,.36,.076,.08,'plate')
            g.box(x,5.425,z+dz,.16,.085,.17,'steel')
        g.box(s*3.427,5.46,-75.65,.092,1.55,1.75,'steel')
        g.box(s*3.495,5.51,-75.98,.058,1.44,.88,'plate')
        g.box(s*3.536,6.17,-75.72,.075,.05,.22,'light')
        g.box(s*3.52,6.70,-75.98,.04,.16,.25,'red')
        g.life_ring(s*3.60,6.37,-74.98,(s,0,0))
        # Capstans, rope reels and paired bitts.
        spindle(g, s*7.61,5.41,-77.84,[
            (0,.72,None),(.14,.72,'steel'),(.21,.62,'plate'),(.57,.53,'hull'),
            (.64,.61,'steel'),(.75,.58,'plate'),(.80,.41,'steel'),
            (1.01,.36,'hull'),(1.11,.43,'light')])
        drum(g,s*5.315,5.428,-74.66,s)
        for x,z in ((6.82,-89.14),(7.71,-81.87),(8.47,-74.97),
                    (8.15,-69.3),(8.15,-52.6),(8.15,-29.4)):
            y = g.deck_height(z)-.024
            g.polybox(s*x,y,z,.69,.14,1.64,'steel',bevel=.46)
            for dz in (-.43,.43):
                spindle(g,s*x,y+.132,z+dz,[(0,.214,None),(.42,.215,'pipe'),(.49,.265,'plate')],10)
        web(g,(s*6.92,5.46,-92.28),(s*.32,5.46,-92.28),.19,.15,'steel')
        g.rail((s*6.92,5.45,-92.28),(s*.33,5.45,-92.28))
        # Protective boards on the outside of the existing deck rails.
        x1 = g.hull_stations[:,0]
        for z0,z1 in ((-84.45,-83.),(-83.,-80.),(-80.,-79.12)):
            def edge(z,y):
                return (s*(float(np.interp(z,x1,g.hull_stations[:,-1]))*.986-.02),y,z)
            web(g,edge(z0,5.88),edge(z1,5.88),.923,.106,'steel')
            for z in np.linspace(z0,z1,round((z1-z0)/.18)+1,endpoint=False):
                x,y,_ = edge(z,5.43)
                g.box(x+s*.055,y,z,.048,.899,.085,'plate')
            web(g,edge(z0,6.355),edge(z1,6.355),.052,.168,'light')
    # Raked jackstaff, a foot socket and twin stays on the transom.
    g.box(0,5.398,-92.12,.52,.45,.52,'hull')
    g.cyl((0,5.70,-92.20),(0,6.79,-92.39),.175,'steel',12,.118)
    g.cyl((0,6.62,-92.36),(0,11.96,-93.144),.09,'light',10,.043)
    for s in (-1,1):
        g.line((s*1.12,5.52,-92.28),(0,7.05,-92.42),.038,'plate')
    g.cyl((0,11.92,-93.14),(0,12.045,-93.15),.067,'brass',8)


def hangar(g):
    g.footprint(7.375,2.37,[(-63.75,3.90),(-62.17,5.49),(-53.02,5.49),(-51.05,4.71)],'hull')
    g.footprint(9.745,.19,[(-63.75,3.98),(-62.17,5.58),(-53.02,5.58),(-51.05,4.80)],'deck')
    g.polybox(0,9.925,-56.92,8.10,2.465,9.56,'plate',6.1,8.74,.24)
    g.polybox(0,12.39,-56.92,6.34,.14,8.98,'deck',bevel=.24)
    g.polybox(0,12.50,-59,5.20,.77,6.3,'hull',4.70,5.8,.24)
    g.polybox(0,13.27,-59,4.92,.1,6.02,'deck',bevel=.24)
    # Inclined hangar doors. The lower edge meets a threshold across the gap
    # between the flight deck and the rising stern walkway.
    g.box(0,7.151,-72.35,5.10,.473,1.34,'edge')
    g.footprint(7.37,.21,[(-72.00,2.52),(-69.25,2.77),(-67.08,2.98),
                          (-64.90,3.17),(-63.70,3.25)],'edge')
    def cover(z, w, top, setback=0):
        return [g.V((x,y,z+setback*(y-7.58)/4.42))
                for x,y in [(-w,7.58),(-w+.14,9.1),(-w*.76,top-.62),(-w*.56,top),
                            (w*.56,top),(w*.76,top-.62),(w-.14,9.1),(w,7.58)]]
    sections = [(-72.99,2.50,12.0,1.9),(-69.25,2.77,12.11),(-67.08,2.98,12.19),
                (-64.90,3.17,12.25),(-62.79,3.31,12.30),(-60.98,3.39,12.35)]
    rings=[cover(*row) for row in sections]
    g.bridge(rings,'plate')
    for section in rings:
        for a,b in zip(section, section[1:]):
            web(g,a,b,.073,.090,'hull')
    for p,q in zip(rings,rings[1:]):
        for i in (0,1,2,5,6,7):
            web(g,p[i],q[i],.078 if i in (1,6) else .111,.123,
                'steel' if i in (0,7) else 'hull')
    # Recessed paired shutters with a painted stripe and four horizontal folds.
    def door(x,h,offset=0):
        return (x, 7.59+h, -72.99+1.90*(h+.01)/4.42-offset)
    for s in (-1,1):
        for h,H,w,W in ((.05,1.13,2.21,2.02),(1.16,2.22,2.02,1.79),
                        (2.25,3.31,1.79,1.56),(3.34,4.24,1.56,1.28)):
            for a,b,c,d,material in ((.02,.224,.224,.02,'foam'),(.224,w,W,.224,'hull')):
                g.face([door(s*a,h,.036),door(s*b,h,.036),door(s*c,H,.036),door(s*d,H,.036)],
                       material,(0,1,-1))
            g.line(door(s*w,h,.069),door(s*W,H,.069),.043,'steel')
            web(g,door(0,h,.046),door(s*w,h,.046),.042,.059,'steel')
        for h in (.28,1.41,2.64,3.85):
            x=s*(2.18-.21*h)
            g.box(x,7.59+h,door(x,h)[2]-.107,.143,.163,.144,'light')
        g.box(s*1.116,12.00,-70.86,.236,.149,.22,'light')
        g.cyl((s*1.116,12.084,-70.95),(s*1.116,12.084,-71.023),.067,'glass',10)
    g.line(door(0,.05,.069),door(0,4.24,.069),.043,'steel')
    # Segmented skylight follows the shallow pitch of the crown.
    a,b = g.V((0,12.084,-70.12)),g.V((0,12.302,-63.65))
    web(g,a,b,.122,1.38,'steel')
    for s in (-1,1):
        v=g.V((s*.661,.078,0))
        web(g,a+v,b+v,.111,.063,'light')
    for t in np.linspace(.015,.985,31):
        p=a*(1-t)+b*t
        g.box(0,p[1]+.045,p[2],1.27,.064,.125,'plate')
    for s in (-1,1):
        # Paired stanchion pedestals retain the original animated bases.
        x = s*5.36
        g.polybox(x,7.37,-63.38,2.48,2.02,2.73,'hull',2.24,2.55)
        g.polybox(x,9.39,-63.38,2.39,.13,2.70,'steel')
        g.polybox(x,7.38,-63.38,2.527,.14,2.767,'pipe')
        g.box(x,7.57,-64.746,.889,1.52,.163,'steel')
        g.box(x,7.63,-64.847,.78,1.397,.084,'plate')
        g.box(x,8.62,-64.90,.43,.251,.04,'glass')
        g.box(x+s*.194,8.23,-64.918,.223,.043,.071,'light')
        # Upper walkway around the house. Leave the ladder opening clear.
        for start,end in ((-61.85,-56.05),(-55.17,-53.34)):
            g.rail((s*5.49,9.914,start),(s*5.49,9.914,end))
            g.box(s*5.49,9.93,(start+end)/2,.115,.119,end-start,'steel')
        g.ladder(s*5.689,7.378,-55.61,3.075,s)
        for h in (7.68,8.83,9.87):
            for dz in (-.24,.24):
                g.box(s*5.593,h,-55.61+dz,.26,.067,.067,'plate')
        for dz in (-.24,.24):
            g.line((s*5.69,10.43,-55.61+dz),(s*5.50,10.43,-55.61+dz),.035,'light')
        for z in (-61.06,-59.90,-58.72,-57.55,-54.23):
            g.box(s*5.515,7.625,z,.09,1.74,1.002,'steel')
            g.box(s*5.564,7.675,z,.067,1.639,.92,'plate')
            g.box(s*5.610,8.464,z+.17,.061,.061,.291,'light')
            g.box(s*5.603,8.777,z,.033,.195,.298,'red')
            for h in (7.917,8.933):
                g.box(s*5.60,h,z-.426,.066,.215,.079,'hull')
            g.cyl((s*5.434,9.501,z),(s*5.54,9.501,z),.141,'light',10)
            g.cyl((s*5.54,9.501,z),(s*5.551,9.501,z),.098,'glass',10)
        # Recessed vents on the sloping upper walls.
        def wall(h,z,d):
            return (s*(4.05-(h-9.925)/2.465+d),h,z)
        for z in (-59.6,-57.96,-56.32,-54.68):
            g.face([wall(h,z+dz,.024) for h,dz in ((10.39,-.636),(10.39,.636),
                                                   (11.64,.636),(11.64,-.636))],'steel',(s,.3,0))
            for h in np.linspace(10.47,11.56,6):
                web(g,wall(h,z-.64,.042),wall(h,z+.64,.042),.073,.089,'hull')
        # Service doors, life rings, equipment chests and bulwark plates.
        g.box(s*4.12,8.08,-51.03,.55,.932,.18,'steel')
        g.life_ring(s*4.12,8.54,-50.90,(0,0,-1))
        for z in (-65.15,-61.9,-58.72):
            g.polybox(s*8.01,7.365,z,.52,.45,.84,'plate')
            g.box(s*8.01,7.812,z,.573,.056,.865,'light')
            g.box(s*8.30,7.69,z,.063,.133,.067,'steel')
        for z in (-61.82,-60.44,-59.06):
            g.box(s*10.584,5.36,z,.259,1.33,1.31,'hull')
            for y in (5.5,6.51):
                g.box(s*10.72,y,z,.038,.071,1.15,'steel')
        drum(g,s*7.40,7.373,-66.99,s)
        # Flanged vents on the forward face of the deckhouse.
        for u in (.66,1.76,2.86):
            x = s*u
            g.box(x,8.171,-51.03,.944,1.182,.126,'steel')
            for h in np.linspace(8.265,9.28,7):
                g.box(x,h,-50.961,.891,.065,.114,'plate')
            g.box(x,9.341,-50.947,1,.083,.231,'hull')
        # Bundled hose and stays on each side of the telescoping cover.
        def bracket(v):
            p,q=rings[v][1],rings[v][2]
            return g.V((s*abs(p[0]*.15+q[0]*.85),p[1]*.15+q[1]*.85,p[2]*.15+q[2]*.85))
        ends=[]
        for v in range(5):
            origin = bracket(v)
            end = origin+g.V((s*.213,0,0))
            g.line(origin,end,.064,'light')
            ends.append(end)
        for a,b in zip(ends,ends[1:]):
            g.line(a,b,.055,'steel')
        g.line(ends[0],rings[0][1],.047,'hull')
        anchor=(s*3.06,9.075,-67.218)
        g.box(s*3.008,8.88,-67.218,.497,.412,.439,'hull')
        g.cyl(anchor,(s*3.35,9.075,-67.218),.138,'light',10)
        g.line((s*3.345,9.075,-67.218),(s*3.024,12.235,-62.608),.072,'steel')
        web(g,(s*3.024,12.235,-62.608),(s*2.173,12.157,-62.608),.134,.256,'hull')
    lookout(g)


def lookout(g):
    # Offset flight-deck watch cabin, with angled panes on its clipped corners.
    cx,cz = -3.659,-75.095
    def octagon(y,w):
        return [(cx+w*cos(i*pi/4),y,cz+w*sin(i*pi/4)) for i in range(8)]
    g.bridge([octagon(5.41,1.163),octagon(7.485,1.164)],'hull')
    g.bridge([octagon(7.485,1.185),octagon(7.626,1.185)],'edge')
    g.bridge([octagon(7.626,1.164),octagon(8.296,.884)],'plate')
    g.bridge([octagon(8.296,.949),octagon(8.39,.842)],'hull')
    for i in range(2,7):
        def pane(t,f):
            a,b = octagon(7.626+t*.67,1.184-t*.28)[i:i+2]
            return g.V(a)*(1-f) + g.V(b)*f
        g.face([pane(t,f) for t,f in ((.19,.11),(.19,.89),(.83,.89),(.83,.11))],
               'glass',(cos((i+.5)*pi/4),.3,sin((i+.5)*pi/4)))
    g.box(3.017,7.632,-75.60,.55,.734,1.027,'plate')
    g.box(3.017,8.36,-75.60,.61,.109,1.088,'light')
    for h in (7.86,7.98,8.10,8.22):
        g.box(3.293,h,-75.60,.051,.041,.86,'steel')


def tender(g, s):
    x,z = s*8.92,-18.60
    # Plumb transom, flared bow, rolled gunwale and two different canvas covers.
    # Each row gives the station, half-beam, gunwale and keel heights.
    rows = [(-5.32,.81,10.08,9.12),(-4.83,1.034,10.065,8.993),
            (-4.2,1.151,10.03,8.92),(-3.04,1.253,10.01,8.867),
            (-2.46,1.287,10.002,8.83),(-1.83,1.31,9.992,8.826),
            (-1.0,1.338,9.992,8.826),(-.58,1.341,9.999,8.826),
            (.68,1.324,10.03,8.849),(1.72,1.283,10.087,8.874),
            (2.31,1.204,10.129,8.923),(2.81,1.073,10.182,8.972),
            (3.17,.958,10.225,9.023),(3.96,.707,10.327,9.14),
            (4.72,.349,10.455,9.365),(5.265,.042,10.573,9.742)]
    cabin = [.18,.212,.244,.24,.264,.255,.389,.94,1.06,1.008,.913,.45,.28,.213,.174,.132]
    def profile(i, sign):
        dz,w,y,h = rows[i]
        t = cabin[i] if s>0 else (.225+.025*cos(i*pi))
        return [g.V((x+sign*dx,yy,z+dz)) for dx,yy in
               ((0,h),(.54*w,h+.097),(.805*w,h+.323),(.88*w,y-.586),
                (w,y-.094),(w+.018,y),(w*.908,y+.057),(w*.65,y+t*.854),(0,y+t))]
    for side in (-1,1):
        for i in range(len(rows)-1):
            a,b = profile(i,side), profile(i+1,side)
            for k,material in enumerate(('lower','lower','lower','light','edge','body','foam','foam')):
                g.face([a[k],a[k+1],b[k+1],b[k]],material,(side,1 if k>=5 else -.15,0))
            if s>0 and i in (7,8,9):
                # Sewn-in clear panels on the tall cover, recessed inside a binding.
                def patch(left,right,low,high,extra,mat):
                    def p(u,v):
                        p=a[6]+(a[7]-a[6])*v
                        q=b[6]+(b[7]-b[6])*v
                        return p+(q-p)*u+g.V((extra*side,extra*.5,0))
                    g.face([p(left,low),p(right,low),p(right,high),p(left,high)],mat,(side,.5,0))
                patch(.092,.908,.19,.852,.021,'light')
                patch(.14,.86,.242,.80,.034,'glass')
                patch(.14,.86,.742,.80,.039,'blue')
            # Light lashing over each canvas rib.
            if i in (2,4,6,8,10,12,13):
                for k in (3,5,6,7):
                    g.line(a[k],a[5 if k==3 else k+1],.018,'pipe' if k<5 else 'light')
        for i,axis in ((0,-1),(-1,1)):
            a=profile(i,side)
            middle = (a[0]+a[-1])*.5
            for j in range(len(a)-1):
                g.face((middle,a[j],a[j+1]),'lower' if j<3 else 'light' if j<5 else 'foam',(0,0,axis))
    # Cradles and support pads follow the local angle of the bilge.
    for i in (5,9):
        dz,w,y,h = rows[i]
        g.box(x,7.355,z+dz,2.382,.152,.478,'steel')
        g.box(x,7.50,z+dz,2.135,h-7.5+.045,.18,'hull')
        for side in (-1,1):
            p = profile(i,side)
            web(g,p[1],p[2],.109,.26,'steel')
            web(g,(x+side*.405,8.025,z+dz),p[2],.198,.161,'plate')
            g.box(x+.917*side,7.483,z+dz,.126,h-7.484+.208,.246,'plate')
    for i in (3,12):
        dz,w,y,h = rows[i]
        lift_y = profile(i,1)[-1][1]
        q = z+dz
        def at(offset,heave):
            return (x+s*offset,heave,q)
        foot = x-s*2.15
        spindle(g,foot,7.372,q,[(0,.39,None),(.132,.39,'plate'),(.201,.308,'steel'),(.556,.249,'hull')],12)
        path=[(-2.15,7.88),(-2.092,10.61),(-1.98,11.067),(-1.756,11.411),
              (-1.414,11.642),(-.951,11.738),(-.011,11.768)]
        for a,b in zip(path,path[1:]):
            web(g,at(*a),at(*b),.196,.188,'hull')
        web(g,at(-2.010,10.776),at(-.785,11.738),.095,.108,'plate')
        for side in (-1,1):
            g.line(at(-2.143,8.994),(foot,7.42,q+side*.63),.064,'steel')
        for offset,yy,r in ((0,11.743,.158),(-.894,11.734,.095),(-2.091,9.418,.207)):
            px,py,pz = at(offset,yy)
            g.cyl((px,py,pz-.165),(px,py,pz+.165),r,'steel',12)
            g.cyl((px,py,pz-.178),(px,py,pz+.178),r*.56,'light',10)
        g.line(at(-2.284,9.43),at(-2.21,11.117),.022,'black')
        g.line(at(-2.21,11.117),at(-1.676,11.841),.022,'black')
        g.line(at(-1.676,11.841),at(.018,11.882),.022,'black')
        for d in (-.059,.059):
            g.line(at(d,11.66),at(d,lift_y+.217),.019,'steel')
        g.cyl(at(0,lift_y+.033),at(0,lift_y+.305),.089,'steel',8)
        g.cyl(at(0,lift_y-.081),at(0,lift_y+.074),.124,'pipe',10)
        for side in (-1,1):
            g.line(at(0,lift_y+.23),profile(i,side)[5],.022,'pipe')
    for z in (-26.18,-11.698):
        liferaft(g,9.62*s,z)


def liferaft(g,x,z):
    """Sealed life raft in a two-strap deck cradle."""
    for dz in (-.475,.475):
        g.box(x,7.38,z+dz,.863,.128,.203,'steel')
        g.polybox(x,7.496,z+dz,.583,.222,.145,'hull',.761,.143)
    along = lambda u:(x,7.952,z+u)
    g.cyl(along(-.839),along(.839),.329,'body',16)
    for s in (-1,1):
        g.cyl(along(s*.839),along(s*.929),.329,'light',16,.284)
        g.cyl(along(s*.929),along(s*.975),.284,'body',16,.228)
        g.cyl(along(s*.447),along(s*.504),.352,'steel',16)
    g.cyl(along(-.031),along(.031),.341,'light',16)
    g.box(x,8.263,z+.213,.222,.035,.281,'red')
