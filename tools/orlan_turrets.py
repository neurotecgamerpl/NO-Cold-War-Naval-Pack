"""Orlan-specific deck miniatures. All points here describe artwork in ship space."""
from math import cos, sin, tau

import numpy as np
from orlan_hull import deck
from tico_draw import circle, unit

_LINO = '#975344'
_PLATE = '#96a6b0'
_EDGE = '#778995'


def _surface(g, rows, color, blend=.7, wrap=False):
    """Skin a grid, blending normals within a panel but never across its seams."""
    pts = np.asarray(rows)
    normals = np.zeros_like(pts)
    triangles = []
    for j in range(1,len(pts)):
        for k in range(0 if wrap else 1,len(pts[j])):
            a,b,c,d = (j-1,k-1),(j-1,k),(j,k),(j,k-1)
            for keys in ((a,b,c),(a,c,d)):
                p,q,r = [pts[l] for l in keys]
                normal = unit(np.cross(q-p,r-p))
                triangles.append((keys,normal))
                for l in keys:
                    normals[l] += normal
    for keys,normal in triangles:
        g.put([pts[l] for l in keys],color,
              [unit(normal*(1-blend)+blend*unit(normals[l])) for l in keys])


def _lip(g,p,axis,r,inner,depth,n):
    front = circle(axis,n)
    outer,edge = p+r*front,p+inner*front
    back = edge-depth*np.asarray(axis)
    for k in range(n):
        g.face([outer[k-1],outer[k],edge[k],edge[k-1]],'steel')
        g.face([edge[k-1],edge[k],back[k],back[k-1]],'rubber')
    g.face(back,'black')


