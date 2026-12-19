"""Shared Prj.956 / Prj.1164 cosmetic art in the local pitch frame.

The front and rear pieces share the same drawing. 's' is +1 at the bow and
-1 at the stern. All geometry belongs to the current Draw group.
"""
from math import cos, sin, tau

import numpy as np
from tico_draw import circle, unit

X, Y, Z = np.eye(3)
GREY = '#7c8e97'
SLATE = '#697d88'
SILVER = '#91a0a5'

# Offsets in CWNP display coordinates. The two OBJ profiles have the same
# projection but slightly different centring. Use their mean on all instances.
DISPLAY_FACE = 1.8906
DRUM = 1.34
PITCH_Z = DISPLAY_FACE - DRUM
TIP = DRUM + 6.4584
CHEEK_Z = DISPLAY_FACE + .7383


def _drum(g, p, right, forward):
    # Three shallow painted courses, integrated into the skin rather than
    # laid over it. The two dark shoulders follow the same profile.
    seams = (-.752, .472, .806)
    angles = sorted([tau*i/48 for i in range(-24,24)] +
                    [t+d for t in seams for d in (-.005,.005)])
    radial = np.array([cos(t)*forward + sin(t)*Y for t in angles])
    profile = [(-.858,1.303),(-.833,DRUM),(-.793,DRUM),
               (.793,DRUM),(.833,DRUM),(.858,1.303)]
    rows = [p+x*right+r*radial for x,r in profile]
    for j,c in enumerate(('steel','rail',SILVER,'rail','steel')):
        x,r = profile[j]
        dx,dr = profile[j+1][0]-x,profile[j+1][1]-r
        normals = np.array([unit(u*dx-right*dr) for u in radial])
        lo,hi = rows[j:j+2]
        for k,t in enumerate(angles):
            color = GREY if j==2 and any(abs(t-a-.005)<1.e-6 for a in seams) else c
            g.put((lo[k-1],hi[k-1],hi[k]),color,normals[[k-1,k-1,k]])
            g.put((lo[k-1],hi[k],lo[k]),color,normals[[k-1,k,k]])
    g.face(rows[0],'rail',-right)
    g.face(rows[-1],'rail',right)


def _pads(g, o, right, forward):
    # Round-ended oblong trim with a broad lip and a recessed lower button.
    angles = [tau*i/20 for i in range(11)] + [tau*i/20 for i in range(10,21)]
    radial = np.array([cos(t)*right+sin(t)*Y for t in angles])
    centres = np.array([o+Y*(.026 if i<11 else -.364) for i in range(len(angles))])
    steps = [(1.078,.354),(1.376,.354),(1.453,.332),(1.473,.305)]
    slices = [centres + d*forward + radial*r for d,r in steps]
    for j,c in enumerate(('charcoal','rail','steel')):
        a,b = slices[j:j+2]
        d,r = steps[j]
        normals = np.array([unit(n*(steps[j+1][0]-d)+forward*(r-steps[j+1][1]))
                            for n in radial])
        for k in range(len(a)):
            g.put((a[k-1],a[k],b[k]),c,normals[[k-1,k,k]])
            g.put((a[k-1],b[k],b[k-1]),c,normals[[k-1,k,k-1]])
    g.face(slices[-1],'rail',forward)
    q = o-.465*Y
    for a,b,r,t,c in [(1.471,1.523,.174,.174,'charcoal'),
                      (1.523,1.549,.174,.149,'steel'),
                      (1.549,1.739,.149,.147,SLATE),
                      (1.739,1.757,.147,.131,'light'),
                      (1.757,1.774,.131,.117,'steel')]:
        g.rod(q+a*forward,q+b*forward,r,c,16,t,caps=False)
    g.face(q+1.774*forward+.117*circle(forward,16),SLATE,forward)
    g.rod(q+1.773*forward,q+1.796*forward,.073,GREY,10,.065)


