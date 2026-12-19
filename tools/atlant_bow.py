"""Atlant forecastle and propellers. Decoration is attached to existing groups."""
from math import sin,cos,pi
import numpy as np

def build(g):
    V, unit, deck = g.V, g.unit, g.deck_height
    up, port = V((0,1,0)), V((1,0,0))
    g.group('Forecastle')

    def base(x,z,w,l,mat='plate',lift=.075):
        ring=[(x+w*i*.5,z+l*j*.5) for i,j in ((-.86,-1),(.86,-1),(1,-.82),(1,.82),(.86,1),(-.86,1),(-1,.82),(-1,-.82))]
        g.bridge([[(a,deck(b)+dy,b) for a,b in ring] for dy in (-.062,lift)],mat)

    def stripe(a,b,width,mat):
        x,z=a;X,Z=b
        for t,T in zip(np.linspace(0,1,13),np.linspace(0,1,13)[1:]):
            p=x+(X-x)*t;q=z+(Z-z)*t
            P=x+(X-x)*T;Q=z+(Z-z)*T
            g.face([(p-width,deck(q)+.031,q),(p+width,deck(q)+.031,q),
                    (P+width,deck(Q)+.031,Q),(P-width,deck(Q)+.031,Q)],mat,up)

    def chain(a,b):
        # Alternating pierced, rounded links follow the rise towards the bow.
        axis=unit(b-a)
        n=unit(np.cross(axis,up))
        tangent=unit(np.cross(n,axis))
        for j,t in enumerate(np.linspace(0,1,35)):
            c=a+(b-a)*t
            c[1]=deck(c[2])+.178
            side=(n+tangent*(1 if j%2 else -1))*.707107
            normal=np.cross(axis,side)
            rings=[]
            for k in range(10):
                th=k*pi/5
                d=unit(axis*cos(th)*.66+side*sin(th))
                center=c+axis*(.205*cos(th))+side*(.138*sin(th))
                rings.append([center+.042*(d*cos(i*pi/2)+normal*sin(i*pi/2)) for i in range(4)])
            # Local outward orientation for a bent chain link.
            for R,S in zip(rings,rings[1:]+rings[:1]):
                mid=(np.mean(R,axis=0)+np.mean(S,axis=0))*.5
                for i in range(4):
                    quad=(R[i-1],R[i],S[i],S[i-1])
                    g.face(quad,'steel' if j%7 else 'barrel',np.mean(quad,axis=0)-mid)

    for s in (-1,1):
        for (x,z),(X,Z) in zip([(4.7,56.9),(5.4,65),(4.5,70.2),(3.36,78.4),(2.65,85.6)],
                                 [(5.4,65),(4.5,70.2),(3.36,78.4),(2.65,85.6),(1.2,90.4)]):
            stripe((s*x,z),(s*X,Z),.04,'foam')
        for x,z in [(5.99,69.9),(4.77,78.7),(3.36,83.8),(1.81,88.25)]:
            x*=s;y=deck(z)
            base(x,z,.77,1.3,'plate')
            for dz in (-.31,.31):
                for h,r,H,mat in ((.035,.243,.16,'steel'),(.15,.16,.51,'steel'),(.49,.208,.565,'light')):
                    g.cyl((x,y+h,z+dz),(x,y+H,z+dz),r,mat,12)
        # Warping drum, capstan, patterned drum ribs, paired hawse plates.
        for x,z,r in [(1.48,73.75,.65),(2.65,70.72,.44)]:
            x*=s;y=deck(z)
            base(x,z,r*2.7,r*2.9,'hull',.14)
            for h,R,H,T,m in [(.06,1.05,.21,1,'steel'),(.21,1,.38,.72,'plate'),(.38,.72,.68,.72,'steel'),
                              (.68,.72,.805,1,'plate'),(.805,1,.87,.96,'light'),(.87,.41,.92,.4,'hull')]:
                g.cyl((x,y+h,z),(x,y+H,z),R*r,m,20,T*r)
            for j in range(8):
                a=j*pi/4;d=V((cos(a),0,sin(a)))
                c=V((x,y+.87,z))
                g.line(c+.385*r*d,c+.9*r*d,.026,'steel')
        a=V((s*1.48,0,74.54));b=V((s*1.63,0,85.01))
        stripe((a[0],a[2]),(b[0],b[2]),.315,'black')
        chain(a,b)
        for x,z in [(a[0],74.64),(b[0],85.12)]:
            y=deck(z)
            base(x,z,1.16,1.28,'hull')
            g.annulus((x,y+.057,z),(x,y+.185,z),.502,.345,'light',20)
            g.disk(x,y+.059,z,.366,.029,'black')
        for z in (76.15,81.33):
            x=s*(1.48+.15*(z-74.54)/10.47);y=deck(z)
            base(x,z,1.05,.68,'steel')
            for d in (-.32,.32):
                g.polybox(x+d,y+.027,z,.16,.36,.53,'plate',.15,.28)
            g.cyl((x-.48,y+.397,z),(x+.48,y+.397,z),.084,'light',12)
        # Recessed hawse and dark forged silhouette on the flared hull.
        z=84.6;y=deck(z)-1.12
        def breadth(q):
            yy,xx=g.hull_profile(q)
            return np.interp(y,yy,xx)
        normal=unit((s,0,(breadth(z-.36)-breadth(z+.36))/.72))
        along=unit(np.cross(normal,up))
        c=V((s*breadth(z),y,z))
        g.cyl(c-normal*.24,c+normal*.105,.61,'plate',18,.58)
        g.cyl(c+normal*.103,c+normal*.128,.445,'black',18)
        g.annulus(c+normal*.105,c+normal*.19,.55,.44,'hull',18)
        g.line(c,c+normal*.28-up*.13,.114,'barrel')
        h=c+normal*.28-up*.13
        g.line(h,h-up*1.16,.112,'steel')
        for k in (-1,1):
            f=h-up*1.1
            g.line(f,f+along*.60*k+up*.13,.115,'steel')
            g.slab_between([f+along*.37*k,f+along*.71*k,f+along*.78*k+up*.53],normal*.095,'steel')
    z=91.29
    y=deck(z)
    base(0,z,.97,.9,'plate')
    for Y,r,H,t,m in [(.06,.33,.32,.3,'steel'),(.32,.23,1.1,.135,'hull'),(1.1,.092,4.14,.043,'light'),(4.14,.082,4.25,.072,'foam')]:
        g.cyl((0,y+Y,z),(0,y+H,z),r,m,12,t)
    for s in (-1,1):
        g.line((s*.78,deck(90.5),90.5),(0,y+1.47,z),.047,'plate')
    for z in (69.96,80.14,87.9):
        base(0,z,1.13,1.42)
        g.polybox(0,deck(z)+.014,z,.92,.182,1.23,'hull',bevel=.35)
        for x in (-.35,.35):
            g.box(x,deck(z)+.19,z,.038,.06,.65,'light')
