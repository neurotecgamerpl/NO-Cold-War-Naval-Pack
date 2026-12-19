"""Fixed detail on the bridge, twin stack casings, hangar and open masts of DDG-993.

All stations share the original Kidd artwork datum. Small facade reliefs have
open backs on the supporting skin. Machinery, galleries and glazing stay
batched by compartment. No geometry in this module follows a weapon pivot.
"""

from math import cos, sin, tau

import numpy as np


def side_panel(g, sign, x, y, z, width, height, paint, top_shift=0, corner=0):
    """Flush relief on a side wall. Width runs fore and aft."""
    w, h = width / 2, height / 2
    k = min(corner, w / 2, h / 2)
    if k:
        outline = [(-w + k, -h), (-w, -h + k), (-w, h - k), (-w + k, h),
                   (w - k, h), (w, h - k), (w, -h + k), (w - k, -h)]
    else:
        outline = [(-w, -h), (-w, h), (w, h), (w, -h)]
    g.face([(sign * (x + (v + h) * top_shift / height), y + v, z + u)
            for u, v in outline], paint, normal=(sign, 0, 0))


def pipe(g, points, radius, paint='steel', segments=5):
    for a, b in zip(points, points[1:]):
        g.rod(a, b, radius, paint, segments, caps=False)


def lattice_ladder(g, start, end, width, width_axis, count, colour='steel'):
    """An exterior ladder and a pair of curved-over handholds on its landing."""
    a, b = np.asarray(start), np.asarray(end)
    across = np.asarray(width_axis) * width / 2
    for s in (-1, 1):
        g.rod(a + s*across, b + s*across + (0, .35, 0), .043, colour, 5)
    for t in (np.arange(count) + .5) / count:
        centre = a + t * (b-a)
        g.rod(centre-across, centre+across, .032, 'light', 5, caps=False)


def instrument(g, sign, x, y, z):
    """Raised pelorus on a small bridge-wing console, facing outboard."""
    g.block((x, y+.10, z), (.48, .17, .53), 'steel', .05, 'haze')
    g.rod((x, y+.16, z), (x, y+.76, z), .13, 'haze', 8, .10)
    g.rod((x, y+.71, z), (x, y+.83, z), .21, 'rail', 10)
    g.rod((x, y+.82, z), (x, y+.91, z), .24, 'haze', 10, .20)
    g.beam((x-.17*sign,y+.92,z), (x+.26*sign,y+.97,z), .10,.11,'steel')
    g.box((x+.17*sign,y+.98,z),(.11,.11,.09),'charcoal')


