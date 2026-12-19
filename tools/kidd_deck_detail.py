"""Original weather-deck fittings for DDG-993, in the ship model's metre datum."""
import math

import numpy as np

import kidd_hull as hull
from tico_draw import unit


# Open fairleads pass the mooring lines over the side amid gaps in the lifelines.
FAIRLEADS = (-80.1, -70.9, 48.8, 63.1, 73.1)


def oval_link(g, centre, long_axis, short_axis, length, width, thickness, color):
    """Octagonal oval, with diamond-section iron. All links share the deck material."""
    a, b = unit(np.array(long_axis)), unit(np.array(short_axis))
    normal = unit(np.cross(a, b))
    rings = []
    for i in range(8):
        t = i * math.tau / 8
        pt = centre + length * math.cos(t) * a + width * math.sin(t) * b
        outer = unit(math.cos(t) * a / length + math.sin(t) * b / width)
        rings.append([pt + thickness * d for d in (outer, normal, -outer, -normal)])
    for i in range(len(rings)):
        for j in range(4):
            q = rings[i-1][j-1], rings[i][j-1], rings[i][j], rings[i-1][j]
            g.face(q, color)


def axial(g, x, y, z, stations, colors, n=10):
    """Stepped round castings along the transverse axis."""
    for i, ((a, ra), (b, rb)) in enumerate(zip(stations, stations[1:])):
        g.rod((x+a, y, z), (x+b, y, z), ra, colors[i], n, rb,
              caps=(i == 0 or i == len(stations)-2))


def deck_points(g, centre_x, z):
    """The deck plates follow the local sheer under heavy machinery."""
    height = hull.deck(z)
    g.block((centre_x, height+.065, z), (1.84,.14,2.52), 'steel', .12, 'haze')
    return height


def bow_station(g, sign):
    z = 67.25
    x = sign*1.45
    y = deck_points(g, x, z)
    for dx in (-.58,.58):
        g.block((x+dx,y+.29,z),(.23,.48,1.22),'haze',.09,'light',.035)
    h = y+.63
    axial(g, x,h,z,
          [(-.86,.24),(-.74,.35),(-.66,.25),(-.35,.24),(-.29,.50),(-.21,.53),
           (-.14,.39),(.14,.39),(.21,.53),(.29,.50),(.35,.24),(.64,.24),(.72,.35),(.85,.29)],
          ['steel','haze','steel','haze','steel','steel','charcoal','steel','light','haze','steel','haze','steel'],12)
    # Gear casing and ventilated electric motor on the after end of the bed.
    g.block((x,y+.40,z-.62),(1.00,.68,.49),'haze',.16,'light',.08)
    g.rod((x,y+.37,z-.98),(x,y+.37,z-1.64),.25,'steel',10)
    for dz in (-1.04,-1.20,-1.36,-1.52):
        g.rod((x,y+.37,z+dz),(x,y+.37,z+dz-.055),.286,'haze',10)
    floor=hull.deck(z-1.38)
    g.block((x,(floor+y+.20)*.5,z-1.38),(.65,y+.20-floor+.035,.63),'haze',.06)

    drum_z=z
    def cable_x(p):
        return sign*(1.45-.74*(p-drum_z)/(80.8-drum_z))
    def cable_y(p):
        return hull.deck(p)+.145+.85*math.exp(-max(p-drum_z,0)/.85)
    # Alternating links give the chain a distinct silhouette even when viewed
    # edge-on. The upper half-wrap leaves the drum on a tangent.
    start,end=67.23,80.8
    for i,p in enumerate(np.linspace(start,end,40)):
        q=np.array((cable_x(p),cable_y(p),p))
        tangent=unit(np.array((cable_x(p+.02),cable_y(p+.02),p+.02))-q)
        across=unit(np.cross((0,1,0),tangent))
        vertical=unit(np.cross(tangent,across))
        oval_link(g,q,tangent,across if i%2 else .25*across+.97*vertical,
                  .237,.093,.027,'charcoal' if i%2 else 'rail')

    z=72.6
    x=cable_x(z); y=hull.deck(z)
    g.block((x,y+.055,z),(.65,.12,.92),'haze',.06,'steel')
    for s in (-1,1):
        g.beam((x+s*.255,y+.08,z-.34),(x+s*.255,y+.38,z+.23),.095,.13,'steel')
    g.rod((x-.325,y+.37,z+.21),(x+.325,y+.37,z+.21),.074,'haze',8)
    z=80.8; x=cable_x(z); y=hull.deck(z)
    centre=np.array((x,y+.083,z))
    g.rod((x,y+.052,z),(x,y+.068,z),.241,'black',12)
    oval_link(g,centre,(0,0,1),(1,0,0),.38,.235,.061,'steel')


