"""Deck hardware, painted bulwarks and underwater silhouettes."""
import math
import numpy as np
from tico_hull import STERN, width, deck, side_x, bulwark


def stern_gear(g,s,side):
    x=3.24*s
    g.group('Stern frame '+side)
    g.rod((x,-4.54,-73.6),(x,-3.96,-45),.23,'bottom',12,.40)
    for z in (-70.4,-61.1):
        for u in (-1,1):
            g.beam((x,-4.35,z),(x+1.6*u,-.82 if z<-65 else -1.87,z+1.3),.28,.45,'bottom')
        g.rod((x,-4.42,z-.68),(x,-4.32,z+.68),.38,'bottom',12)
    g.rod((x,-2.16,-80.23),(x,0,-80.23),.28,'bottom')
    g.group('Rudder '+side,(x,-3.26,-80.23))
    def foil(y,w,z,d):
        return [(x+u*w,y,z+v*d) for u,v in ((0,1),(.78,.89),(1,.67),
                 (.86,.4),(.19,0),(-.19,0),(-.86,.4),(-1,.67),(-.78,.89))]
    g.loft(foil(-5.82,.194,-83.9,4.41),foil(-.93,.268,-83.66,5.48),'bottom')
    g.group('Screw '+side,(x,-4.54,-73.53))
    g.rod((x,-4.54,-74.7),(x,-4.54,-73.81),.064,'brass',14,.417)
    g.rod((x,-4.54,-73.81),(x,-4.54,-72.7),.417,'brass',14,.32)
    for k in range(5):
        sections=[]
        for r,q,angle in [(.29,.21,0),(.89,.46,.12),(1.54,.56,.27),(2.02,.37,.53),(2.29,.04,.72)]:
            theta=k*math.tau/5+s*angle
            sections.append([(x+r*math.cos(theta)-u*q*math.sin(theta),
                              -4.54+r*math.sin(theta)+u*q*math.cos(theta),
                              -73.54+s*u*q*.53+v*.047) for u,v in ((-1,0),(0,1),(1,0),(0,-1))])
        for a,b in zip(sections,sections[1:]):
            g.loft(a,b,'brass',top=b is sections[-1] and 'brass',bottom=False)


def rails(g,s,side):
    for k,(lo,hi) in enumerate([(STERN+.16,-72.4),(-72.4,-66.69),(-66.34,-51),
                                (-51,-31),(-31,-12),(-12,3),(3,21.8),(33.75,43),(43,55.25)]):
        g.group(f'Bulwark {side} {k}')
        path=[(s*(width(z)-.098), deck(z),z) for z in np.linspace(lo,hi,1+math.ceil((hi-lo)/2.13))]
        g.rail(path,c='charcoal',spacing=2.2,r=.032)
        for a,b in zip(path,path[1:]):
            g.rod(np.add(a,[0,.235,0]),np.add(b,[0,.235,0]),.019,'charcoal',4,caps=False)
            g.beam(np.add(a,[0,.037,0]),np.add(b,[0,.037,0]),.115,.11,'steel')
    g.group('Forecastle ribs '+side)
    for z in np.arange(55.8,85.52,1.52):
        x=s*(width(z)-.135)
        g.beam((x-.14*s,deck(z)-.038,z),(x,bulwark(z)-.04,z),.13,.098,'light')
    for z in np.arange(56.,85.5,1.):
        g.beam((s*(width(z)-.054),bulwark(z),z),
               (s*(width(z+1)-.054),bulwark(z+1),z+1),.134,.058,'light')