def _hood(g,o):
    # Half-sections of the broad skirt, swept cheeks and cropped roof.
    # The centre line remains open for the dark, recessed strip below.
    plan = [
        (.35, -2.69), (1.04,-2.54), (1.68,-1.426), (1.79,-.60),
        (1.79,.19), (1.79,1.67), (1.745,1.895), (1.58,2.218),
        (1.12,2.51), (.56,2.664), (.35,2.684)]
    middle = [
        (.35,-2.55), (1.04,-2.54), (1.68,-1.426), (1.79,-.60),
        (1.79,.19), (1.79,1.67), (1.745,1.895), (1.58,2.218),
        (1.12,2.51), (.56,2.664), (.35,2.684)]
    crown = [
        (.35,-2.11), (1.06,-2.11), (1.515,-1.414), (1.59,-.60),
        (1.59,.19), (1.59,1.67), (1.551,1.87), (1.45,2.14),
        (1.,2.429), (.50,2.56), (.35,2.58)]
    shoulder = [
        (.35,-1.72), (1.085,-1.72), (1.31,-1.41), (1.355,-.60),
        (1.355,.19), (1.355,1.67), (1.328,1.85), (1.26,2.015),
        (1.06,2.19), (.56,2.35), (.35,2.38)]
    roof = [
        (.35,-1.4), (.97,-1.4), (1.083,-1.32), (1.11,-.60),
        (1.11,.19), (1.11,1.675), (1.055,1.825), (.96,1.93),
        (.819,1.997), (.53,2.025), (.35,2.025)]
    levels = [(.335,plan),(.417,plan),(.99,plan),(1.758,middle),
              (2.498,crown),(2.845,shoulder),(3.04,roof)]
    halves = []
    for side in (-1,1):
        rings = o+np.array([[(side*x,h,z) for x,z in contour] for h,contour in levels])
        rings[0,:,0] *= .98
        rings[0,0,0] = side*.35
        halves.append(rings)
        # Reverse the section on the right so both mirror halves face out.
        for start,end,shade,mix in [(0,3,'haze',.15),(2,6,'haze',.63),(5,11,'haze',.87)]:
            panel = rings[:,start:end]
            if side==1:
                panel = panel[:,::-1]
            _surface(g,panel[:2],_EDGE,.38)
            _surface(g,panel[1:4],shade,mix)
            _surface(g,panel[3:],shade,mix)
        g.face(rings[-1],_PLATE,(0,1,0))
        g.face(rings[0],'steel',(0,-1,0))
        # Fill the cheeks on either side of the recess, with a steep inner edge.
        rim = list(rings[2:,0])+[o+(side*.35,3.04,.74)]
        for a,b in zip(rim,rim[1:]):
            g.face([o+(side*.35,.99,.74),a,b],_EDGE,(-side,0,0))
        for a,b in zip(rim,rim[1:]):
            g.beam(a,b,.048,.048,'light')
    left,right = halves
    for row in range(len(levels)-1):
        g.face([left[row,-1],right[row,-1],right[row+1,-1],left[row+1,-1]],
               'haze',(0,0,1))
        if row<2:
            g.face([left[row,0],right[row,0],right[row+1,0],left[row+1,0]],
                   _EDGE if not row else 'haze',(0,0,-1))
    g.face([left[0,0],right[0,0],right[0,-1],left[0,-1]],'steel',(0,-1,0))
    g.face([o+(-.35,3.04,.74),o+(.35,3.04,.74),right[-1,-1],left[-1,-1]],
           _PLATE,(0,1,0))
    # Recessed folded surface under the slot. Gradual change from dark to grey.
    groove = [(.99,-2.69),(.99,-1.52),(1.34,-1.52),(1.95,-1.30),
              (2.34,-.77),(2.53,-.16),(2.54,.74),(3.04,.74)]
    for ((a,b),(c,d)),color in zip(zip(groove,groove[1:]),
                                    ('steel','rubber','black','rubber','charcoal','steel',_EDGE)):
        g.face([o+(-.35,a,b),o+(-.35,c,d),o+(.35,c,d),o+(.35,a,b)],color,(0,1,-1))
    # Raised viewing hood, asymmetric as on the supplied mesh.
    g.block(o+(-.815,3.037,-1.38),(.734,.132,.634),_EDGE,.063)
    g.block(o+(-.815,3.172,-1.38),(.693,.284,.555),'haze',.056,'light',.066)
    g.box(o+(-.815,3.18,-1.635),(.468,.114,.046),'charcoal')
    g.box(o+(-.815,3.186,-1.66),(.383,.076,.01),'glass')
    g.block(o+(.025,3.052,1.356),(1.205,.044,.841),_EDGE,.135)
    g.block(o+(.025,3.082,1.356),(1.154,.047,.795),'haze',.12,_PLATE,.017)
    for x in (-.344,.386):
        g.box(o+(x,3.096,1.766),(.169,.048,.082),'light')
    for side in (-1,1):
        # The lower sidewalls are straight. Lay the panels flush against them.
        def panel(z,h,w,d,thickness,color,offset=0):
            a,b=w/2,d/2
            k=min(.075,a*.35,b*.35)
            ring = np.array([(1.782+offset,h+v,z+u)
                             for u,v in [(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),
                                         (a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)]])
            ring[:,0] *= side
            g.loft(o+ring,o+ring+(side*thickness,0,0),color,bottom=False)
        panel(.719,1.067,1.02,.882,.029,'steel')
        panel(.719,1.067,.956,.818,.053,'haze')
        panel(1.405,1.06,.224,.563,.048,_EDGE)
        for h in (.816,1.291):
            g.box(o+(side*1.848,h,.218),(.072,.103,.119),'light')
        g.beam(o+(side*1.882,.94,1.094),o+(side*1.882,1.193,1.094),.034,.034,'rail')
        for h in (.94,1.193):
            g.box(o+(side*1.848,h,1.094),(.084,.04,.04),'rail')
        panel(-.215,1.174,.581,.49,.032,'rail')
        for j in range(5):
            g.box(o+(side*1.829,1.005+j*.088,-.215),(.066,.045,.541),_EDGE)
        for j in range(5):
            z = -.47 + j*.482
            g.box(o+(side*1.817,.523,z),(.078,.082,.142),_EDGE)
        # A slim rail follows the break in the shoulders.
        for z in (-.593,.4,1.441):
            g.rod(o+(side*1.737,1.802,z),o+(side*1.858,1.802,z),.023,'steel',6)
        g.rod(o+(side*1.859,1.802,-.643),o+(side*1.859,1.802,1.479),.026,'light',7)
    for j in range(7):
        h=.605+j*.304
        back=2.697-.135*max(h-1.752,0)
        g.rod(o+(-.26,h,back+.103),o+(.26,h,back+.103),.028,'light',7)
        for x in (-.236,.236):
            g.rod(o+(x,h,back-.045),o+(x,h,back+.11),.027,_EDGE,6,caps=False)
    g.block(o+(.764,1.015,2.575),(.358,.62,.147),'steel',.035)
    g.box(o+(.764,1.033,2.658),(.28,.537,.045),_PLATE)
    g.box(o+(.764,1.22,2.688),(.276,.154,.02),'red')


