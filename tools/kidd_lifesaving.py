"""Boat stowage, raft stations and folding flight-deck nets for Kidd's exterior."""
from math import cos, sin, tau

import numpy as np


def raft(g, side, height, station):
    # The capsule seam, webbing, data plate and compressed end covers sit on
    # a shared side rack. The caps have a flattened shoulder and moulded rim.
    x = side * 6.93
    def point(z):
        return (x, height, station + z)
    for a, b, r0, r1, colour in (
        (-.99, -.95, .18, .27, 'light'),
        (-.95, -.81, .27, .355, 'cream'),
        (-.81, -.72, .355, .366, 'white'),
        (-.72, .72, .357, .357, 'white'),
        (.72, .81, .366, .355, 'white'),
        (.81, .95, .355, .27, 'cream'),
        (.95, .99, .27, .18, 'light'),
    ):
        g.rod(point(a), point(b), r0, colour, 12, r1, caps=a == -.99 or b == .99)
    g.rod(point(-.041), point(.041), .371, 'light', 12, caps=False)
    for dz in (-.54, .54):
        g.rod(point(dz-.041), point(dz+.041), .369, 'steel', 12, caps=False)
        g.box((x+side*.36, height-.05, station+dz), (.06, .147, .13), 'rail')
    g.box((x+side*.354, height+.004, station+.26), (.017, .14, .21), 'haze')
    g.box((x+side*.365, height+.026, station+.26), (.012, .036, .165), 'white')


def raft_station(g, side, name):
    g.group('Raft station ' + name)
    for z in (14.1, 16.65):
        for dz in (-.55, .55):
            zz = z+dz
            g.beam((side*6.19, 10.83, zz), (side*7.23, 10.83, zz), .09, .12, 'haze')
            g.beam((side*6.20, 10.31, zz), (side*7.16, 10.79, zz), .09, .10, 'steel')
            g.beam((side*6.64, 10.86, zz), (side*6.64, 11.74, zz), .07, .08, 'haze')
            g.beam((side*6.63, 11.73, zz), (side*7.25, 11.73, zz), .07, .10, 'steel')
            g.beam((side*7.22, 10.84, zz), (side*7.30, 11.04, zz), .07, .09, 'haze')
        for height in (11.24, 12.13):
            raft(g, side, height, z)


def life_ring(g, x, y, z, side):
    # Alternating painted bands follow the torus instead of using flat discs.
    center = np.array((x, y, z))
    around, tube = 24, 6
    def vertex(i, j):
        angle, roll = tau*i/around, tau*j/tube
        ray = np.array((0., cos(angle), sin(angle)))
        normal = ray*cos(roll) + np.array((sin(roll), 0., 0.))
        return center+.32*ray+.101*normal, normal
    for i in range(around):
        colour = 'cream' if i % 6 in (0, 1) else 'orange'
        for j in range(tube):
            quad = [vertex(a,b) for a,b in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
            for idx in ((0,1,2),(0,2,3)):
                xyz, normals = zip(*(quad[k] for k in idx))
                g.put(xyz, colour, normals)
    g.ring(center + np.array((side*.022, .01, 0.)), .45, .012, 'tan', 16, (1,0,0), 4)
    for dz in (-.20,.20):
        g.box((x-side*.094, y-.34, z+dz), (.21, .14, .075), 'steel')


def boats(g, side, label):
    g.group('Launch fittings ' + label)
    x, z = 6.32*side, -10.03 + (.30 if side > 0 else 0.)
    # Each launch gets its own perimeter rubbing strip and a pair of fenders.
    outline = [(-.45,.22,-.5),(-.86,.05,-.36),(-1.,0.,-.12),(-.88,.06,.24),
               (-.51,.19,.41),(0,.39,.5),(.51,.19,.41),(.88,.06,.24),
               (1.,0.,-.12),(.86,.05,-.36),(.45,.22,-.5)]
    gunwale = [(x+u*1.17, 11.69+h, z+v*8.27) for u,h,v in outline]
    for a,b in zip(gunwale, gunwale[1:]+gunwale[:1]):
        g.rod(a,b,.055,'rubber',6,caps=False)
    for dz, spread in ((-1.6,1.02),(.9,1.09)):
        xx=x+side*spread
        g.rod((xx,11.38,z+dz), (xx+side*.06,11.62,z+dz+.05), .097, 'cream', 8, .10)
        g.rod((xx+side*.06,11.62,z+dz+.05), (xx+side*.02,11.79,z+dz+.1), .018, 'tan', 5)
    if side>0:
        # Framing for the existing dark glazed band of the enclosed launch.
        for dz in (-.59,.05,.69):
            for sx in (-1,1):
                g.box((x+sx*.756,12.62,z+.54+dz),(.052,.51,.055),'cream')
        g.rod((x,12.97,z+.54),(x,13.18,z+.54),.079,'white',8,.064)
    else:
        for i in range(5):
            g.box((x+(i-2)*.21,11.79,z+2.95),(.16,.095,.71),'tan')
        for sx in (-1,1):
            g.beam((x+sx*.64,12.32,z+.83),(x+sx*.58,12.76,z+.67),.058,.061,'steel')
        g.beam((x-.59,12.76,z+.67),(x+.59,12.76,z+.67),.067,.067,'light')
        g.face([(x-.57,12.72,z+.681),(x+.57,12.72,z+.681),
                (x+.63,12.36,z+.806),(x-.63,12.36,z+.806)], 'glass', both=True)
    for dz in (-2.80, 2.76):
        xx=x-side*2.04
        g.rod((xx-.24,10.43,z+dz),(xx+.24,10.43,z+dz),.19,'rail',8)
        g.box((xx,10.17,z+dz),(.51,.24,.63),'haze')
        g.rod((xx+side*.23,10.43,z+dz),(xx+side*.30,10.43,z+dz),.22,'steel',10)
    life_ring(g, side*3.48, 12.24, -12.98, side)


def edge_nets(g, side, label):
    # Open, see-through nets. Narrow ribbons form the wire mesh between frames.
    g.group('Flight deck safety nets ' + label)
    for i in range(5):
        aft = -49.42+i*2.69
        width, depth = 2.60, .98
        def at(u,v):
            return np.array((side*(6.70+depth*v),10.02-.21*v,aft+u*width))
        for a,b in [((0,0),(1,0)),((0,1),(1,1)),((0,0),(0,1)),((1,0),(1,1))]:
            g.rod(at(*a),at(*b),.043,'light',6,caps=False)
        for u in (.10,.90):
            g.beam(at(u,0)-(0,.44,0),at(u,.79),.053,.066,'steel')
        # Slice the two diagonal line families at the perimeter of each panel.
        for sweep in (-1.,1.):
            for u in np.arange(-.50,1.51,.118):
                span=sweep*.29
                t0,t1=sorted((-u/span,(1.-u)/span))
                lo,hi=max(0.,t0),min(1.,t1)
                if hi-lo<.005: continue
                a,b=at(u+span*lo,lo),at(u+span*hi,hi)
                ribbon=np.array((0.,0.,.011))
                g.face([a-ribbon,a+ribbon,b+ribbon,b-ribbon], 'steel', both=True)


def build(g):
    for side, label in ((-1,'port'),(1,'starboard')):
        raft_station(g, side, label)
        boats(g, side, label)
        edge_nets(g, side, label)
        g.group('Bridge life rings ' + label)
        life_ring(g,side*7.84,13.80,25.85,side)
