"""Recessed foredeck, stepped coamings and twin cylindrical covers."""
import math
import numpy as np


# Shared cross-sections for the deck skin and the contrasting side plating.
# Coordinates are longitudinal station, width at the foot and width at the lip.
_WELL = np.array([(70.10, 8.96, 9.23), (72.08, 7.21, 8.56),
                  (78.23, 5.05, 6.46), (79.67, 5.58, 6.00)])


def _floor(z):
    return 10.02 + (min(z, 79.) - 69.8)*.036


def _row(z):
    from orlan_hull import deck
    if z <= 69.8 or z >= 80.5:
        return []
    b,t = [np.interp(z, _WELL[:,0], a) for a in _WELL[:,1:].T]
    h = deck(z)
    outer = np.interp(z, [78.23,79.67], [_floor(78.23), h], left=_floor(z))
    inner = np.interp(z, [79.,79.67], [_floor(79.), h], left=_floor(z))
    half = [(1.98,inner), (2.52,outer), (b,outer), (t,h)]
    return [(-x,y,z) for x,y in reversed(half)] + [(x,y,z) for x,y in half]


def _strip(a,b,j):
    """Mirror the diagonals so the bevels catch the light symmetrically."""
    u,v,p,q = a[j],a[j+1],b[j],b[j+1]
    if u[0]>0:
        return ((u,p,v),(p,q,v))
    return ((u,p,q),(u,q,v))


def inset(stations,left,right,i):
    """Bridge the original port and starboard sheer lines without T-junctions."""
    a,b = [[left[j,-1], *_row(stations[j]), right[j,-1]] for j in (i,i+1)]
    if len(a)==len(b):
        return [tri for j in range(len(a)-1) for tri in _strip(a,b,j)]
    # Collapse the internal vertices into the two outer vertices on the
    # unsplit deck. The flat floor runs all the way to the mouth of the well.
    def fan(edge, row):
        l,r = edge
        mid = len(row)//2
        return [*((l,p,q) for p,q in zip(row[:mid-1],row[1:mid])),
                (l,row[mid-1],row[mid]), (l,row[mid],r),
                *((r,p,q) for p,q in zip(row[mid:],row[mid+1:]))]
    if len(a)==2:
        return fan(a,b)
    return [(u,q,p) for u,p,q in fan(b,a)]


def _covers(g):
    """Two turned shells. The profiles include the lip, gasket and domed cover."""
    g.group('Foredeck cylinders')
    y = 12.485
    for side in (-1,1):
        x = side*1.026
        def skin(z1,z2,r,c,outer=None):
            g.rod((x,y,z1),(x,y,z2),r,c,32,outer,False)

        skin(70.68,77.84,.878,'light')
        # Running seams and narrow longitudinal ribs follow the round skin.
        for a in (.37, 1.18, 2.32, 3.9, 5.19):
            u,v = math.cos(a)*side, math.sin(a)
            def line(z): return (x+u*.88, y+v*.88, z)
            g.rod(line(70.72),line(77.8),.025,'silver',6,caps=False)
        for z,w in ((71.89,.09),(73.04,.18),(74.49,.18),(76.65,.09)):
            skin(z-w*.68,z+w*.68,.89,'steel')
            skin(z-w*.49,z+w*.49,.916,'haze')
            for j in (-1,1):
                skin(z+j*w*.49,z+j*w*.54,.916,'silver',.888)
        for d,z in ((-1,70.68),(1,77.84)):
            # Use a common radial profile at both ends, with no overlapping
            # coplanar caps between successive sections.
            profile = ((-.312,.875,None),(-.273,.925,'haze'),(-.175,.925,'light'),
                       (-.146,.885,'silver'),(-.092,.885,'haze'),(-.07,.962,'steel'),
                       (.005,.962,'light'),(.027,.941,'silver'),(.029,.908,'haze'),
                       (.071,.908,'charcoal'),(.079,.949,'steel'),(.137,.949,'silver'),
                       (.163,.917,'light'),(.166,.793,'haze'),(.174,.768,'steel'),
                       (.179,.735,'rail'),(.19,.708,'light'),(.222,.593,'silver'),
                       (.245,.347,'light'),(.255,0,'light'))
            for (p,r,_),(q,t,c) in zip(profile,profile[1:]):
                skin(z+p*d,z+q*d,r,c,t)
            for k in range(10):
                a = math.tau*(k+.5)/10
                u,v = x+.858*math.cos(a), y+.858*math.sin(a)
                g.rod((u,v,z+d*.16),(u,v,z+d*.196),.036,'steel',6)
            # Opposed latches interrupt the otherwise continuous dark seam.
            for j in (-1,1):
                g.box((x,y+j*.947,z+d*.012),(.328,.082,.29),'haze')
                for e in (-1,1):
                    g.box((x+e*.124,y+j*.911,z+d*.144),(.079,.142,.094),'light')
                g.rod((x-.194,y+j*.986,z+d*.042),(x+.194,y+j*.986,z+d*.042),
                      .047,'steel',8)
            # A small handhold on the recessed dome.
            for j in (-1,1):
                g.rod((x+j*.141,y,z+d*.23),(x+j*.141,y,z+d*.323),.024,'steel',6,caps=False)
            g.rod((x-.157,y,z+d*.322),(x+.157,y,z+d*.322),.027,'haze',7)

    # Low, stepped circular plinth and the short centre saddle.
    z = 73.76
    for b,t,r,q,c in ((10.065,10.22,1.56,1.56,'steel'),(10.22,10.31,1.56,1.42,'haze'),
                      (10.31,10.43,1.39,1.39,'rail'),(10.43,11.31,1.25,1.06,'haze'),
                      (11.31,11.49,1.16,1.16,'steel')):
        g.rod((0,b,z),(0,t,z),r,c,24,q)
    for k in range(16):
        a = math.tau*(k+.5)/16
        x,t = math.sin(a)*1.472,z+math.cos(a)*1.472
        g.rod((x,10.229,t),(x,10.327,t),.044,'steel',6)
    g.block((0,11.564,z),(3.445,.322,1.81),'haze',.20,'deck',-.057)
    g.block((0,12.055,z),(.6,1.138,1.61),'steel',.078)
    g.block((0,12.961,z),(.777,.717,1.443),'haze',.09,'light',.048)
    for s in (-1,1):
        x = 1.936*s
        g.block((x,12.025,z),(.307,1.111,1.65),'haze',.075,'light',.037)
        for j in range(5):
            g.box((x+s*.154,11.749+j*.113,z),(.031,.069,1.124),'rail')
        g.rod((x-.68*s,11.394,z),(x+.031*s,11.758,z),.151,'steel',8)
        for offset in (-.72,.73):
            g.beam((x-.15*s,11.48,z+offset),(x+.166*s,12.44,z+offset),.109,.12,'light')


