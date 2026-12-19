"""Atlant deckhouses. Static art stays on the original damage groups.
All dimensions are in the ship's local space. The rotating children are separate.
"""
from math import ceil
import numpy as np


def build(g):
    V, up = g.V, g.V((0, 1, 0))
    line, box, cyl, poly, slab = g.line, g.box, g.cyl, g.polybox, g.slab_between

    def replace(name):
        g.group(name)
        g.nodes[name][1].clear()

    def edge(path, height=.86, shield=False, end_posts=True):
        """Fold the coaming around each corner, with one stanchion per joint."""
        path = [V(p) for p in path]
        for a,b in zip(path, path[1:]):
            length = np.linalg.norm(b-a)
            n = g.unit(np.cross(b-a, up))
            if shield:
                slab([a,b,b+up*height,a+up*height], n*.077, 'plate')
                line(a+up*height, b+up*height, .054, 'light')
                line(a+up*.08, b+up*.08, .045, 'steel')
            else:
                for h in (.48,1):
                    line(a+up*height*h, b+up*height*h, .028, 'light')
            count = ceil(length/1.94)
            for i in range(int(not end_posts and a is path[0]), count):
                p = a+(b-a)*i/count
                line(p-up*.025,p+up*height,.037,'light')
        if end_posts:
            line(path[-1]-up*.025, path[-1]+up*height,.037,'light')

    def ladder(a,b,w=.52):
        a,b = V(a),V(b)
        for dz in (-w/2,w/2):
            line(a+[0,0,dz],b+[0,0,dz],.042,'hull')
        for t in np.arange(.15,b[1]-a[1],.32):
            p = a + (b-a)*t/(b[1]-a[1])
            line(p-[0,0,w/2],p+[0,0,w/2],.03,'light')

    def door(s,x,y,z):
        box(s*(x+.021),y,z,.083,1.87,.90,'steel')
        box(s*(x+.074),y+.05,z,.061,1.77,.795,'plate')
        box(s*(x+.103),y+1.12,z,.051,.37,.45,'glass')
        box(s*(x+.13),y+.83,z+.19,.088,.058,.24,'light')
        for h in (.24,1.47):
            box(s*(x+.107),y+h,z-.40,.049,.12,.19,'light')

    def glazing(a,b,count,out):
        """Oriented, raised mullions, recess, drip strip and brow follow the facet."""
        a,b = V(a),V(b)
        tangent = g.unit(b-a)
        n = g.unit(np.cross(b-a,up))
        if np.dot(n,out)<0:
            n = -n
        pitch = np.linalg.norm(b-a)/count
        def strip(p,q,y,h,depth,mat,offset=-.01):
            r,t = p+up*y+n*offset,q+up*y+n*offset
            slab([r,t,t+up*h,r+up*h],n*depth,mat)
        strip(a,b,-.06,.051,.16,'light')
        strip(a,b,.715,.092,.225,'hull')
        for j in range(count):
            center = a+tangent*(j+.5)*pitch
            l,r = center-tangent*(pitch*.405),center+tangent*(pitch*.405)
            strip(l,r,.028,.612,.070,'hull')
            strip(l+tangent*.046,r-tangent*.046,.068,.532,.04,'black',.036)
            strip(l+tangent*.083,r-tangent*.083,.108,.45,.028,'glass',.058)
            if j%2==1:
                line(l+up*.11+n*.09,center+up*.51+n*.09,.018,'steel')

    replace('Bridge')
    # Lower island, recessed wheelhouse, overhanging bridge wings and roof.
    base = [(9.1,3.55),(12.7,4.95),(29.2,4.95),(32.4,4.27),(33.85,3.2)]
    g.footprint(7.38,8.05,base,'hull')
    g.footprint(15.43,.13,[(z,w+.10) for z,w in base],'deck')
    g.footprint(15.56,2.69,[(12.6,4.94),(29.0,4.96),(31.56,3.09)],'plate')
    wing = [(12.58,4.7),(13.7,6.14),(16.0,7.40),(19.0,6.20),(22.7,5.62),
            (25.6,6.09),(26.42,6.09),(26.63,5.56),(29.65,5.56),(32.42,3.13)]
    g.footprint(18.25,.25,wing,'hull')
    g.footprint(18.50,.09,wing,'deck')
    plan = [(12.6,4.45),(19.2,4.48),(24.65,4.34),(25.7,5.44),(29.56,5.46),(32.3,3.05)]
    g.footprint(18.59,2.13,plan,'plate')
    roof = [(12.51,4.55),(19.2,4.61),(24.63,4.49),(25.68,5.65),(29.67,5.67),(32.51,3.14)]
    g.footprint(20.72,.085,roof,'hull')
    g.footprint(20.805,.085,roof,'deck')
    glazing((-3.05,19.61,32.30),(3.05,19.61,32.30),7,(0,0,1))
    # Forward maintenance walk and lockers under the brow.
    edge([(s*x,15.55,z) for s in (-1,1) for x,z in
          (((4.88,29.24),(4.19,32.32),(3.16,33.73)) if s<0 else
           ((3.16,33.73),(4.19,32.32),(4.88,29.24)))],.93)
    box(0,15.70,31.59,1.08,1.95,.105,'hull')
    box(0,15.76,31.66,.936,1.83,.083,'plate')
    box(0,16.88,31.71,.49,.40,.05,'steel')
    box(.24,16.56,31.74,.19,.05,.083,'light')
    for x in (-.98,.98):
        slab([(x,17.35,31.53),(x,18.26,32.41),(x,18.26,31.53)],
             (.123,0,0),'hull')
    # Forward deckhouse. Flat continuous edge across the straight side panels.
    bow = [(34.15,3.65),(35.2,3.88),(54.6,3.88),(56.7,2.9),(57.65,1.15)]
    g.footprint(7.40,5.83,bow,'hull')
    g.footprint(13.23,.20,[(z,w+.06) for z,w in bow],'deck')
    for z,b,t in ((36.3,13.43,15.9),(25.39,20.89,23.41)):
        poly(0,b,z,2.58,t-b-.12,3.35,'plate',1.91,2.35)
        poly(0,t-.12,z,2.10,.12,2.48,'steel')
    for s in (-1,1):
        for x in (1.66,2.50):
            box(s*x,16.67,31.598,.65,.49,.107,'hull')
            box(s*x,16.72,31.66,.543,.39,.061,'glass')
            box(s*x,17.16,31.64,.72,.055,.20,'light')
        # A weatherproof cabinet aligned with the chamfered corner.
        center = V((s*4.025,16.03,30.28))
        along = g.unit(V((-s*1.87,0,2.56)))
        n = g.unit(V((s*2.56,0,1.87)))
        for w,h,dy,off,t,mat in ((1.38,1.41,0,-.025,.14,'hull'),
                                (1.26,1.29,.061,.092,.073,'plate'),
                                (1.56,.075,1.41,-.016,.276,'light')):
            p = center+n*off+dy*up
            L,R = p-w*.5*along,p+w*.5*along
            slab([L,R,R+h*up,L+h*up],n*t,mat)
        line(center+.081*up+.161*n,center+1.32*up+.161*n,.022,'steel')
        for k in (-1,1):
            p = center+.165*n+along*.117*k
            line(p+.55*up,p+.84*up,.039,'light')
        edge([(s*3.62,13.42,34.55),(s*3.78,13.42,35.28),(s*3.78,13.42,35.73)])
        edge([(s*3.78,13.42,36.69),(s*3.78,13.42,39.12)])
        # Access to the forward gallery and vented panels at the step.
        ladder((s*3.67,13.42,34.07),(s*3.67,15.59,34.07))
        for h in (13.48,14.48,15.50):
            box(s*3.39,h,33.90,.64,.06,.96,'hull')
        box(s*2.48,14.07,33.88,.96,1.12,.133,'plate')
        box(s*2.48,14.13,33.95,.86,1.02,.049,'hull')
        for h in (14.63,14.75,14.87):
            box(s*2.48,h,33.99,.60,.056,.043,'steel')
        for p,q in zip(plan[-3:],plan[-2:]):
            glazing((s*p[1],19.61,p[0]),(s*q[1],19.61,q[0]),4,(s,0,0))
        for j in range(9):
            zz = 14.2+1.63*j
            if j==5:
                continue
            box(s*4.974,16.61,zz,.113,.52,.76,'hull')
            box(s*5.03,16.66,zz,.054,.42,.64,'glass')
            box(s*5.014,17.13,zz,.18,.061,.83,'light')
        # Shaped bulwarks rather than railings suspended beyond the wing.
        edge([(s*(x-.066),18.56,z) for z,x in wing[:7]]+
             [(s*5.46,18.56,26.37)],.87,True)
        for z,x in ((14.5,6.46),(16.,7.14),(18.7,6.1),(22.1,5.59),(25.5,5.88)):
            slab([(s*4.91,17.29,z),(s*x,18.24,z),(s*4.91,18.31,z)],(0,0,.12),'hull')
        door(s,4.47,18.62,17.09)
        door(s,4.40,18.62,22.64)
        # Wing cabinets, safety lockers, lifebuoys and weather screens.
        for z in (14.33,19.85):
            box(s*4.68,18.59,z,.55,1.3,1.31,'hull')
            box(s*4.957,18.70,z,.073,1.12,1.17,'plate')
            for k in range(3):
                box(s*4.997,19.37+.119*k,z,.028,.052,.77,'steel')
        box(s*4.49,19.26,21.29,.17,.60,.61,'red')
        box(s*4.581,19.37,21.29,.025,.38,.106,'white')
        box(s*4.589,19.50,21.29,.024,.107,.38,'white')
        for x,y,z in ((5.03,17.26,22.72),(5.27,19.33,25.20)):
            box(s*(x-.14),y-.27,z,.27,.54,.24,'hull')
            g.life_ring(s*x,y,z,(s,0,0))
        # Roof wind screen and raised instruments.
        edge([(s*4.39,20.874,12.85),(s*4.39,20.874,19.12),
              (s*4.29,20.874,24.49),(s*5.43,20.874,25.81),
              (s*5.43,20.874,29.52),(s*3.00,20.874,32.29)],.24,True)
        for z in (27.4,30.33):
            poly(s*3.57,20.89,z,.65,.68,.73,'hull',.48,.57)
            cyl((s*3.57,21.57,z),(s*3.57,21.8,z),.14,'steel',8,.075)
            cyl((s*3.57,21.8,z),(s*3.57,23.91,z),.057,'plate',6,.024)
        poly(s*2.08,20.89,27.46,1.18,1.1,1.38,'plate',1.04,1.22)
        box(s*2.08,21.99,27.46,1.18,.076,1.37,'hull')
        cyl((s*2.08,20.89,29.82),(s*2.08,21.64,29.82),.19,'hull',8)
        cyl((s*2.08,21.6,29.82),(s*2.08,22.01,29.82),.28,'light',8,.253)
        for zz in (17.2,20.14,22.72,25.63,28.17):
            for y in (11.46,14.25):
                box(s*4.98,y-.24,zz,.086,.49,.47,'plate')
                box(s*5.024,y-.18,zz,.041,.37,.355,'black')
        for zz in (18.71,24.73,28.95):
            line((s*5.06,9.44,zz),(s*5.06,15.56,zz),.064,'pipe')
            for yy in (9.52,12.2,15.37):
                box(s*5.025,yy,zz,.234,.076,.19,'light')
        # High side gallery and paired domes, mounted on ribbed bases.
        for z in (14.2,16.75):
            line((s*4.68,13.43,z),(s*9.30,14.13,z),.19,'plate')
        poly(s*7.42,14.1,15.49,5.77,.25,2.99,'plate',bevel=.23)
        edge([(s*5.05,14.34,14.11),(s*9.83,14.34,14.11),
              (s*10.15,14.34,14.43),(s*10.15,14.34,16.54),
              (s*9.83,14.34,16.86),(s*5.05,14.34,16.86)],.62,True)
        door(s,4.95,14.35,15.52)
        x,z = s*8.88,15.50
        g.disk(x,14.35,z,1.025,.11,'hull')
        g.disk(x,14.46,z,.91,.74,'steel')
        g.disk(x,15.14,z,.956,.098,'light')
        g.round_course(x,15.23,z,[(h,r,r,0,0) for h,r in
                        ((0,.91),(.42,.97),(1.77,.96),(2.12,.88),
                         (2.43,.721),(2.69,.49),(2.85,.226),(2.89,.036))],'white',20)
        for zz in np.arange(37.52,55,2.57):
            box(s*3.9,11.0,zz,.065,.63,.64,'steel')
            box(s*3.93,11.65,zz,.142,.054,.72,'plate')
        for zz in (36.2,44.1,51.5):
            ladder((s*4.02,7.48,zz),(s*4.02,13.43,zz))
            for y in (7.59,10.33,13.21):
                box(s*3.95,y,zz,.20,.061,.61,'hull')
    edge([(-3,20.874,32.29),(3,20.874,32.29)],.24,True,end_posts=False)

    def tower(rows,bands):
        g.tower(rows)
        bottom,top = map(V,rows)
        def at(y):
            return bottom + (top-bottom)*((y-bottom[0])/(top[0]-bottom[0]))
        for yy in bands:
            y,z,w,d = at(yy)
            poly(0,y,z,w+.14,.071,d+.14,'hull',w+.12,d+.12,.16)
        return at

    replace('Fore mast')
    face = tower([(20.87,16.22,8.55,7.10),(31.85,15.08,2.95,3.15)],
                 (21.16,23.06,25.09,28.72,31.54))
    # Wrap-around service platforms with load-bearing knee braces.
    for y,w,z,d in ((23.08,4.83,18.05,2.09),(25.12,5.36,14.95,2.32),
                    (28.72,4.3,12.35,3.12),(31.82,1.54,12.12,9.05)):
        poly(0,y,z,2*w,.20,d,'hull')
        if y>31:
            continue
        a,b = z-d/2+.102,z+d/2-.102
        x = face(y)[2]/2
        for s in (-1,1):
            edge([(s*(x-.12),y+.19,a),(s*(w-.12),y+.19,a),
                  (s*(w-.12),y+.19,b),(s*(x-.12),y+.19,b)],.72,y<26)
            for zz in (a+.24,b-.24):
                line((s*(x-.43),y-.98,face(y)[1]),(s*(w-.27),y+.04,zz),.11,'hull')
            if y>28:
                line((s*(w-.32),y+.03,b),(s*1.72,y-1.83,14.37),.088,'light')
    poly(0,31.74,17.09,2.05,.20,2.62,'hull')
    cyl((0,31.81,9.27),(0,41.18,9.27),.16,'steel',10,.045)
    for s in (-1,1):
        # The sloping ladder follows the change of both width and depth.
        def step(y):
            return V((s*(face(y)[2]/2+.16),y,15.66))
        ladder(step(20.89),step(31.87))
        for y in (21.02,23.18,25.25,27.28,29.24,31.57):
            p = step(y)
            box(p[0]-.12*s,y,p[2],.36,.066,.60,'light')
        cyl((s*4.64,25.32,14.8),(s*4.64,26.39,14.8),.51,'foam',16,.42)
        cyl((s*4.64,25.32,14.8),(s*4.64,25.47,14.8),.543,'plate',16)
        # Trussed signal yards and their tie-downs. No pennants.
        root,tip = V((s*1.21,29.30,14.86)),V((s*6.18,29.30,10.1))
        line(root,tip,.11,'plate')
        line(root-[0,1.41,0],tip,.098,'hull')
        line((s*1.2,29.34,16.73),tip,.075,'hull')
        for j in range(5):
            p = root+(tip-root)*j/5
            q = root+(tip-root)*(j+1)/5
            r = p-up*(1.41*(1-j/5))
            line(p,r,.047,'plate')
            line(r,q,.043,'plate')
        line(tip,(s*5.87,19.65,-14.5),.03,'steel')
        for dx in (.18,.43,.68):
            line(tip-(tip-root)*dx/6.,(s*(5.68-dx),18.86,14.51),.019,'steel')
            box(s*(5.68-dx),18.59,14.51,.13,.31,.14,'steel')
        # Upper shelves line up with the three existing revolving objects.
        line((s*1.35,30.96,14.16),(s*4.05,30.78,11.49),.12,'hull')
        line((s*1.83,29.27,14.51),(s*4.05,30.78,11.49),.085,'plate')
        poly(s*4.05,30.68,11.49,1.19,.20,1.32,'hull')
        line((s*1.02,30.24,14.33),(s*1.19,31.86,8.17),.106,'plate')
        line((s*1.21,30.74,14.15),(s*1.21,31.86,11.33),.066,'plate')
        for j in range(5):
            t = j/5
            line((s*(1.19-.17*t),31.86-1.62*t,8.17+6.16*t),
                 (s*1.23,31.89,8.17+6.16*(t+.2)),.053,'hull')

    replace('Aft mast')
    g.footprint(7.4,2.91,[(-9.28,8.42),(-8.57,10.55),(-2.08,10.55),
                          (-.98,8.0),(5.36,7.4),(7.98,5.5)],'hull')
    poly(0,10.29,-3.95,12.5,3.48,10.65,'hull',11.70,10.15)
    poly(0,13.77,-3.95,11.84,.086,10.27,'deck')
    face = tower([(13.85,-6.12,9.12,6.20),(26.42,-7.38,1.66,1.83)],(14.03,18.24,22.58,26.19))
    for s in (-1,1):
        edge([(s*10.17,10.31,-6.27),(s*10.17,10.31,-4.47)])
        edge([(s*5.65,13.85,-8.29),(s*5.65,13.85,.45),(s*5.06,13.85,1.04),
              (s*.14,13.85,1.04)])
        for zz in (-7.15,-4.75,.65,4.55):
            cyl((s*7.22,10.31,zz),(s*7.22,10.45,zz),.62,'steel',12,.56)
            cyl((s*7.22,10.45,zz),(s*7.22,11.19,zz),.51,'hull',12)
            cyl((s*7.22,11.16,zz),(s*7.22,11.31,zz),.55,'light',12)
        for zz in (-7.22,-5.88,-4.54):
            def vent_face(y,dz):
                return V((s*(6.25-.4*(y-10.29)/3.48),y,zz+dz))
            slab([vent_face(11.71,-.51),vent_face(11.71,.51),
                  vent_face(12.81,.51),vent_face(12.81,-.51)],(s*.085,0,0),'steel')
            for h in np.linspace(11.84,12.76,5):
                box(vent_face(h,0)[0]+s*.08,h,zz,.134,.061,1.04,'plate')
        ladder((s*6.37,10.31,-2.61),(s*5.98,13.86,-2.61))
        for h in (10.49,11.92,13.67):
            box(s*(6.29-.11*(h-10.31)),h,-2.61,.26,.061,.65,'plate')
        poly(s*8.18,10.12,5.4,3.54,.20,2.76,'plate')
        for zz in (4.38,6.43):
            line((s*6.80,8.43,zz),(s*9.68,10.14,zz),.18,'hull')
            line((s*6.80,9.99,zz),(s*9.68,10.14,zz),.14,'plate')
        poly(s*8.72,10.32,5.4,2.32,2.94,2.47,'hull',1.78,2.05)
        # Louvres lie flush against the inclined wall, not in a vertical plane.
        for yy in (15.22,16.30,17.37):
            def wall(y,d):
                return V((s*face(y)[2]/2,y,-6.06+d))
            slab([wall(yy,-.57),wall(yy,.57),wall(yy+.46,.57),wall(yy+.46,-.57)],
                 (s*.082,0,0),'steel')
            for h in (.06,.19,.32,.45):
                p = wall(yy+h,0)
                box(p[0]+s*.08,p[1],p[2],.14,.043,1.22,'plate')
        def rung(y):
            return V((s*(face(y)[2]/2+.14),y,-7.65))
        ladder(rung(13.86),rung(26.29))
        for y in np.linspace(13.98,26.15,7):
            p = rung(y)
            box(p[0]-.12*s,y,p[2],.36,.066,.60,'light')
        # Service stairs to a landing joined to the aft face of the bridge.
        for zz in (2.15,4.31):
            poly(s*4.12,10.31,zz,1.68,2.52,1.79,'plate')
            box(s*4.973,10.61,zz,.07,1.96,1.38,'hull')
        poly(s*4.40,13.40,9.32,3.68,.19,2.10,'plate')
        for dz in (-.48,.48):
            line((s*2.88,11.86,9.66+dz),(s*5.99,13.42,9.66+dz),.12,'hull')
        a,b = V((s*5.62,10.32,3.44)),V((s*5.62,13.58,8.43))
        for dx in (-.41,.41):
            line(a+[dx,0,0],b+[dx,0,0],.088,'hull')
        for t in np.linspace(0,1,14):
            p = a+(b-a)*t
            box(p[0],p[1]-.062,p[2],.87,.071,.32,'plate')
        edge([a+[s*.41,0,0],b+[s*.41,0,0],(s*6.03,13.58,10.21),
              (s*3.93,13.58,10.21)])

    # This group also carries the tenders, added by atlant_stern after this pass.
    replace('Uptakes')
    casing = [(-31.33,4.3),(-30.8,5.45),(-11.1,5.48),(-10.0,4.35)]
    g.footprint(7.38,3.06,casing,'hull')
    g.footprint(10.44,.10,[(z,w+.048) for z,w in casing],'deck')
    def vent(s,x,y,z,w,h,rows):
        box(s*(x+.035),y,z,.097,h,w,'black')
        for k in range(rows):
            box(s*(x+.096),y+(k+.25)*h/rows,z,.108,h*.33/rows,w+.044,'pipe')
        for dz in (-w/2,w/2):
            box(s*(x+.073),y-.03,z+dz,.15,h+.08,.069,'light')

    for s in (-1,1):
        for x in (1.34,2.38,3.42):
            box(s*x,8.52,-31.36,.62,.55,.09,'steel')
            box(s*x,8.568,-31.405,.51,.461,.035,'glass')
        edge([(s*4.19,10.53,-31.21),(s*5.31,10.53,-30.65),
              (s*5.31,10.53,-25.65),(s*4.92,10.53,-25.65)])
        line((s*5.52,8.15,-30.68),(s*5.52,8.15,-24.60),.089,'plate')
        for z in (-30.62,-28.83,-26.91,-24.6):
            box(s*5.48,8.04,z,.31,.25,.13,'pipe')
        door(s,5.46,7.53,-12.93)
        # Recessed paired rows of louvres below the two canted stacks.
        poly(s*3.54,10.54,-18.95,4.02,3.54,10.72,'plate',4.31,10.31,.27)
        box(s*5.18,10.53,-18.68,1.04,2.03,13.86,'hull')
        box(s*5.37,12.53,-18.71,.90,2.62,9.58,'plate')
        for z in np.linspace(-24.68,-12.71,10):
            vent(s,5.70,10.77,z,.976,1.39,5)
        for z in np.linspace(-22.50,-15.,6):
            vent(s,5.82,12.89,z,1.064,1.34,5)
            vent(s,5.82,14.48,z,.924,.415,2)
        box(s*5.74,12.47,-18.68,.24,.082,13.81,'plate')
        # Wide flat stacks with service runs and offset ladders.
        x,z = s*3.72,-18.42
        poly(x,14.08,z,4.28,4.83,10.31,'plate',4.84,9.74,.27)
        poly(x,17.92,z,4.86,.13,10.02,'hull',4.91,10.02,.27)
        poly(x,18.86,z,5.05,.15,9.96,'light',5.09,9.96,.25)
        ladder((s*6.04,15.10,-21.50),(s*6.43,19.01,-21.50))
        for y in (15.14,16.33,17.64,18.84):
            line((s*5.61,y,-21.50),(s*(6.045+.10*(y-15.10)),y,-21.50),.073,'hull')
        for zz,r in ((-18.42,.104),(-18.05,.054),(-14.61,.084)):
            line((s*5.93,15.1,zz),(s*6.21,18.76,zz),r,'pipe')
            line((s*6.21,18.75,zz),(s*5.89,18.75,zz),r,'pipe')
            for yy in (15.22,16.78,18.52):
                box(s*(5.874+.078*(yy-15.10)),yy,zz,.399,.082,.28,'light')
        # Hollow upper rim, recessed exhaust grates and a central partition.
        poly(x,19.01,z,4.93,.19,9.81,'black',4.92,9.79,.25)
        def contour(y,w,d):
            W,L = w/2,d/2
            return [V((x+a,y,z+b)) for a,b in
                    [(-W+.58,-L),(W-.58,-L),(W,-L+.58),(W,L-.58),
                     (W-.58,L),(-W+.58,L),(-W,L-.58),(-W,-L+.58)]]
        a,b = contour(19.18,4.92,9.79),contour(19.74,4.94,9.8)
        c,d = contour(19.74,4.64,9.5),contour(19.18,4.64,9.5)
        for i in range(8):
            out = b[i]+b[i-1]-V((2*x,39.48,2*z))
            for u,v,material,n in ((a,b,'black',out),(b,c,'steel',up),(c,d,'black',-out)):
                g.face([u[i-1],u[i],v[i],v[i-1]],material,n)
        box(x,19.2,z,4.70,.47,.16,'black')
        for dx in (-1.46,0,1.46):
            box(x+dx,19.2,z,.085,.19,9.59,'steel')
        for dz in np.linspace(.44,4.32,8):
            for sign in (-1,1):
                box(x,19.37,z+sign*dz,4.65 if dz<4.2 else 4.31,.085,.102,'steel')
        # Outboard service pipes and access landing at the forward end.
        poly(s*5.46,14.94,-13.59,1.64,.20,3.41,'hull')
        edge([(s*6.15,15.13,-15.0),(s*6.15,15.13,-12.06),
              (s*4.83,15.13,-12.06),(s*4.83,15.13,-13.51)],.62,True)
        for zz in (-14.73,-12.28):
            line((s*5.38,12.11,zz),(s*6.14,15.02,zz),.11,'hull')
        ladder((s*6.08,10.54,-13.32),(s*6.08,15.12,-13.32))
        for y in (10.91,12.43,14.88):
            box(s*5.80,y,-13.32,.68,.069,.60,'light')
        cyl((s*5.53,15.14,-12.84),(s*5.53,16.85,-12.84),.21,'pipe',10)
        cyl((s*5.53,16.85,-12.84),(s*5.53,17.11,-12.84),.27,'steel',10)
        cyl((s*5.53,17.11,-12.84),(s*5.53,17.20,-12.84),.32,'plate',10)
        # Tie point for the signal yard wire.
        box(s*5.87,19.47,-14.5,.59,.22,.21,'steel')

    # Crane head joins both trusses. The hook hangs from the head sheave.
    for y,h,r,mat in ((10.54,.22,1.35,'hull'),(10.76,.89,1.16,'plate'),
                      (11.65,.22,1.24,'steel'),(11.87,1.19,.96,'hull')):
        g.disk(0,y,-30.42,r,h,mat)
    for x in (-.47,.47):
        def boom(t):
            return V((x,16.9+t*1.65,-31.42+t*19.32))
        def brace(t):
            return V((x,12.96+t*2.82,-30.4+t*17.4))
        line(brace(0),boom(0),.16,'hull')
        line(boom(0),boom(1),.115,'light')
        line(brace(0),brace(1),.105,'plate')
        line(brace(1),boom(1),.097,'hull')
        for k in range(7):
            line(boom(k/7),brace((k+1)/7),.063,'steel')
            line(boom((k+1)/7),brace((k+1)/7),.051,'plate')
    for t in np.linspace(0,1,7):
        line(boom(t),boom(t)-[.94,0,0],.084,'hull')
    cyl((-.49,18.50,-12.09),(.49,18.50,-12.09),.25,'steel',12)
    line((0,18.54,-12.09),(0,15.65,-12.09),.038,'steel')
    poly(0,15.36,-12.09,.29,.35,.33,'steel',.16,.19)
    for a,b in (((0,15.37,-12.09),(0,15.11,-12.09)),
                ((0,15.11,-12.09),(0,15.03,-11.91)),
                ((0,15.03,-11.91),(0,15.18,-11.86))):
        line(a,b,.053,'pipe')
