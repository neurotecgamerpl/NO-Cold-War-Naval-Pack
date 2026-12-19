"""Cosmetic CG-47 meshes. Each paired group shares the original game pivot."""
import math
import numpy as np
from tico_draw import circle
from tico_hull import deck


def large(g,i,s,z,y,*,calibers):
    p=(0,y,z)
    g.group('Gun mount '+str(i),p)
    level=deck(z)
    def pt(x,h,d):
        return x,y+h,z+s*d

    # Cast steps and thin contrasting rings beneath the rounded shell.
    for a,b,r,q,c in [(-.115,.078,1.255,1.255,'steel'),(.078,.149,1.255,1.182,'light'),
                      (.149,.215,1.139,1.139,'rail'),(.215,.293,1.184,1.184,'light'),
                      (.293,.557,1.11,1.11,'steel'),(.557,.657,1.11,1.19,'rail'),
                      (.657,.749,1.285,1.285,'steel')]:
        g.rod((0,level+a,z),(0,level+b,z),r,c,24,q)
    for k in range(16):
        t=math.tau*k/16
        x,d=1.206*math.cos(t),1.206*math.sin(t)
        g.rod((x,level+.095,z+d),(x,level+.149,z+d),.033,'steel',5)

    # Contours run around the shell, from its foot over the brow to the back.
    # The inset centre is separate so the dark inset follows the curved opening.
    outline=[(-1.72,-1.55),(-1.72,1.343),(-1.63,1.468),(-1.332,1.44),
             (-.957,1.349),(-.811,1.307),(-.46,1.202),(-.05,1.071),
             (.337,.923),(.627,.755),(.854,.519),(.994,.202),
             (1.052,-.15),(1.052,-1.468),(.984,-1.669),(.792,-1.836),
             (.492,-1.971),(.093,-2.059),(-.352,-2.08),(-.779,-2.023),
             (-1.158,-1.908),(-1.48,-1.771)]
    def section(x,inset,loss):
        pts=[]
        for h,d in outline:
            h=-.39+(h+.39)*(1-loss)
            d=d*(1-inset)-.40*inset
            pts.append(pt(x,h,d))
        return pts

    for side in (-1,1):
        rings=[section(side*x,cut,loss) for x,cut,loss in
               [(.422,0,0),(.814,.03,.008),
                (1.133,.128,.03),(1.36,.293,.074),
                (1.469,.451,.154),(1.513,.575,.244)]]
        for j,(a,b) in enumerate(zip(rings,rings[1:])):
            g.loft(a,b,'light',top='light' if j==len(rings)-2 else False,bottom=False)
    inner=outline[:6]+[(-.785,.55),(-.314,.46),(.09,.34),(.51,.185),(.769,-.023),
                       (.972,-.15)]+outline[12:]
    for k,(a,b) in enumerate(zip(inner,inner[1:]+inner[:1])):
        x1,d1=a
        x2,d2=b
        color='rubber' if 5<=k<12 else 'light'
        g.face([pt(-.422,*a),pt(.422,*a),pt(.422,*b),pt(-.422,*b)],
               color,normal=(0,d1-d2,s*(x2-x1)))
    for side in (-1,1):
        # Inner cheeks in narrow strips, avoiding non-convex triangulation.
        arc=[inner[5]]+inner[6:12]+[inner[12]]
        for k in range(7):
            a,b=outline[5+k:7+k]
            l,r=arc[k:k+2]
            poly=[pt(side*.422,*q) for q in (a,b,r,l)]
            if k==0: poly.pop()
            if k==6: poly.pop(1)
            g.face(poly,'steel',normal=(-side,0,0))
        for k in range(5,12):
            g.beam(pt(side*.435,*outline[k]),pt(side*.435,*outline[k+1]),.045,.055,'silver')

        # Bevelled access cover with a gasket, two hinge blocks and a red latch.
        def cover(x,w,h,cut):
            return [pt(side*x,-.459+a,-.48+b) for a,b in
                    [(-h,-w+cut),(-h,w-cut),(-h+cut,w),(h-cut,w),(h,w-cut),
                     (h,-w+cut),(h-cut,-w),(-h+cut,-w)]]
        g.loft(cover(1.364,.615,.732,.095),cover(1.516,.615,.732,.095),'haze','steel')
        g.loft(cover(1.513,.578,.701,.083),cover(1.55,.551,.671,.076),'haze','light')
        for h in (-.928,.036):
            g.box(pt(side*1.54,h,-1.067),(.085,.15,.167),'haze')
            g.rod(pt(side*1.594,h-.089,-1.063),pt(side*1.594,h+.089,-1.063),
                  .039,'silver',8)
        g.rod(pt(side*1.545,-.47,-.118),pt(side*1.584,-.47,-.118),.126,'steel',12)
        g.rod(pt(side*1.58,-.47,-.118),pt(side*1.618,-.47,-.118),.081,'red',8)
        g.beam(pt(side*1.616,-.47,-.13),pt(side*1.648,-.516,.017),.051,.051,'red')
        h=-1.014
        g.beam(pt(side*1.268,h,-1.455),pt(side*1.404,h,-1.455),.036,.04,'silver')
        g.beam(pt(side*1.404,h,-1.455),pt(side*1.404,h,-1.225),.036,.04,'silver')
        g.beam(pt(side*1.404,h,-1.225),pt(side*1.31,h,-1.225),.036,.04,'silver')
        for k in range(5):
            g.box(pt(side*.503,-1.498+.127*k,1.437-.026*k),(.164,.045,.119),'haze')
        g.rod(pt(side*.727,1.013,-1.192),pt(side*.727,1.112,-1.192),.051,'steel',8)
        g.ring(pt(side*.727,1.134,-1.192),.069,.018,'haze',10,(1,0,0),4)

    # Recessed plate on the back and fine fluting at the toe.
    g.box(pt(0,-.55,-2.022),(1.193,.693,.127),'haze')
    g.box(pt(0,-.552,-2.091),(1.115,.621,.041),'light')
    g.box(pt(0,-.591,-2.114),(.643,.201,.031),'steel')
    for k in range(3):
        g.box(pt(0,-.649+.058*k,-2.138),(.584,.027,.035),'rail')
    for k in range(10):
        g.box(pt(-.36+.08*k,-1.298,1.418),(.044,.633,.118),'haze')

    g.group('Gun elevation '+str(i),p)
    g.rod(pt(-.402,0,.056),pt(.402,0,.056),.645,'rail',22)
    # Use the local animation origin as the visual datum. Only the long
    # tapered section changes length, so the end trim keeps its proportions.
    tip = .127 * calibers
    for a,b,r,q,c in [(.32,.748,.392,.369,'charcoal'),(.744,.88,.391,.38,'steel'),
                      (.878,1.039,.319,.279,'rubber'),(1.038,1.752,.215,.183,'rail'),
                      (1.745,1.835,.213,.197,'steel'),(1.829,2.24,.174,.165,'rail'),
                      (2.236,2.339,.185,.172,'light'),(2.334,tip-.430,.151,.093,'haze'),
                      (tip-.437,tip-.343,.105,.112,'steel'),(tip-.346,tip-.033,.112,.112,'haze'),
                      (tip-.034,tip-.008,.113,.099,'silver'),(tip-.009,tip,.076,.076,'black')]:
        g.rod(pt(0,0,a),pt(0,0,b),r,c,14,q)
    g.rod(pt(-.289,.317,.72),pt(.289,.317,.72),.159,'haze',12)
    for side in (-1,1):
        g.rod(pt(side*.285,.317,.72),pt(side*.351,.317,.72),.143,'rail',10)


