"""Deck miniature for Prj. 956. Draw the two display poses in ship space.

The shared CWSP artwork is attached by the game. Keep the two leaves separate
from the curved cover, the round lower pedestal and the moving upper gallery.
"""
from math import cos, sin, tau

import numpy as np
from tico_draw import circle

Y = np.array((0., 1., 0.))
X = np.array((1., 0., 0.))
PLATE = '#96a6b0'
RIM = '#778995'
SHADOW = '#56616a'
TRIM = '#975344'
PITCH = 3.12


def _ring(g, p, a, ra, b, rb, c, shift=(0., 0., 0.), inward=False):
    """Strip between parallel rings. Off-axis centres allow an open turntable."""
    ring = circle(Y, 40)
    start = p + a*Y + ra*ring
    end = p + b*Y + rb*ring + shift
    for j in range(len(ring)):
        if a == b:
            g.face([start[j-1],start[j],end[j],end[j-1]], c,
                   Y if ra > rb else -Y)
        else:
            assert not np.any(shift)
            sign = -1 if inward else 1
            normal = sign*(ring+Y*((ra-rb)/(b-a)))
            normal /= np.linalg.norm(normal,axis=1)[:,None]
            k,l = (j-1,j) if (b-a)*sign > 0 else (j,j-1)
            g.put([start[k],start[l],end[l]], c, normal[[k,l,l]])
            g.put([start[k],end[l],end[k]], c, normal[[k,l,k]])


def _pedestal(g, i, home, deck, forward):
    g.group('Uragan base '+str(i),(0.,deck,home[2]))
    foot = deck - home[1] - .07
    # Open at the centre for the off-axis shadow well in any azimuth pose.
    _ring(g,home,foot,1.827,-.112,1.774,'haze')
    _ring(g,home,-.112,1.774,-.112,1.878,'steel')
    _ring(g,home,-.112,1.878,-.062,1.878,RIM)
    _ring(g,home,-.062,1.878,-.062,1.578,TRIM)
    _ring(g,home,-.062,1.578,.02,1.578,'charcoal')
    _ring(g,home,.02,1.578,.02,1.30,'rail')
    _ring(g,home,.02,1.30,foot,1.30,'deck',inward=True)
    for d in circle(Y,16):
        p = home + d*1.729 - .062*Y
        g.rod(p,p+.041*Y,.049,'light',6,caps=True)
    g.group('Uragan mount '+str(i),home)
    offset = .77*forward
    mouth = home + offset
    # Leave an uninterrupted horizontal pocket inside the bezel for both
    # sliding leaves. Its floor and ceiling have matching circular apertures.
    _ring(g,home,.013,1.52,.045,1.552,'steel')
    _ring(g,home,.045,1.552,.282,1.552,'haze')
    _ring(g,home,.282,1.552,.307,1.594,'light')
    _ring(g,home,.307,1.594,.424,1.594,'haze')
    _ring(g,home,.424,1.594,.46,1.564,PLATE)
    _ring(g,home,.46,1.564,.46,.54,'light',offset)
    _ring(g,mouth,.46,.54,.46,.491,'steel')
    _ring(g,mouth,.46,.491,.438,.484,'silver',inward=True)
    _ring(g,home,.438,1.565,.438,.484,'steel',offset)
    _ring(g,home,.33,1.583,.33,.484,'charcoal',offset)
    _ring(g,mouth,.33,.484,.028,.484,'rubber',inward=True)
    for d in circle(Y,12):
        q = mouth + .517*d + .46*Y
        g.rod(q,q+.008*Y,.011,'charcoal',6)

    for j,side in enumerate((-1,1)):
        a = mouth + .384*Y + .251*side*X
        g.group(f'Uragan door {i} {j}',a)
        outline=[(0,-.506),(.35,-.506),(.502,-.354),(.502,.354),(.35,.506),(0,.506)]
        rim=np.array([mouth+(.384-.028)*Y+x*side*X+z*forward for x,z in outline])
        g.loft(rim,rim+.056*Y,'rail','steel')
        inset=a+.033*Y+(rim-(a-.028*Y))*.96
        g.loft(inset-.008*Y,inset+.008*Y,PLATE,'light')
        for d in (-1,1):
            q = a+.041*Y+.295*d*forward
            g.box(q,(.314,.001,.022),RIM)
        g.box(a+.041*Y-.222*side*X,(.018,.001,.885),'steel')
    g.group('Uragan mount '+str(i),home)


def _plate(g,p,x,z,outline,thickness,color,outer=None):
    """Profile in height and length, extruded across the hull."""
    edge = np.array([p+Y*h+z*d for h,d in outline])
    g.loft(edge,edge+thickness*x,color,outer)