def mooring(g,s,side):
    g.group('Quarterdeck gear '+side)
    g.rail([(s*6.66,4.96,-86.24),(s*3.1,4.96,-86.24),(0,4.96,-86.24)],spacing=1.94)
    for z in (-84.44,-75.76,-68.56,-58.63,38.3,53.42,63.84,72.11):
        if z>0:
            g.group('Bow bitts '+side)
        x=s*(width(z)-.76)
        y=deck(z)
        g.box((x,y+.054,z),(.68,.21,1.48),'steel')
        for d in (-.37,.37):
            g.rod((x,y+.15,z+d),(x,y+.51,z+d),.161,'charcoal',8)
            g.rod((x,y+.51,z+d),(x,y+.58,z+d),.201,'steel',8)
    g.group('Fore mooring '+side)
    for x,z,r in [(s*2.36,61.83,.474),(s*1.82,66.46,.613),(s*.9,72.34,.4),(s*.45,79,.276)]:
        y=deck(z)
        for lo,hi,a,b,col in [(-.075,.1,r*1.09,r,'steel'),(.1,.33,r,r*.75,'haze'),
                                (.33,.79,.69*r,.69*r,'rail'),(.79,.88,r,r,'light')]:
            g.rod((x,y+lo,z),(x,y+hi,z),a,col,12,b)
    # Chains cross the forecastle in shallow arcs.
    def point(z):
        return (s*(1.72-.11*(z-66)),deck(z)+.134+.53*max(0,1-(z-66)/1.8),z)
    end=83.32 if s<0 else 79.08
    for i,z in enumerate(np.arange(66.67,end,.37)):
        g.rod(point(z),point(z+.39),.087,'charcoal',5,caps=False)
        g.ring(point(z),.117,.027,'steel',7,(1,0,.1) if i%2==0 else (0,1,0),3)
    z=82.79 if s<0 else 78.9
    y=deck(z)-1.81
    x=s*side_x(z,y)
    g.rod((x-.14*s,y,z),(x+.081*s,y,z),.465,'steel',12)
    g.rod((x+.073*s,y,z),(x+.084*s,y,z),.34,'charcoal',12)
    a=(x+s*.21,y-.71,z+.47)
    g.beam((x-.05*s,y+.43,z-.72),a,.25,.22,'rail')
    for q in (-1,1):
        b=(x+s*.32,y-.71+q*.5,z+.47+q*.8)
        g.beam(a,b,.28,.18,'steel')
        g.beam(b,(x+s*.11,y-.09+q*.5,z+.22+q*.8),.29,.22,'steel')


def build(g):
    for s,side in [(-1,'port'),(1,'starboard')]:
        stern_gear(g,s,side)
        rails(g,s,side)
        mooring(g,s,side)
    g.group('Stern access')
    g.rod((0,4.84,-85.29),(0,10.06,-85.29),.105,'rail',8,.036)
    for s in (-1,1):
        g.beam((s*1.381,4.82,-85.29),(0,7.36,-85.29),.059,.063,'steel')
        g.beam((s*5.4,4.32,-68.49),(s*5.4,7.12,-66.41),.96,.14,'steel')
        for x in (4.91,5.89):
            g.rail([(s*x,4.32,-68.49),(s*x,7.12,-66.41)],height=.91,spacing=1.33)
        for i in range(11):
            g.box((s*5.4,4.45+i*.252,-68.45+i*.19),(.99,.058,.24),'haze')
    g.group('Forecastle hatches')
    for s in (-1,1):
        for x,z,w,d in [(4.36,37.57,1.04,1.63),(3.23,48.33,1.05,1.58),(2.99,67.49,.78,.96)]:
            x*=s
            y=deck(z)
            g.block((x,y+.071,z),(w,.29,d),'steel',.136,'haze')
            g.block((x,y+.238,z),(w-.12,.078,d-.12),'light',.125,'haze')
            g.box((x,y+.285,z),(.28,.052,.059),'silver')
            for k in (-1,1):
                g.box((x+.41*s*w,y+.23,z+k*d*.25),(.166,.094,.133),'rail')
        g.rod((s*5.25,deck(37.8),37.8),(s*5.25,8.86,37.8),.065,'steel',8)
        g.rod((s*5.25,8.86,37.8),(s*5.25,9.24,37.48),.064,'steel',8)
        g.rod((s*5.25,9.24,37.48),(s*5.25,9.24,36.78),.064,'steel',8)
    g.group('Quarterdeck winch')
    g.block((4.48,4.98,-81.341),(1.89,.52,1.56),'steel',.119,'haze')
    for s in (-1,1):
        g.box((4.48+.65*s,5.45,-81.341),(.145,.724,1.14),'haze')
        x=4.48+.526*s
        g.rod((x,5.672,-81.341),(x+.065*s,5.672,-81.341),.572,'steel',14)
    g.rod((3.72,5.672,-81.341),(5.24,5.672,-81.341),.319,'rail',14)
    for i in range(-4,5):
        g.ring((4.48+i*.117,5.672,-81.341),.37,.061,'tan',12,(1,0,0),4)
    g.group('Bow jackstaff')
    g.rod((0,10.05,85.57),(0,13.43,85.57),.052,'haze',7,.025)
    g.rod((0,12.12,85.57),(0,10.0,83.5),.037,'steel',5)