def chock(g,x,y,z):
    # Closed, open-centred cast chock, with opposing forward and after horns.
    g.block((x,y+.08,z),(.49,.16,.98),'haze',.10,'light')
    g.rod((x,y+.20,z-.31),(x,y+.20,z+.31),.103,'steel',8,caps=False)
    for d in (-1,1):
        a,b,c=(x,y+.18,z+d*.33),(x,y+.54,z+d*.28),(x,y+.60,z+d*.045)
        g.rod(a,b,.12,'haze',8,.085)
        g.rod(b,c,.085,'light',8,.063)


def quarterdeck(g,sign):
    z=-81.2; x=sign*2.15; y=hull.deck(z)
    g.block((x,y+.09,z),(1.96,.18,1.70),'haze',.13,'steel')
    for s in (-1,1):
        g.block((x+s*.72,y+.38,z),(.18,.61,1.04),'haze',.07,'light',.065)
    axial(g,x,y+.66,z,[(-.89,.16),(-.70,.16),(-.64,.52),(-.55,.52),
                       (-.51,.355),(.51,.355),(.55,.52),(.64,.52),(.70,.16),(.89,.16)],
          ['steel','steel','light','steel','tan','steel','light','steel','steel'],14)
    # Visible wraps are shallow ridges on a solid reel, not floating wire hoops.
    for dx in np.linspace(-.44,.44,9):
        g.rod((x+dx-.015,y+.66,z),(x+dx+.017,y+.66,z),.369,'brass',10,caps=False)
    g.block((x,y+.30,z+.63),(1.08,.41,.38),'haze',.08,'light')
    g.rod((x-.69,y+.37,z+.58),(x-.44,y+.37,z+.58),.21,'steel',10)


def boat_access(g,sign):
    # A fixed, inboard companionway reaches the forward lip of each boat gallery.
    x=sign*5.60
    low = np.array((x,hull.deck(-4.65)+.03,-4.65))
    high = np.array((x,10.05,-7.65))
    for side in (-1,1):
        edge=np.array((side*.38,0,0))
        g.beam(low+edge,high+edge,.072,.10,'steel')
        for t in (0.,.50,1.):
            p=low+t*(high-low)+edge
            g.rod(p,p+(0,.86,0),.033,'haze',6,caps=False)
        g.rod(low+edge+(0,.86,0), high+edge+(0,.86,0),.037,'light',6)
    for t in np.linspace(.075,.96,12):
        g.box(low+t*(high-low),(.79,.07,.29),'light')


def build(g):
    for sign,label in [(-1,'port'),(1,'starboard')]:
        g.group('Kidd anchor gear '+label)
        bow_station(g,sign)
        g.group('Kidd quarterdeck winch '+label)
        quarterdeck(g,sign)
        # Combine each chock with the corresponding local hull-side rail for
        # rendering and for staying with the correct compartment when detached.
        for z,group in zip(FAIRLEADS,(0,0,7,8,9)):
            g.group(f'Deck rail {label} {group}')
            x = sign*(hull.side(z)-.31)
            chock(g,x,hull.deck(z),z)
        g.group('Kidd boat gallery access '+label)
        boat_access(g,sign)
    g.group('Kidd transom towing bitts')
    z=-84.15; h=hull.deck(z)
    g.block((0,h+.075,z),(2.0,.15,.86),'steel',.12,'haze')
    for x in (-.61,.61):
        g.rod((x,h+.11,z),(x,h+.92,z),.225,'haze',12,.195)
        g.rod((x,h+.92,z),(x,h+1.00,z),.25,'steel',12)
    g.rod((-.79,h+.69,z),(.79,h+.69,z),.106,'steel',12)