def gun100(g,i,z,y):
    o = np.array((0.,y,z))
    g.group('Orlan structure AK100 plinth '+str(i),(0,y,z))
    if i:
        g.rod((0,deck(z)-.12,z),o,2.85,'haze',32,2.55)
        g.ring(o+(0,-.06,0),2.56,.059,'light',32)
    g.rod(o+(0,-.045,0),o+(0,.118,0),1.86,'steel',32,1.835)
    g.rod(o+(0,.118,0),o+(0,.155,0),1.841,'light',32)
    g.rod(o+(0,.155,0),o+(0,.261,0),1.673,'charcoal',32)
    g.group('Gun mount '+str(i),(0,y+.335,z))
    g.rod(o+(0,.255,0),o+(0,.36,0),1.724,'rail',32,1.745)
    _hood(g,o)

    g.group('Gun elevation '+str(i),(0,y+1.65,z))
    p = o+(0,1.65,0)
    def span(a,b,r,s,color):
        g.rod(p-(0,0,a),p-(0,0,b),r,color,20,s,False)
    for row in [
        (0,2.47,.215,.194,'rail'),(2.47,2.742,.194,.182,_EDGE),
        (2.742,2.812,.182,.129,'steel'),(2.812,2.866,.129,.129,'rail'),
        (2.866,2.879,.129,.101,'steel'),(2.879,3.31,.101,.091,'haze'),
        (3.31,5.485,.091,.079,_PLATE),(5.485,5.712,.079,.124,'haze'),
        (5.712,6.082,.124,.119,_EDGE),(6.082,6.105,.119,.111,'rail')]:
        span(*row)
    for d,r,c in [(2.523,.205,'steel'),(2.636,.202,'haze'),(3.393,.114,'steel'),
                  (4.382,.102,'steel'),(5.714,.13,'rail')]:
        g.rod(p-(0,0,d),p-(0,0,d+.052),r,c,16)
    _lip(g,p-(0,0,6.105),(0,0,-1),.111,.066,.132,20)
    # The characteristic narrow loop along one flank of the tube.
    path = p+np.array([(-.085,.03,-2.81),(-.092,.033,-3.312),(-.143,-.052,-3.64),
        (-.172,-.275,-3.883),(-.171,-.28,-4.172),(-.136,-.068,-4.436),
        (-.089,.018,-4.696),(-.078,.017,-5.572)])
    for a,b in zip(path,path[1:]):
        g.rod(a,b,.03,_EDGE,7)


