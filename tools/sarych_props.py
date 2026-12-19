"""Prj.956 display pieces. All anchors are in CWNP artwork space, +Z forward.

The two asymmetric large covers use a dedicated generator and the original
display pivots. The small domes retain the shared CWNP silhouette.
The two CWSP models on deck are instanced at game runtime, not duplicated here.
"""
from math import cos, sin, tau, radians
import sarych_hood
import sarych_arm

import numpy as np
from orlan_turrets import _dome, _lip
from tico_draw import circle, unit

LINO = '#975344'
EDGE = '#778995'
PLATE = '#96a6b0'
SHADE = '#56616a'
Y = np.array([0., 1., 0.])
X = np.array([1., 0., 0.])
Z = np.array([0., 0., 1.])


def _small(g,i,x,y,z):
    side = -1 if x<0 else 1
    p = np.array((x,y+.221,z))
    g.group('AK-630 foundation '+str(i),(x,y,z))
    for a,b,r,t,c in [(-.283,-.167,.85,.85,'steel'),
                      (-.167,-.136,.853,.848,LINO),
                      (-.136,.033,.732,.704,'haze'),
                      (.033,.126,.704,.681,EDGE),
                      (.126,.211,.68,.657,'haze'),
                      (.211,.279,.66,.658,'rail')]:
        g.rod(p+Y*a,p+Y*b,r,c,20,t)
    g.group('Gun mount '+str(i),p+Y*.279)
    g.rod(p+Y*.272,p+Y*.302,.619,'rubber',24)
    g.rod(p+Y*.302,p+Y*.339,.632,EDGE,24,.624)
    _dome(g,p,side)
    q=p+.72*Y
    g.group('Gun elevation '+str(i),q)
    u=side*X
    for a,b,r,t,c in [(.15,.64,.155,.143,'charcoal'),(.64,.83,.143,.129,'steel'),
                      (.83,1.14,.129,.099,SHADE),(.69,.733,.14,.14,'light'),
                      (1.046,1.09,.114,.114,'rail'),(1.47,1.51,.10,.10,'rail')]:
        g.rod(q+u*a,q+u*b,r,c,12,t)
    for d in circle(u,6)*.066:
        g.rod(q+d+u*1.135,q+d+u*1.62,.029,'charcoal',7,caps=False)
        _lip(g,q+d+u*1.62,u,.029,.017,.024,7)


def _skin(g,p,axis,r1,r2,z1,z2,c,n=20):
    """Annular bevel with a visible inside surface."""
    ring=circle(axis,n)
    lo=p+ring*r1+axis*z1
    hi=p+ring*r2+axis*z2
    for i in range(n):
        a,b=i-1,i
        if abs(z2-z1)<1:
            g.face([lo[a],lo[b],hi[b],hi[a]],c)
        else:
            sign=1 if z2>z1 else -1
            g.put([lo[a],lo[b],hi[b]],c,ring[[a,b,b]]*sign)
            g.put([lo[a],hi[b],hi[a]],c,ring[[a,b,a]]*sign)


