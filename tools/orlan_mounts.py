"""Orlan turret collection and common CWNP fittings."""
import numpy as np
from orlan_turrets import gun100,light_mount

EDGE='#643b32'


def shared(g):
    # Retain exactly the same geometry around the reusable Osa animation pivots.
    import art
    previous=art.nodes
    previous_node=getattr(art,'node',None)
    colours={'plate':'haze','hull':'steel','edge':EDGE,'foam':'cream','black':'charcoal'}
    try:
        art.nodes={}
        art.group('unused')
        for side in (-1,1):
            art.osa_mount(side)
            art.pop_group(side*9.53,16.96,7.68)
        for label,(pivot,groups) in art.nodes.items():
            if not groups:
                continue
            offset=np.zeros(3)
            if label.startswith('Osa '):
                side=-1 if label.endswith(' 0') else 1
                offset=np.array((side*(8.93-4.87),14.26-7.66,16.92+71.32))
            g.group(label,pivot+offset)
            for color,triangles in groups.items():
                for mesh,_ in triangles:
                    g.put(np.asarray(mesh)+pivot+offset,colours.get(color,color))
    finally:
        art.nodes=previous
        art.node=previous_node


def build(g):
    gun100(g,0,-65.85,12.75)
    gun100(g,1,-78.31,9.40)
    for j,(z,x,y) in enumerate([(37.91,12.24,12.08),(32.85,12.24,12.72),(-94.42,10.8,8.707),(-98.84,10.8,7.67)]):
        for k,side in enumerate((-1,1)):
            light_mount(g,2+2*j+k,x*side,z,y)
    shared(g)