def small(g,i,s):
    x,y,z=6.006*s,18.08625,3.638
    p=x,y,z
    g.group('Gun mount '+str(i),p)
    def pt(d,h,w=0):
        return x+s*d,y+h,z+w

    # A chamfered plinth fills the space down to the ship's existing platforms.
    g.block(pt(0,-2.002),(1.791,.36,1.981),'haze',cut=.199,top='steel',taper=.032)
    g.block(pt(0,-1.651),(1.63,.37,1.84),'haze',cut=.181,top='light',taper=.025)
    g.block(pt(0,-1.466),(1.716,.072,1.929),'steel',cut=.168)
    for a,b,r,q,c in [(-1.443,-1.35,.786,.786,'light'),(-1.35,-1.292,.75,.75,'rail'),
                      (-1.292,-1.117,.699,.641,'haze'),(.272,.404,.521,.501,'haze'),
                      (.404,.453,.51,.51,'rail'),(.451,1.529,.495,.495,'white'),
                      (1.527,1.558,.503,.503,'steel')]:
        g.rod(pt(0,a),pt(0,b),r,c,20,q)
    g.ball(pt(0,1.572),(.503,.435,.503),'white',20,10)
    g.rod(pt(0,1.554),pt(0,1.59),.504,'white',20)
    for k in range(6):
        t=k*math.tau/6+.19
        dx,dw=.496*math.cos(t),.496*math.sin(t)
        g.rod(pt(dx,.445,dw),pt(dx,1.54,dw),.009,'silver',5,caps=False)
        # A few raised catches echo the dark panel seam at the bottom.
        for h in (.551,.926,1.348):
            g.box(pt(dx,h,dw),(.033,.023,.033),'light')
    for side in (-1,1):
        for h in (.701,1.307):
            g.box(pt(0,h,side*.5),(.168,.026,.023),'silver')

    # Two raked cheeks with recessed side panels, inset straps and markings.
    g.block(pt(-.235,-.48),(.761,1.41,1.21),'steel',cut=.103)
    g.block(pt(-.045,.286),(1.13,.105,1.32),'haze',cut=.084,top='light')
    g.block(pt(-.11,-1.093),(1.089,.153,1.481),'rail',cut=.098)
    for side in (-1,1):
        edge=[(-.688,-.819),(-.54,.314),(.426,.314),(.782,-.85),(.576,-1.16),(-.508,-1.16)]
        g.loft([pt(d,h,.488*side) for d,h in edge],[pt(d,h,.767*side) for d,h in edge],
               'haze','steel')
        g.beam(pt(.449,.276,side*.627),pt(.812,-.854,side*.627),.226,.075,'light')
        for k in range(5):
            h=.163-k*.219
            d=.52+k*.07
            g.box(pt(d,h,side*.627),(.075,.067 if k else .099,.176),'haze' if k else 'yellow')
        for h,w in [(-.922,.252),(-.522,.421),(-.033,.364)]:
            g.box(pt(-.081,h,side*.771),(.761,w+.061,.067),'rail')
            g.box(pt(-.081,h,side*.808),(.714,w,.052),'haze')
            g.box(pt(-.081,h+w*.236,side*.845),(.377,.049,.048),'steel')
            g.box(pt(-.081,h-.019,side*.835),(.18,.059,.017),'light')
            for d in (-.377,.215):
                g.box(pt(d,h,side*.835),(.037,.042,.024),'silver')
        for j in range(5):
            g.box(pt(-.599,-.492+j*.105,side*.26),(.052,.048,.347),'rail')

    g.group('Gun elevation '+str(i),p)
    g.block(pt(.198,-.013),(.678,.613,.992),'haze',cut=.047)
    g.box(pt(.537,-.015),(.038,.571,.904),'light')
    g.box(pt(.561,-.015),(.028,.497,.847),'rail')
    for a,b,r,q,c in [(.004,.589,.266,.266,'rail'),(.517,.595,.287,.287,'steel'),
                      (.592,.67,.242,.242,'haze'),(.669,.701,.235,.235,'light')]:
        g.rod(pt(a,-.663),pt(b,-.663),r,c,12,q)
    g.box(pt(.712,-.718),(.135,.319,.2),'haze')
    g.box(pt(.786,-.718),(.037,.267,.142),'light')

    # Paint the recess behind the silhouette, keeping all the raised detail on
    # this animated group so it cannot float when the game pitches the prop.
    for side in (-1,1):
        for h in (-.193,.17):
            g.rod(pt(.57,h,side*.37),pt(.585,h,side*.37),.02,'steel',6)
        g.box(pt(.575,.012,side*.397),(.013,.157,.021),'charcoal')
        g.box(pt(.583,.013,side*.397),(.008,.102,.008),'steel')

    # A profile with per-edge normals keeps the highlights continuous along
    # the curved skin and sharp across the bevels, including on the port copy.
    axis=np.array([s,0,0])
    def profile(h,w,steps,start,rows,cap=None):
        ring=circle(axis,steps)
        a,r=start
        lo=pt(a,h,w)+r*ring
        for b,q,c in rows:
            hi=pt(b,h,w)+q*ring
            normals=(ring*(b-a)+axis*(r-q))/math.hypot(b-a,r-q)
            for k in range(steps):
                u,v=normals[k-1],normals[k]
                g.put((lo[k-1],lo[k],hi[k]),c,(u,v,v))
                g.put((lo[k-1],hi[k],hi[k-1]),c,(u,v,u))
            a,r,lo=b,q,hi
        if cap:
            g.face(lo,cap,axis)

    profile(0,0,16,(.568,.188),[
        (.595,.188,'rubber'),(.602,.176,'steel'),(.602,.16,'rail'),
        (.623,.16,'rubber'),(.63,.152,'rail'),(.678,.143,'charcoal'),
        (.69,.134,'deck'),(.69,.111,'rail')],'black')
    for k in range(8):
        t=math.tau*(k+.5)/8
        h,w=.169*math.cos(t),.169*math.sin(t)
        g.rod(pt(.599,h,w),pt(.608,h,w),.009,'light',5)
    # Slimmer dark centre and open slivers of daylight between the six
    # silvery strokes make this visible even in a three-quarter deck view.
    g.rod(pt(.686,0),pt(1.548,0),.035,'rubber',10,caps=False)
    for k in range(6):
        t=math.tau*k/6
        h,w=.081*math.cos(t),.081*math.sin(t)
        profile(h,w,10,(.684,.035),[
            (.788,.035,'charcoal'),(.806,.031,'steel'),
            (1.405,.031,'deck'),(1.432,.032,'rail'),
            (1.57,.032,'charcoal'),(1.573,.035,'deck'),
            (1.599,.035,'rail'),(1.604,.03,'light'),
            (1.604,.024,'steel'),(1.601,.02,'charcoal'),
            (1.567,.02,'black')],'black')
    for d,span in ((.707,.064),(1.138,.043),(1.493,.071)):
        profile(0,0,16,(d,.108),[
            (d,.119,'rail'),(d+.006,.125,'steel'),
            (d+span-.006,.125,'charcoal'),(d+span,.119,'steel'),
            (d+span,.108,'rail'),(d,.108,'rubber')])
    # The face behind the tips is intentionally set back. Only the metal lips
    # catch a bright outline, with the six tiny dark centres recessed.
    g.rod(pt(1.504,0),pt(1.558,0),.116,'rail',16)
    g.rod(pt(1.556,0),pt(1.566,0),.039,'rubber',10)
    g.rod(pt(1.565,0),pt(1.569,0),.026,'steel',6)