def _bank(g,side):
    angle=radians(15.)
    axis=Y*sin(angle)+Z*cos(angle)
    top=Y*cos(angle)-Z*sin(angle)
    x=side*6.505
    foundation=np.array((x,4.65,20.78))
    g.group('Sarych bank '+('port' if side<0 else 'starboard'),foundation)
    g.block(foundation+(0,.225,0),(3.322,.45,8.906),'haze',.165,EDGE)
    g.block(foundation+(0,.482,0),(3.376,.071,8.968),'steel',.186)
    for z,b in [(17.69,6.008),(21.134,6.928),(24.385,7.8)]:
        g.block((x,(b+5.13)*.5,z),(3.099,b-5.13,.586),EDGE,.128,'haze',.081)
        for d in (-1.,1.):
            g.beam((x+1.43*d,5.10,z-.637),(x+1.43*d,b,z),.114,.187,'haze')
            g.beam((x+1.43*d,5.10,z+.637),(x+1.43*d,b,z),.114,.187,'haze')
    for index in range(4):
        i=index+(4 if side>0 else 0)
        row=1 if index<2 else -1
        col=1 if not index%2 else -1
        p=np.array((side*(7.31 if col>0 else 5.70),10.48 if row>0 else 8.87,
                    25.32 if row>0 else 25.7514))
        g.group('Moskit tube '+str(i),p)
        # Keep a deeply recessed well visible behind each moving cover.
        _skin(g,p,axis,.735,.735,-9.793,-.094,'haze')
        _skin(g,p,axis,.735,.648,-.094,-.054,'steel')
        _skin(g,p,axis,.648,.63,-.054,-.09,'rail')
        _skin(g,p,axis,.63,.63,-.09,-9.54,'rubber')
        g.face(p-9.54*axis+circle(axis,20)*.633,'black',axis)
        for d,w,r,c in [(-9.8,.174,.777,'steel'),(-9.575,.118,.762,'light'),
                        (-8.244,.231,.794,EDGE),(-6.798,.084,.759,'light'),
                        (-5.004,.181,.791,EDGE),(-3.33,.084,.759,'light'),
                        (-1.577,.232,.789,EDGE),(-.502,.158,.772,'light'),
                        (-.215,.134,.777,EDGE)]:
            _skin(g,p,axis,.733,r,d-.025,d,c)
            _skin(g,p,axis,r,r,d,d+w,c)
            _skin(g,p,axis,r,.733,d+w,d+w+.025,c)
        # Rear medallion and raised ribs, visible from the bridge.
        g.rod(p-9.791*axis,p-9.877*axis,.736,EDGE,20,.721)
        g.rod(p-9.877*axis,p-10.043*axis,.69,'haze',20,.548)
        g.rod(p-10.04*axis,p-10.102*axis,.257,'steel',16,.241)
        for d in (row*top,side*col*X):
            q=p+d*.739
            g.beam(q-axis*8.412,q-axis*.452,.094,.084,'light')
        for a in (-8.22,-4.982,-1.564):
            q=p+axis*a
            g.beam(q-X*(col*side*.687),q-X*(col*side*.846),.17,.146,EDGE)
            g.beam(q-top*(row*.689),q-top*(row*.873),.142,.189,EDGE)
        # Lid pivots are above the upper row and below the lower row.
        hinge=p+row*.752*top+.107*axis
        for sign in (-1,1):
            q=hinge+X*.224*sign
            g.beam(q-.049*axis,q-.468*axis,.134,.116,'steel')
            g.rod(q-.076*X,q+.076*X,.079,EDGE,10)
        g.group('M hatch '+str(i),hinge)
        g.rod(hinge-.149*X,hinge+.149*X,.072,'light',10)
        g.beam(hinge,hinge-top*row*.295-axis*.029,.206,.078,EDGE)
        g.rod(p-.061*axis,p+.045*axis,.731,'steel',20,.753)
        g.rod(p+.045*axis,p+.096*axis,.751,'light',20,.713)
        g.rod(p+.095*axis,p+.253*axis,.696,'haze',20,.459)
        g.rod(p+.252*axis,p+.284*axis,.398,PLATE,18,.348)
        g.rod(p+.283*axis,p+.311*axis,.208,EDGE,16,.174)
        g.rod(p+.31*axis,p+.334*axis,.118,'light',14,.081)
        for j in range(8):
            a=(j+.5)*tau/8
            d=top*cos(a)+X*sin(a)
            q=p+axis*.118+d*.645
            g.beam(q,q+axis*.134-d*.227,.037,.036,PLATE)
        g.box(p+.286*axis+top*.27*row,(.173,.047,.045),'red')


def build(g):
    sarych_hood.build(g,0,9.80,48.5,7.85)
    sarych_hood.build(g,1,6.73,-57.,4.64)
    for j,(x,y,z) in enumerate(((3.45,11.44,21.88),(7.42,9.92,-24.8))):
        for k,side in enumerate((-1,1)):
            _small(g,2+2*j+k,x*side,y,z)
    sarych_arm.build(g,0,10.77,35.10,9.63)
    sarych_arm.build(g,1,7.46,-43.65,7.29)
    for side in (-1,1):
        _bank(g,side)