def _tube(g,o,forward):
    for a,b,r,t,c in [
        (1.471,1.536,.294,.294,'charcoal'),(1.536,1.566,.294,.277,'steel'),
        (1.566,1.647,.277,.277,SLATE),(1.647,1.697,.277,.241,GREY),
        (1.697,3.5031,.241,.234,GREY),(3.5031,3.5381,.234,.252,'steel'),
        (3.5381,3.6082,.252,.252,SLATE),(3.6082,3.7522,.252,.252,GREY),
        (3.7522,3.8121,.252,.221,'steel'),(3.8121,3.8482,.221,.173,'rail'),
        (3.8482,7.2344,.173,.162,GREY),(7.2344,7.2704,.162,.179,'steel'),
        (7.2704,7.3274,.179,.179,SLATE),(7.3274,7.3554,.179,.193,'steel'),
        (7.3554,7.7264,.193,.193,SLATE),(7.7264,7.7534,.193,.199,'steel'),
        (7.7534,7.7754,.199,.199,GREY),(7.7754,TIP,.199,.181,'light')]:
        g.rod(o+a*forward,o+b*forward,r,c,22,t,caps=False)
    # Continuous open rim, bevel, inset wall and a dark back face.
    ring = circle(forward,22)
    edges = [o+d*forward+r*ring for d,r in
             ((TIP,.181),(TIP,.118),(7.7764,.105),(7.4964,.105))]
    for j,c in enumerate(('steel','rail','black')):
        a,b = edges[j:j+2]
        for k in range(len(a)):
            g.face((a[k-1],a[k],b[k],b[k-1]),c)
    g.face(edges[-1],'black',forward)


def _loop(g,points,side):
    # Smooth, continuous U-shaped sweep. Keep each cross section orthogonal
    # to the curve instead of joining short capped cylinders at the bends.
    def arc(a,b,c,d):
        for t in np.linspace(0.,1.,9):
            u = 1.-t
            centre = a*u**3 + 3*b*t*u*u + 3*c*u*t*t + d*t**3
            tangent = unit((b-a)*u*u + 2*(c-b)*u*t + (d-c)*t*t)
            n = unit(np.cross(tangent,side))
            m = np.cross(n,tangent)
            normals = np.array([cos(tau*i/8)*m+sin(tau*i/8)*n for i in range(8)])
            yield centre+.038*normals,normals
    sections = list(arc(*points[:4]))+list(arc(*points[3:]))[1:]
    for (a,na),(b,nb) in zip(sections,sections[1:]):
        for j in range(len(a)):
            g.put((a[j-1],a[j],b[j]),'rubber',(na[j-1],na[j],nb[j]))
            g.put((a[j-1],b[j],b[j-1]),'rubber',(na[j-1],nb[j],nb[j-1]))


def _trim(g,o,side,forward):
    def at(x,y,z):
        return o+x*side+y*Y+z*forward
    # A short raised bead and two squared brackets on the thicker section.
    a,b = at(.253,.051,1.747),at(.253,.051,3.4722)
    g.rod(a,b,.026,SLATE,8)
    for d in (1.786,3.4252):
        g.box(at(.244,.05,d),(.093,.083,.061),'steel')
    # Detail under the outer flank. The flexible portion occupies only the
    # first half of the slim section. A straight pale return follows the side.
    g.box(at(.121,-.127,3.9791),(.144,.116,.127),'steel')
    g.rod(at(.155,-.138,3.9942),at(.187,-.211,4.0252),.061,'rail',10,.052)
    path=[at(*v) for v in (
        (.176,-.182,4.0102),(.23,-.403,4.1183),(.267,-.52,4.3234),
        (.263,-.52,4.7267),(.259,-.52,5.1664),(.199,-.118,5.3103),
        (.188,-.118,5.668))]
    _loop(g,path,side)
    g.rod(at(.188,-.118,5.628),at(.188,-.118,5.726),.049,'rail',10,.046)
    g.rod(at(.188,-.118,5.724),at(.188,-.118,7.2304),.034,'light',10)
    for d,r in ((3.9782,.174),(5.847,.168),(6.791,.165)):
        for start,end,a,b,c in ((-.046,-.034,r-.005,r+.014,'steel'),
                                 (-.034,.034,r+.014,r+.014,SLATE),
                                 (.034,.046,r+.014,r-.005,'steel')):
            g.rod(o+(d+start)*forward,o+(d+end)*forward,a,c,16,b,caps=False)
        if d>5.48:
            g.beam(at(.113,-.069,d),at(.226,-.139,d),.077,.063,'steel')
            g.rod(at(.188,-.118,d-.041),at(.188,-.118,d+.041),.045,SLATE,9)
    g.block(at(.162,-.106,7.2254),(.149,.132,.231),SLATE,.021,'steel')
    g.box(at(.232,-.108,7.2254),(.025,.081,.152),GREY)


def insert(g,p,s):
    """Populate one moving mesh, retaining the supplied TC01 group and pivot."""
    p = np.asarray(p,float)
    right,forward = s*X,s*Z
    _drum(g,p,right,forward)
    for hand in (-1,1):
        side = hand*right
        o = p+.475*side
        _pads(g,o,right,forward)
        _tube(g,o,forward)
        _trim(g,o,side,forward)