def _walls(g):
    from orlan_hull import deck
    # Match the shell's diagonals even at the angled joins. A small inward
    # offset puts the wall paint clear of the red deck surface underneath.
    sections = (70.,70.1,71.,72.08,73.,75.,77.,78.23,79.,79.67)
    rows = [np.array(_row(z)) for z in sections]
    for a,b in zip(rows,rows[1:]):
        for j in range(7):
            for tri in _strip(a,b,j):
                face = np.array(tri)
                if np.ptp(face[:,1]) < .2:
                    continue
                face[:,1] += .029
                face[:,2] -= .019
                face[:,0] -= np.sign(face[:,0])*.025
                g.face(face,'haze')
    for s in (-1,1):
        lip,foot = (0,1) if s<0 else (-1,-2)
        for a,b in zip(rows[1:],rows[2:]):
            g.beam(a[lip],b[lip],.213,.146,'light')
            g.beam(a[foot],b[foot],.139,.137,'steel')
        for p in rows[2:-2]:
            g.beam(p[foot],p[lip],.133,.138,'light')
        g.rail([row[lip]+[.109*s,0,0] for row in rows[1:]],'light',.892,2.1,.027)
        # Outline the recessed centre of the transverse wall.
        last = rows[-1]
        g.beam(last[lip],last[3 if s<0 else 4],.155,.146,'light')
        a,b = rows[-3],rows[-2]
        for p,q in ((a[foot], a[2 if s<0 else 5]), (a[2 if s<0 else 5], b[3 if s<0 else 4]),
                    (b[3 if s<0 else 4], last[3 if s<0 else 4])):
            g.beam(p,q,.121,.155,'steel')
    g.beam(rows[-2][3],rows[-2][4],.091,.127,'steel')
    g.beam(rows[-1][3],rows[-1][4],.195,.145,'light')

    # Short V-shaped spray deflector at the foot of the well.
    for s in (-1,1):
        def rim(x,z):
            return [(s*x,deck(z)-.055,z-.372), (s*x,deck(z)-.055,z+.354),
                    (s*x,11.138,z+.264), (s*x,11.138,z-.27)]
        g.loft(rim(0,69.479),rim(3.783,67.962),'haze','light',False)
        def coping(x,z):
            return [(s*x,y,z+v) for y,v in ((11.119,-.314),(11.119,.314),
                                              (11.182,.314),(11.182,-.314))]
        g.loft(coping(0,69.479),coping(3.79,67.962),'light',bottom=False)
        for u in (.27,.55,.84):
            z = 69.479-u*1.517
            g.beam((s*3.783*u,deck(z)-.006,z-.697),
                   (s*3.783*u,11.086,z-.267),.097,.086,'steel')


def _platform(g):
    """A low raised deck with chamfered shoulders ahead of the recess."""
    from orlan_hull import deck
    def rim(y,t,z):
        x = 5.761-t
        return [(-x+.387,y,z+t), (-x,y,z+.387+t), (-x,y,88.43-t),
                (-x+.72,y,89.146-t), (x-.72,y,89.146-t),
                (x,y,88.43-t),(x,y,z+.387+t),(x-.387,y,z+t)]
    def up(points):
        return [(x,y+deck(z),z) for x,y,z in points]
    g.loft(up(rim(-.102,0,79.688)),up(rim(.514,.181,79.688)),'haze','steel',False)
    g.loft(up(rim(.49,.16,79.688)),up(rim(.591,.16,79.688)),'light','#914d40',False)
    for s in (-1,1):
        for x in (2.116,5.291):
            g.beam((s*x,deck(80)+.602,80.), (s*x,deck(88.45)+.602,88.45),
                   .041,.053,'#643b32')
        for j in range(4):
            z = 80.69+j*2.114
            x = s*5.684
            g.beam((x,deck(z)+.014,z), (x-s*.106,deck(z)+.513,z),.084,.093,'light')
        for z in (80.53,82.64,84.75,86.86,88.4):
            g.box((s*3.694,deck(z)+.612,z),(3.211,.035,.038),'#643b32')
    for z in (80.67,88.59):
        g.box((0,deck(z)+.611,z),(4.25,.04,.052),'#643b32')


def build(g):
    g.group('Orlan structure Forewell')
    _walls(g)
    _platform(g)
    _covers(g)