def _cabinet(g,p,x,z):
    # Large tapered hatch with clipped corners, seams, clasp and hinge pair.
    shape = [(-2.51,-.742),(-2.514,.526),(-2.456,.606),(-.987,.333),
             (-.921,.26),(-.921,-.42),(-.979,-.49),(-2.434,-.801)]
    _plate(g,p+.987*x,x,z,shape,.024,'rail')
    inset = [(-1.73+(h+1.73)*.965,-.09+(d+.09)*.957) for h,d in shape]
    _plate(g,p+1.01*x,x,z,inset,.027,RIM,'light')
    for h in (-2.333,-1.108):
        q = p+1.046*x+h*Y+(-.46 if h > -1.5 else -.677)*z
        g.box(q,(.039,.091,.102),'steel')
        g.rod(q-.053*Y,q+.052*Y,.022,'silver',7)
        g.rod(q-.053*Y,q-.029*Y,.023,'rust',7)
    a = p+1.041*x-1.727*Y+.315*z
    g.rod(a,a+.045*x,.091,'steel',10,.082)
    g.rod(a+.044*x,a+.061*x,.066,'light',10)
    g.beam(a+.071*x,a+.082*x-.16*z,.03,.032,'rail')
    # A ladder follows the sloped aft edge, with return bends at both ends.
    for d in (-.312,.029):
        a = p + x*1.132 -2.47*Y + z*(-.693+d)
        b = p + x*1.132 -.712*Y + z*(-.427+d)
        for q in (a,b):
            g.rod(q-.156*x,q,.019,'steel',6)
        g.rod(a,b,.019,'silver',6)
    for h in np.linspace(-2.448,-.738,6):
        q = p+1.132*x+h*Y+z*(-.693+(h+2.47)*.151)
        g.rod(q-.332*z,q+.044*z,.018,'steel',6)


def _gallery(g,p,x,z):
    # Narrow walkways on both sides, with an open centre and rounded corners.
    plan=[(.595,-1.146), (1.182,-1.146), (1.528,-.98), (1.732,-.618),
          (1.785,-.127),(1.72,.414),(1.511,.831),(1.145,1.079),(.642,1.079)]
    def at(a,b):
        return p+a*x+b*z-.612*Y
    border=[at(a,b) for a,b in plan]
    for j,(a,b) in enumerate(zip(border,border[1:])):
        g.beam(a,b,.047,.075,RIM)
    g.beam(border[-1],border[0],.053,.066,'steel')
    # Grated floor is deliberately modelled with gaps, visible from underneath.
    for d in np.linspace(-1.09,1.021,19):
        extent=np.interp(d,[b for a,b in plan],[a for a,b in plan])
        g.beam(at(.628,d),at(extent,d),.062,.034,'steel')
    for d in (-.694,.011,.59):
        extent=np.interp(d,[b for a,b in plan],[a for a,b in plan])
        g.beam(at(.945,d)-.061*Y,at(extent-.028,d)-.044*Y,.045,.066,RIM)
    # Open landing at the ladder. A brighter edge makes the rails legible.
    for path in (border[:2],border[2:]):
        for a in path:
            g.rod(a,a+.887*Y,.016,'silver',6,caps=False)
        for a,b in zip(path,path[1:]):
            for h in (.405,.881):
                g.rod(a+h*Y,b+h*Y,.014 if h<.5 else .019,
                      'light' if h<.5 else 'silver',6,caps=False)
    for d in (-.686,.481):
        g.beam(at(.92,d)-.307*Y,at(1.43,d)-.057*Y,.043,.046,RIM)