def front_bridge(g):
    g.group('Kidd topsides Bridge and wings')
    # A raked windshield with individual mullions and corner return panes. Each
    # window is slightly proud of the frames already on the wheelhouse front.
    for i in range(-4, 5):
        x = i*.82
        low = 14.76
        high = 15.47
        lz,hz = 33.65,33.85
        edge=[(x-.374,low,lz),(x+.374,low,lz),(x+.374,high,hz),(x-.374,high,hz)]
        g.face(edge,'rail',normal=(0,-.2,1))
        pane=[(x-.318,low+.058,lz+.022),(x+.318,low+.058,lz+.022),
              (x+.318,high-.054,hz-.005),(x-.318,high-.054,hz-.005)]
        g.face(pane,'glass',normal=(0,-.2,1))
        # One cool tone along the upper third lets the front glazing read at
        # broadside-three-quarter distances without turning it into mirrors.
        g.face([(x-.31,high-.13,hz-.027),(x+.31,high-.15,hz-.032),
                (x+.31,high-.055,hz-.003),(x-.31,high-.055,hz-.003)],
               '#385157',normal=(0,-.2,1))
    g.box((0,15.56,33.77),(7.94,.13,.36),'haze')
    g.box((0,14.73,33.65),(7.96,.11,.24),'light')
    for s in (-1,1):
        # The return faces wrap around the chamfer in plan.
        for j in range(2):
            mid=np.array([s*(4.08+.43*j),15.10,33.52-.38*j])
            t=np.array([s*.72,0,-.65]);n=np.array([s*.65,0,.72])
            for w,h,off,c in [(.29,.397,.0,'steel'),(.248,.324,.016,'glass')]:
                corners=[mid+t*(w*u)+np.array([0,h*v,0])+n*(off+.10*v)
                         for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
                g.face(corners,c,normal=n)
        # Wing wind deflector and outer aisle. Leave the existing gallery rail,
        # navigation light and the little aft boarding opening intact.
        x0=s*6.10;x1=s*7.89
        g.face([(x0,13.33,32.13),(x1,13.33,31.72),
                (x1,14.28,31.87),(x0,14.28,32.28)],'haze',normal=(0,0,1),both=True)
        pipe(g,[(x0,14.32,32.27),(x1,14.32,31.86),
                (x1,14.32,30.42)],.056,'light')
        g.face([(x1,13.33,30.38),(x1,13.33,31.72),
                (x1,14.26,31.87),(x1,14.26,30.53)],'haze',normal=(s,0,0),both=True)
        instrument(g,s,s*7.12,13.35,30.44)
        # Individual sill returns and brow run under/over the upper side panes.
        g.box((s*6.12,15.62,26.35),(.34,.11,9.96),'haze')
        g.box((s*6.22,14.65,26.35),(.22,.10,9.91),'light')
        for z in (22.52,24.04,25.58,27.13,28.66,30.22):
            side_panel(g,s,6.214,15.30,z,1.005,.097,'#385157',top_shift=.007)
        # Access companionway up to each signal bridge from the exposed
        # foreward half of the 01 level. Rails and rungs stop at the walkway.
        x=s*6.76
        a=np.array([x,7.36,20.15]);b=np.array([x,13.32,23.20])
        for off in (-.40,.40):
            foot=a+(off,0,0);head=b+(off,0,0)
            g.beam(foot,head,.094,.142,'steel')
            pipe(g,[foot+(0,.72,0),head+(0,.87,0)],.034,'haze')
            for t in (.1,.53,.96):
                q=foot+(head-foot)*t
                pipe(g,[q,q+(0,.76,0)],.028,'steel')
        for t in (np.arange(15)+.5)/15:
            xx,yy,zz=a+(b-a)*t
            g.box((xx,yy,zz),(.77,.060,.24),'haze')
        # Components on the visible forward wall. Channels by the walkway
        # and large removable panels remain outside the raft locations.
        for z,w in ((24.45,1.85),(26.53,1.49),(29.27,2.52)):
            side_panel(g,s,6.23,9.88,z,w,1.44,'steel',corner=.12)
            side_panel(g,s,6.25,9.88,z,w-.088,1.36,'haze',corner=.09)
            for zz in [-.35,.35]:
                g.box((s*6.27,9.82,z+w*.33*zz/.35),(.07,.16,.12),'light')
        g.box((s*6.24,11.28,28.0),(.085,.10,9.50),'steel')
        pipe(g,[(s*6.29,11.38,23.6),(s*6.29,11.38,30.9),
                (s*6.29,11.56,31.25),(s*6.29,11.56,32.49)],.05,'light')
        # The deck below the prow of the bridge is open around the lower wall.
        g.box((s*3.86,9.52,33.91),(1.60,1.60,.135),'steel')
        g.box((s*3.86,9.52,33.99),(1.42,1.42,.045),'charcoal')
        for row in range(6):
            g.box((s*3.86,8.94+row*.226,34.04),(1.42,.07,.07),'haze')
        # Compact roof-speaker / megaphone and a locker against the center booth.
        g.block((s*2.39,16.58,27.30),(.63,.94,1.55),'steel',.07,'light')
        g.box((s*2.72,16.62,27.29),(.041,.72,1.31),'haze')
        pipe(g,[(s*2.27,16.13,28.93),(s*2.27,17.04,28.93)],.06,'steel')
        g.rod((s*2.27,17.05,28.93),(s*2.64,17.10,29.03),.06,'haze',8,.20)
        g.rod((s*2.63,17.10,29.03),(s*2.65,17.103,29.034),.17,'charcoal',8)


def exhaust_detail(g, sign, x, z):
    g.group('Kidd topsides Uptake galleries '+('forward' if sign>0 else 'aft'))
    # Fixed casing end: splice flange, deep recessed screen and three slanted
    # intake baffles. Rectangular side openings already exist on both casings.
    for end in (-1,1):
        zz=z+4.13*end
        g.box((x,18.48,zz),(3.86,1.91,.105),'steel')
        g.box((x,18.48,zz+.066*end),(3.61,1.69,.035),'charcoal')
        for k in range(5):
            g.box((x,17.83+k*.328,zz+.10*end),(3.56,.075,.092),'haze')
        g.box((x,18.48,zz+.125*end),(.085,1.66,.08),'light')
        g.box((x,19.65,zz),(4.34,.09,.16),'light')
    # Maintenance ladder, small landing and flanged external service pipe.
    wall=x-sign*2.81
    zlad=z-2.84
    lattice_ladder(g,(wall-sign*.14,16.08,zlad),(wall-sign*.14,20.20,zlad),
                   .47,(0,0,1),13)
    for h in (16.52,18.22,19.76):
        for d in (-.20,.20):
            pipe(g,[(wall+sign*.06,h,zlad+d),(wall-sign*.15,h,zlad+d)],.043)
    pipe(g,[(wall-sign*.32,16.15,z+.68),(wall-sign*.32,18.66,z+.68),
            (wall-sign*.32,18.95,z+1.12),(wall-sign*.32,19.84,z+1.12)],.087,'haze')
    for yy,zz in ((17.15,.68),(18.39,.68),(19.53,1.12)):
        g.rod((wall-sign*.32,yy-.045,z+zz),(wall-sign*.32,yy+.045,z+zz),.123,'light',8)
    # Six short uptakes in three staggered pairs. Their broad dark rims and
    # visible wells give each casing the clustered silhouette in the reference.
    for fore, spread in ((2.67,1.10),(.72,1.67),(-1.22,1.10)):
        for side in (-1,1):
            cx=x+side*spread
            cz=z+fore*sign
            y0,lip=20.18,22.09
            for y1,y2,r1,r2,paint in (
                (y0,20.36,.87,.82,'steel'),
                (20.36,20.67,.81,.76,'rail'),
                (20.67,21.65,.76,.76,'charcoal'),
                (21.65,21.75,.79,.79,'rail'),
                (21.75,21.96,.76,.78,'#292d2e'),
                (21.96,lip,.84,.83,'charcoal')
            ):
                g.rod((cx,y1,cz),(cx,y2,cz),r1,paint,14,r2,caps=False)
            angles=tau*np.arange(14)/14
            outer=np.array([(cx+.83*cos(a),lip,cz+.83*sin(a)) for a in angles])
            inner=np.array([(cx+.66*cos(a),lip,cz+.66*sin(a)) for a in angles])
            lower=inner-(0,.46,0)
            for i in range(len(outer)):
                g.face([outer[i-1],inner[i-1],inner[i],outer[i]],'rail',normal=(0,1,0))
                g.face([inner[i-1],lower[i-1],lower[i],inner[i]],'black',
                       normal=(cx-inner[i,0],0,cz-inner[i,2]))
            g.face(lower,'black',normal=(0,1,0))
    cx=x+sign*1.10;cz=z-sign*2.50
    for y1,y2,r,c in ((20.19,21.63,.32,'rail'),(21.63,21.96,.30,'charcoal'),
                      (21.96,22.06,.35,'steel')):
        g.rod((cx,y1,cz),(cx,y2,cz),r,c,10)
    g.rod((cx,22.057,cz),(cx,22.065,cz),.28,'black',10)


def hangar(g):
    g.group('Kidd topsides Hangar access')
    # A dark frame surrounding both independently moving-looking shutters and
    # their top runners. Keep the centre line of the landing area clear.
    for x in (-1.99,1.75,5.48):
        g.box((x,12.76,-29.79),(.129,5.21,.19),'steel')
        g.box((x+.055,12.71,-29.90),(.045,5.13,.061),'light')
    g.box((1.74,15.58,-29.80),(7.86,.31,.36),'haze')
    for x in (-1.22,1.75,4.76):
        g.box((x,15.37,-29.89),(.40,.16,.17),'rail')
        g.box((x,15.355,-29.99),(.28,.076,.04),'cream')
    # The hangar's port corner carries a landing control lookout, projecting
    # only a little beyond the rear wall. Local walkway wraps its window bank.
    x,z=-4.85,-29.77
    g.block((x,13.45,z),(3.46,2.55,1.08),'haze',.26,'steel',.1)
    g.block((x,14.07,z-.40),(3.36,.97,.45),'steel',.16,'haze',.04)
    for j in range(3):
        gx=x+.96*(j-1)
        g.box((gx,14.11,z-.641),(.83,.63,.036),'glass')
        g.box((gx,14.32,z-.663),(.80,.11,.018),'#385157')
    g.block((x,14.72,z-.12),(3.61,.14,1.22),'haze',.18,'light')
    g.block((x,12.18,z-.29),(3.89,.16,1.58),'steel',.18,'deck')
    g.rail([(x-1.75,12.25,z+.10),(x-1.75,12.25,z-.98),
            (x+1.64,12.25,z-.98)],height=.76,spacing=1.38,r=.025)
    for xx in (x-1.2,x+1.26):
        g.beam((xx,11.35,-29.57),(xx,12.10,z-.90),.092,.105,'steel')
    for s in (-1,1):
        # Panel joints, cable conduit, two intake banks and paired escape covers
        # on the vertical hangar sides. Nothing extends outside maximum beam.
        for z0 in (-27.62,-24.40,-20.56,-16.83):
            side_panel(g,s,7.837,10.45,z0,.055,5.80,'steel')
        side_panel(g,s,7.839,11.62,-22.30,13.84,.086,'steel')
        side_panel(g,s,7.842,15.62,-22.30,13.80,.110,'light')
        for zz in (-26.34,-18.54):
            side_panel(g,s,7.851,13.56,zz,2.43,1.47,'steel',corner=.07)
            side_panel(g,s,7.865,13.56,zz,2.25,1.32,'rail',corner=.03)
            for k in range(6):
                side_panel(g,s,7.88,13.05+k*.207,zz,2.12,.062,'haze')
        for zz in (-27.72,-16.72):
            side_panel(g,s,7.85,9.34,zz,1.01,1.20,'steel',corner=.14)
            side_panel(g,s,7.868,9.34,zz,.87,1.06,'haze',corner=.12)
            for offset in (-.30,.30):
                g.box((s*7.898,9.32,zz+offset),(.075,.15,.087),'light')
        pipe(g,[(s*7.90,14.89,-28.43),(s*7.90,14.89,-24.5),
                (s*7.90,15.15,-24.14),(s*7.90,15.15,-18.5),
                (s*7.90,15.42,-18.11),(s*7.90,15.42,-15.58)],.054,'haze')
        for zz,yy in ((-27.8,14.89),(-25.5,14.89),(-23.1,15.15),(-20.2,15.15),(-16.1,15.42)):
            g.box((s*7.909,yy,zz),(.129,.13,.065),'steel')
        # Compact external exhaust grilles on the narrower boat-bay structure.
        for zz in (-11.6,-7.55):
            side_panel(g,s,3.396,14.41,zz,2.40,.94,'steel',corner=.074)
            for k in range(5):
                side_panel(g,s,3.41,14.06+k*.166,zz,2.20,.093,'charcoal')
    # Prism-shaped skylights along the after roof to either side of the stacks.
    for xx,zz in ((1.85,-24.18),(2.15,-19.67),(2.15,-16.85)):
        g.block((xx,16.25,zz),(1.65,.42,1.11),'steel',.102,'light',.06)
        g.block((xx,16.52,zz),(1.44,.15,.88),'glass',.085,'glass',.04)
        for dx in (-.47,0,.47):
            g.box((xx+dx,16.61,zz),(.049,.031,.87),'light')


def mast_furniture(g):
    for label,z,y,w,l in [('Fore',26.97,29.03,4.09,8.71),('Main',-4.32,26.19,4.12,6.49)]:
        g.group('Kidd topsides '+label+' mast platforms')
        # Gallery around the fixed rim with short gaps for access and the
        # antenna bearings. The after edge of the search array stays open.
        for s in (-1,1):
            x=s*(w/2-.23)
            start=z-l/2+.63
            end=z+l/2-(1.96 if label=='Main' else .80)
            g.rail([(x,y,start),(x,y,end)],height=.76,spacing=1.35,r=.026)
            for zz in (start+.41,(start+end)/2,end-.4):
                g.beam((s*(abs(x)-.54),y-.64,zz),(x,y-.08,zz),.092,.10,'steel')
            g.box((s*(w*.5-.19),y-.175,(start+end)*.5),(.16,.23,end-start+.21),'haze')
        # Mast climber and parallel cable run. The rack sizes vary along height
        # and short service landings follow the silhouette of the tapering legs.
        if label=='Fore':
            levels=[(18.64,24.55,1.77),(23.16,25.12,1.27),
                    (28.93,25.74,.94),(34.58,24.45,.42)]
            yard_z,yard_y,half=24.70,34.75,5.60
        else:
            levels=[(16.16,-7.28,2.07),(21.12,-7.03,1.51),
                    (26.11,-6.84,1.00),(34.64,-6.73,.40)]
            yard_z,yard_y,half=-6.72,34.78,6.67
        for idx,((a,za,xa),(b,zb,xb)) in enumerate(zip(levels,levels[1:])):
            lattice_ladder(g,(-xa,a,za),(-xb,b,zb),.43,(0,0,1),max(7,round((b-a)/.33)))
            pipe(g,[(xa+.1,a,za),(xb+.1,b,zb)],.071,'rail')
            if idx<2:
                g.block((-xb-.04,b-.08,zb),(.77,.13,1.08),'steel',.08,'deck')
        # Thin yard rails, short lookout perches, and insulators. Avoid the
        # operating envelope of the horizontal scanner on the forward mast.
        for s in (-1,1):
            g.rail([(s*.80,yard_y+.11,yard_z+.09),(s*(half-.30),yard_y+.11,yard_z+.09)],
                   height=.57,spacing=1.3,r=.024)
            for t in (.49,.77):
                xx=s*half*t
                g.rod((xx,yard_y+.11,yard_z),(xx,yard_y+.30,yard_z),.112,'steel',8,.082)
                g.rod((xx,yard_y+.29,yard_z),(xx,yard_y+1.01,yard_z),.037,'silver',5,.02)
                for h in (.41,.51):
                    g.rod((xx,yard_y+h,yard_z),(xx,yard_y+h+.052,yard_z),.082,'cream',6)
        g.block((.48,y+.38,z-1.76),(.69,.75,.9),'steel',.075,'light')
        g.box((.84,y+.4,z-1.76),(.034,.49,.68),'haze')


def foremast_radome(g):
    g.group('Kidd topsides Fore mast platforms')
    # The forward-facing gallery on the foremast is below the broad yard.
    # It rests on two braced cantilevers, which leave daylight beneath it.
    def gallery(y):
        return [(x,y,z) for x,z in [(-1.37,24.66),(-1.98,27.50),(-1.98,32.42),
                                     (-1.38,33.43),(-.83,33.72),(.83,33.72),
                                     (1.38,33.43),(1.98,32.42),(1.98,27.50),(1.37,24.66)]]
    g.loft(gallery(24.18),gallery(24.45),'steel','deck')
    for s in (-1,1):
        rear=(s*1.24,21.02,26.80)
        for t in ((s*1.63,24.22,29.52),(s*1.45,24.22,32.88)):
            g.beam(rear,t,.14,.18,'steel')
        g.beam((s*1.25,22.37,28.96),(s*1.72,24.23,31.43),.10,.13,'haze')
        g.rail([(s*1.83,24.46,27.61),(s*1.83,24.46,32.27),
                (s*1.19,24.46,33.41)],height=.80,spacing=1.30,r=.031)
    g.rail([(-1.19,24.46,33.41),(0,24.46,33.63),(1.19,24.46,33.41)],
           height=.8,spacing=1.30,r=.031)
    cx,cz=0,31.57
    for y1,y2,r1,r2,c in ((24.44,24.53,1.41,1.41,'steel'),(24.53,24.82,1.27,1.31,'haze'),
                          (24.82,25.08,1.31,1.49,'light'),(25.08,25.17,1.50,1.50,'rail')):
        g.rod((cx,y1,cz),(cx,y2,cz),r1,c,16,r2)
    # Segmented GRP dome. Tiny recessed strips along alternate meridians pick
    # up the panel breaks without turning the radome into a solid white ball.
    rings=((25.14,1.49),(25.57,1.47),(25.96,1.36),(26.33,1.12),
           (26.58,.85),(26.77,.48),(26.84,.09))
    n=16
    for j in range(len(rings)-1):
        ya,ra=rings[j];yb,rb=rings[j+1]
        for k in range(n):
            angle=tau*k/n;other=tau*(k+1)/n
            def tile(a,r,y):return (cx+r*cos(a),y,cz+r*sin(a))
            gap=.009 if k%2==0 else .002
            quad=[tile(angle+gap,ra,ya),tile(other-.002,ra,ya),
                  tile(other-.002,rb,yb),tile(angle+gap,rb,yb)]
            normal=(cos(angle+.19), (ra-rb)/(yb-ya),sin(angle+.19))
            g.face(quad,'white' if (j+k)%7 else '#d3d8d1',normal=normal)
        g.rod((cx,ya,cz),(cx,yb,cz),ra-.016,'#a4afaf',16,rb-.016,caps=False)
    g.rod((0,26.83,cz),(0,26.85,cz),.1,'white',12)


def upper_crossyards(g):
    # The rectangular silhouettes above both masts are open-rail yards rather
    # than solid screens. Upper rails and lower trusses remain perforated.
    for label,z,y,half in (('Fore',24.70,34.75,5.60),('Main',-6.72,34.78,6.67)):
        g.group('Kidd topsides '+label+' mast platforms')
        for s in (-1,1):
            def at(x,h,d=0):return (s*x,y+h,z+d)
            g.beam(at(.65,-.13,-.25),at(half,-.13,-.25),.11,.20,'charcoal')
            g.beam(at(.65,-.13,.25),at(half,-.13,.25),.11,.20,'charcoal')
            rail=[at(.73,.09,-.26),at(half-.16,.09,-.26),at(half-.16,.09,.19)]
            g.rail(rail,height=.80,spacing=.93,r=.037,c='charcoal')
            # Open yard-arm triangular web measured in elevation from the
            # reference silhouette. The adjacent rotating antennas stay clear.
            dist=3.0 if label=='Fore' else 2.45
            pts=[at(x,-dist*(1-x/half),-.18) for x in np.linspace(.65,half,6)]
            pipe(g,pts,.097,'charcoal',5)
            for j,(a,b) in enumerate(zip(pts[:-1],pts[1:])):
                hi=(a[0],y-.15,z-.18)
                pipe(g,[a,hi,b],.043,'steel',5)
            g.rod(at(half-.32,.11),at(half-.32,3.54),.055,'charcoal',6,.018)


def build(g):
    front_bridge(g)
    exhaust_detail(g,1,3.36,12.89)
    exhaust_detail(g,-1,-3.83,-19.69)
    hangar(g)
    mast_furniture(g)
    foremast_radome(g)
    upper_crossyards(g)