def _dome(g,o,side):
    # The crown is elongated along the centre strip, almost circular at the skirt.
    rings = circle((0,1,0),24)
    levels = [(.329,.571,.603),(.364,.579,.613),(.567,.579,.613),
              (.681,.566,.592),(.776,.546,.554),(.834,.507,.505),
              (.882,.451,.448),(.917,.369,.367),(.943,.256,.324),
              (.965,.115,.214),(.973,.053,.094)]
    rows=[]
    for h,u,v in levels:
        ring = o+rings*(u,0,v)+(0,h,0)
        # Raise the centre gently rather than finishing the shell as a flat disc.
        rise = np.clip((h-.746)/.14,0,1)
        centre = np.clip((h-.886)/.087,0,1)
        ring[:,1] += .057*rise*(centre+(1.-centre)*rings[:,0]**2)
        rows.append(ring)
    _surface(g,rows,'light',1.,True)
    g.face(rows[-1],'light',(0,1,0))
    g.face(rows[0],_EDGE,(0,-1,0))
    center = o+(0,.72,0)
    # Curved rim carried by the shell around the dark opening.
    for d,e,r,t,c in [(.436,.545,.233,.22,'haze'),
                      (.545,.567,.22,.21,'steel'),
                      (.567,.571,.191,.191,'rubber')]:
        g.rod(center+(side*d,0,0),center+(side*e,0,0),r,c,20,t)
    for sign in (-1,1):
        p = o+(0,.591,.581*sign)
        g.rod(p-(0,0,.029*sign),p+(0,0,.035*sign),.153,_EDGE,16,.146)
        g.rod(p+(0,0,.035*sign),p+(0,0,.052*sign),.137,'haze',16,.129)
        g.rod(p+(0,0,.052*sign),p+(0,0,.061*sign),.082,'light',12)
        for j in range(4):
            a = tau*j/4
            q = p+(.108*cos(a),.108*sin(a),.052*sign)
            g.rod(q,q+(0,0,.01*sign),.014,'steel',5)
        for j in range(4):
            a = .43+.64*j
            radial = np.array((side*cos(a),0,sign*sin(a)))
            p = o+radial*(.581,0,.613)+(0,.395,0)
            g.rod(p-radial*.014,p+radial*.016,.021,_EDGE,6)
    # The squared rear plate and its pair of small projecting grips break up the curve.
    g.box(o+(-side*.547,.557,0),(.098,.317,.347),_EDGE)
    g.box(o+(-side*.599,.555,0),(.027,.283,.313),'haze')
    for sign in (-1,1):
        g.box(o+(-side*.624,.55,.112*sign),(.035,.117,.027),'steel')
    g.box(o+(-side*.616,.651,0),(.01,.033,.112),'silver')
    for sign in (-1,1):
        path = o+np.array([(i*side,h,sign*z) for i,h,z in
                     [(-.425,.862,.248),(-.346,.933,.236),(-.212,.985,.235),
                      (-.098,1.005,.231),(0,1.013,.231),(.103,1.004,.231),
                      (.228,.978,.235),(.346,.933,.236),(.425,.862,.248)]])
        for a,b in zip(path,path[1:]):
            g.rod(a,b,.012,_PLATE,5,caps=False)


def light_mount(g,i,x,z,y):
    bottom = deck(z)
    side = -1 if x<0 else 1
    o = np.array((x,y,z))
    g.group('AK-630 foundation '+str(i),(x,bottom,z))
    g.block((x,(bottom+y)*.5-.12,z),(2.62,y-bottom+.14,3.20),'haze',.52,_LINO,.12)
    g.rod(o-(0,.22,0),o-(0,.03,0),1.48,'steel',24,1.53)
    g.rod(o-(0,.03,0),o+(0,.07,0),1.53,_LINO,24)
    g.rod(o+(0,.067,0),o+(0,.105,0),.737,'steel',24,.706)
    g.rod(o+(0,.105,0),o+(0,.221,0),.697,'haze',24,.664)
    g.rod(o+(0,.221,0),o+(0,.279,0),.665,'rail',24,.659)
    g.group('Gun mount '+str(i),(x,y+.279,z))
    g.rod(o+(0,.272,0),o+(0,.302,0),.619,'rubber',24)
    g.rod(o+(0,.302,0),o+(0,.339,0),.632,_EDGE,24,.624)
    _dome(g,o,side)

    g.group('Gun elevation '+str(i),(x,y+.72,z))
    p = o+(0,.72,0)
    axis = np.array((side,0,0))
    for a,b,r,t,c in [
        (.13,.607,.152,.151,'charcoal'),(.607,.634,.151,.142,'steel'),
        (.634,.843,.142,.131,_EDGE),(.843,.867,.131,.127,'rail'),
        (.867,1.109,.127,.106,'steel'),(1.109,1.139,.106,.102,'rail')]:
        g.rod(p+axis*a,p+axis*b,r,c,16,t,False)
    g.face(p+axis*1.139+circle(axis,16)*.102,'charcoal',axis)
    for d,r,c in [(.679,.151,'haze'),(.826,.139,'rail'),(1.075,.114,'rail'),
                  (1.317,.105,'steel'),(1.537,.103,'rail')]:
        g.rod(p+axis*d,p+axis*(d+.044),r,c,16)
    for offset in circle(axis,6)*.066:
        q = p+offset
        g.rod(q+axis*1.137,q+axis*1.62,.029,'charcoal',8,caps=False)
        _lip(g,q+axis*1.62,axis,.029,.017,.024,8)