def _side(g,p,x,z):
    # Two independent tapered cheeks stand clear of the entire display arc.
    contour=[(-2.666,-1.),(-2.666,.882),(-.541,.479),
             (-.197,.427),(-.137,-.475),(-.51,-.615)]
    _plate(g,p+.554*x,x,z,contour,.441,'haze',PLATE)
    g.block(p+.763*x-2.607*Y-.069*z,(.517,.099,1.963),RIM,.067,'light')
    for d0,d1 in ((-.963,-.597),(.848,.449)):
        g.beam(p+x*.989-2.557*Y+z*d0,p+x*.989-.626*Y+z*d1,.041,.046,'light')
    _cabinet(g,p,x,z)
    _gallery(g,p,x,z)
    # Side head, island and hinged cover. The centre remains open at all angles.
    g.rod(p+.509*x,p+1.022*x,.497,'haze',20)
    g.rod(p+1.018*x,p+1.071*x,.505,RIM,20,.476)
    g.rod(p+1.069*x,p+1.194*x,.476,'light',20,.439)
    g.rod(p+1.193*x,p+1.222*x,.36,'rail',20,.374)
    q=p+1.264*x
    shape=[(-.411,-.346),(-.411,.327),(-.342,.393),(.347,.393),
           (.412,.324),(.412,-.343),(.346,-.401),(-.35,-.401)]
    _plate(g,q-.074*x,x,z,shape,.063,'steel','haze')
    _plate(g,q-.014*x,x,z,[(h*.953,d*.952) for h,d in shape],.04,PLATE,'light')
    for h in (-.294,.29):
        for d in (-.282,.282):
            a=q+x*.025+h*Y+d*z
            g.rod(a,a+x*.017,.028,'rail',6)
            g.rod(a+x*.016,a+x*.023,.017,'rust',6)
    for d in (-.132,.132):
        a=q+.026*x+.212*Y+z*d
        g.beam(a,a+.057*x,.023,.023,'steel')
    a=q+.083*x+.212*Y
    g.beam(a-.143*z,a+.143*z,.024,.021,'steel')
    # Top return handle, two small hinge straps and raised end on the gallery.
    a=p+.826*x+.518*Y
    for d in (-.163,.163):
        g.rod(a+d*z-.052*Y,a+d*z+.042*Y,.019,'steel',6)
    g.rod(a-.17*z+.039*Y,a+.17*z+.039*Y,.019,'rail',6)
    for h in (-.245,.213):
        q=p+1.255*x+.399*z+h*Y
        g.rod(q-.057*Y,q+.057*Y,.026,'steel',7)
    g.rod(p+.414*x,p+.528*x,.241,'steel',16)
    g.rod(p+.435*x,p+.474*x,.258,'charcoal',16)


def _upper(g,p,z):
    # Shallow trapezoid, long pale top and a short dark strip under the beam.
    # Limit the middle strip's width so the borrowed CWSP mesh can pass below.
    side=[(-.295,-1.311),(-.312,.236),(-.178,1.136),
          (.207,1.681),(.347,1.665),(.352,-1.516),(.133,-1.554)]
    _plate(g,p-.292*X,X,z,side,.584,'haze','light')
    g.block(p+.35*Y+.075*z,(.611,.043,3.187),RIM,.038,PLATE)
    g.block(p+.381*Y+.075*z,(.562,.028,3.094),'light',.031,'silver')
    g.rod(p-.411*X,p+.411*X,.269,'steel',20)
    for sign in (-1,1):
        x=sign*X
        g.rod(p+x*.29,p+x*.352,.325,PLATE,18)
        g.rod(p+x*.35,p+x*.369,.257,'rail',18)
        # Discreet edge strips, top panel breaks and a few small red details.
        g.box(p+x*.216+.397*Y+.075*z,(.022,.013,2.966),'steel')
        for d in (-.944,.729,1.219):
            q=p+x*.303+.114*Y+d*z
            g.box(q,(.045,.158,.09),'steel')
            g.box(q+.027*x,(.024,.115,.063),'light')
            g.rod(q+.039*x-.056*Y,q+.064*x-.056*Y,.022,'rust',6)
        g.beam(p+x*.307-.136*Y+.297*z,p+x*.307+.28*Y+1.036*z,.042,.045,PLATE)
        for d in (-1.124,.935):
            a=p+x*.308+.304*Y+z*d
            g.rod(a,a+.078*Y,.015,'steel',5)
            g.rod(a+.077*Y,a+.075*z+.077*Y,.015,'steel',5)
        for d in (-1.32,-.712,.738):
            q=p+x*.301+.243*Y+z*d
            g.rod(q,q+.023*x,.024,'rail',6)
    for d in (-1.076,-.849,.665,1.368):
        g.box(p+.396*Y+d*z,(.526,.006,.014),RIM)
    # Narrow contact pads beneath the suspended model. No full-width axle
    # crosses its path while the display slides into view in the vertical pose.
    g.block(p-.328*Y-.225*z,(.172,.076,2.049),'steel',.021,'rail')
    for d in (-.899,.139,.806):
        q = p+z*d
        g.block(q-.414*Y,(.137,.128,.241),RIM,.014)
        g.block(q-.513*Y,(.092,.071,.202),'rail',.011)
        g.block(q-.558*Y,(.093,.019,.213),'charcoal',.009)
    g.box(p+.199*Y-1.543*z,(.251,.088,.035),'rail')
    g.box(p+.199*Y-1.563*z,(.124,.046,.013),'red')


def build(g,i,y,z,deck):
    home=np.array((0.,y,z))
    forward=np.array((0.,0.,-1. if i else 1.))
    pivot=home+PITCH*Y
    _pedestal(g,i,home,deck,forward)
    for sign in (-1,1):
        _side(g,pivot,X*sign,forward)
    g.group('Uragan arm '+str(i),pivot)
    _upper(g,pivot,forward)
