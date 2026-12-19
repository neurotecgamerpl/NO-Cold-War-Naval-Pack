"""Prj.956. Split upperworks, wings, twin flues and revolving mast artwork.

All profiles are in CWNP coordinates. The generator shares small deck fittings
with Orlan. Neither the source OBJ nor any of its texture maps are required.
"""
import numpy as np
from math import sin, cos, tau
from tico_towers import door, vents, stair, safety, ladder
from orlan_towers import (house, windows, portholes, cross_pipes, thread, col,
                          aerial_pod, pedestal, raised, LINO, SIDES, CAP, DOME)


def whip(g,x,y,z,height=5.8):
    col(g,x,y,z,.135,.29,'steel',8,.085)
    col(g,x,y+.23,z,.079,.34,'cream',7,.078)
    col(g,x,y+.56,z,.045,height-.56,'rail',6,.019)


def pod(g,index,x,y,z):
    """Keep the original pedestal on its deckhouse. Only the hood turns."""
    col(g,x,y,z,.46,.24,'steel',12,.38)
    col(g,x,y+.22,z,.27,.54,'light',8)
    g.box((x,y+.77,z),(.88,.52,.52),'haze')
    p=np.asarray((x,y+1.23,z))
    g.group('Sarych eye '+str(index),p)
    # Rest axis is baked into the mesh. Its normalized direction is the
    # face normal used for the cosmetic rotation in ship coordinates.
    axis=np.asarray((.60*np.sign(x),.22,.765 if z>0 else -.765))
    for a,b,r,s,c in [(-.56,-.32,.37,.67,'steel'),(-.32,.52,.67,.67,'haze'),
                      (.52,.61,.697,.71,'light'),(.61,.69,.65,.63,DOME)]:
        g.rod(p+a*axis,p+b*axis,r,c,14,s)
    for d in (-.22,.38):
        g.rod(p+axis*d,p+axis*(d+.048),.682,'steel',14,caps=False)


def eyes(g):
    """Three per side, starting at the bow and working aft, port first."""
    for offset,s,label in [(0,-1,'port'),(3,1,'starboard')]:
        for i,(support,x,y,z) in enumerate((
                ('Foremast',3.138,17.31,6.192),
                ('Gallery '+label,7.24,8.642,1.97),
                ('Hangar',4.14,13.34,-17.91))):
            g.group('Sarych structure '+support)
            pod(g,offset+i,s*x,y,z)


def hangar(g):
    g.group('Sarych structure Hangar')
    house(g,-19.94,-13.22,2.77,9.87,16.08,.38)
    # Nesting hangar shells, rolled guides and independently framed door leaves.
    for i in range(3):
        z=-26.25+2.17*i
        w=2.49+.074*i
        h=15.48+.165*i
        house(g,z,z+2.37,w,9.89,h,.123,r=.04,top='steel')
        for s in SIDES:
            g.box((s*w,(h+9.91)/2,z+.23),(.123,h-9.91,.083),'light')
            g.box((s*(w+.04),10.02,z+1.14),(.166,.174,2.35),'steel')
            for j in range(3):
                g.box((s*w,12.77,z+.66+.543*j),(.04,5.23,.035),'steel')
        g.box((0,h,z+.23),(w*2+.1,.112,.091),'light')
    g.box((0,12.6,-26.277),(4.74,5.36,.107),'rail')
    for s in SIDES:
        g.box((s*1.17,12.6,-26.35),(2.28,5.16,.116),'haze')
        for j in range(13):
            g.box((s*1.166,10.22+j*.389,-26.415),(2.274,.028,.028),'steel')
        g.box((s*.19,11.1,-26.434),(.067,.41,.091),'charcoal')
        g.box((s*2.39,15.10,-26.42),(.18,.16,.13),'orange')
        g.box((s*2.58,9.965,-23.),(.38,.09,7.9),'steel')
        house(g,-19.21,-14.5,1.52,9.87,12.16,.44,x=4.26*s,r=.085)
        house(g,-18.96,-16.76,1.38,12.1,13.34,.53,x=4.12*s,r=.075)
        vents(g,s*5.78,-17.23,11.05,2,1.29,1.07,1.25,8)
        door(g,s*5.78,-15.27,9.98)
        safety(g,5.51*s,-17.71,12.77,True)
        ladder(g,s*2.886,-19.28,12.13,16.85)
        g.rail([(s*2.65,16.08,-19.48),(s*2.65,16.08,-14.16)],'rail',.89,1.42)
    g.rail([(-2.51,16.08,-19.85),(2.51,16.08,-19.85)],'light',.86,1.31)
    g.group('Sarych structure After mast')
    def leg(s,t,k):
        return (s*(1.46-.61*k),16.01+5.33*k,-17.45+t*(1.47-.66*k))
    for s in SIDES:
        for t in SIDES:
            g.rod(leg(s,t,0),leg(s,t,1),.093,'light',7,.065)
            for k in range(4):
                a,b=k/4,(k+1)/4
                for other in (leg(-s,t,b),leg(s,-t,b)):
                    thread(g,leg(s,t,a),other,.046,'steel')
                thread(g,leg(s,t,b),leg(-s,t,b),.046,'light')
    g.block((0,21.32,-17.45),(2.62,.24,2.27),'light',.32,LINO)
    house(g,-18.13,-16.64,1.09,19.51,28.22,.27,upper=(.43,-18.05,-17.52),top='steel')
    for y in (22.34,23.41,24.76,26.06,27.18):
        w=1.09-(y-19.51)*.076
        z=-17.4-(y-19.51)*.048
        g.block((0,y,z),(2*w+.083,.095,w*1.42+.04),'steel',.24)
    for y in (25.78,28.12):
        for s in SIDES:
            g.beam((0,y,-17.75),(0,y,-17.75+1.1*s),.27,.12,'light')
            g.beam((0,y-.58,-17.75),(0,y,-17.75+1.1*s),.069,.074,'steel')
            col(g,0,y,-17.75+1.1*s,.053,.41,'cream',6)
    for s in SIDES:
        g.beam((0,21.34,-17.51),(s*5.43,21.34,-17.51),.21,.21,'haze')
        g.beam((s*.86,20.06,-17.51),(s*4.68,21.31,-17.51),.128,.128,'steel')
        thread(g,(s*5.43,21.34,-17.51),(s*.82,23.41,-17.5),.03)
        g.ball((s*5.48,21.35,-17.51),.103,'cream',7,4)


def funnel(g):
    g.group('Sarych structure Funnel')
    house(g,-13.46,-2.16,4.03,7.24,9.91,.47)
    # Two raked casings have sloping eyebrows and paired recessed mouths.
    def ring(s,y,extend=0,dy=0):
        k=(y-9.9)/8.2
        far=-13.59+.25*k
        fore=-7.20-1.10*k
        a,b=.054,.054+3.33-.39*k
        return [(s*x,y+dy*((z-far)/(fore-far)),z) for x,z in (
                  (a+.67,far-extend),(b-.19,far-extend),(b+extend,far+.4),
                  (b+extend,fore-2.2),(b-.74+extend,fore+extend),(a,fore+extend),
                  (a,far+1.51))]
    for s in SIDES:
        g.loft(ring(s,9.84),ring(s,16.68,dy=.63),'haze')
        g.loft(ring(s,16.64,.07,.63),ring(s,17.19,.07,.69),'charcoal')
        g.loft(ring(s,17.18,.13,.69),ring(s,17.31,.13,.69),'steel','black')
        for z,r,h in ((-11.97,.59,17.69),(-10.58,.72,17.84),(-9.13,.656,18.05)):
            col(g,s*1.43,h-.51,z,r,.57,'charcoal',14)
            col(g,s*1.43,h+.055,z,r*.8,.024,'black',14)
            g.ring((s*1.43,h+.066,z),r,.044,'steel',14)
        for z in (-12.91,-11.99,-10.93,-9.92):
            g.beam((s*3.39,9.91,z),(s*3,16.82,z-.17),.075,.068,'steel')
        # Raked inspection steps follow the changing width of the stack.
        for z in (-11.91,-11.31):
            g.beam((s*3.53,9.91,z),(s*3.153,17.79,z),.075,.056,'steel')
        for y in np.arange(10.21,17.61,.337):
            x=s*(3.53-.377*(y-9.91)/7.88)
            g.box((x,y,-11.61),(.052,.048,.604),'light')
        for y in (10.13,11.86,13.43,15.07,16.55):
            x=s*(3.53-.377*(y-9.91)/7.88-.082)
            g.box((x,y,-11.61),(.23,.05,.694),'steel')
        vents(g,s*4.03,-9.92,8.52,4,1.82,1.07,1.44,10)
        safety(g,s*4.03,-6.11,8.55,True)
        cross_pipes(g,s*4.03,-5.27,-3.11,9.22)
        house(g,-13.88,-11.81,1.05,15.04,15.32,.11,x=4.05*s,top='steel')
        g.rail([(3.285*s,15.32,-13.864),(5.07*s,15.32,-13.864),
                (5.07*s,15.32,-11.91),(3.321*s,15.32,-11.91)],'light',.74,1.55)
        for z in (-13.56,-12.05):
            g.beam((s*3.16,12.37,z),(s*4.77,15.08,z),.17,.16,'haze')
        aerial_pod(g,s*4.1,15.32,-12.84,.652,'silver')
    house(g,-8.25,-3.72,2.61,9.86,11.07,.62,top='steel')
    for z in (-6.89,-4.96):
        g.block((0,11.73,z),(3.62,1.4,1.27),'steel',.16,'charcoal',.22)
        for j in (-1,0,1):
            g.box((j*.77,12.39,z),(.059,.17,1.03),'light')
    whip(g,0,12.42,-4.93,13.66)


def bridge(g):
    g.group('Sarych structure Forward house')
    house(g,-2.59,15.36,4.068,7.24,9.89,.38,r=.048)
    house(g,-.34,17.81,4.008,9.83,12.62,.45,r=.085,upper=(3.91,-.28,17.66))
    house(g,1.29,20.31,3.54,12.57,14.93,.89,r=.093,upper=(3.49,1.4,20.17))
    house(g,17.11,23.41,4.005,9.61,11.37,.68,r=.055)
    house(g,20.16,28.24,1.79,9.61,12.26,.32,r=.08)
    house(g,24.49,30.77,1.61,9.62,12.28,.6,r=.065)
    # A chamfered observation deck extends over the pair of small platforms.
    base=[(-3.89,14.61),(3.89,14.61),(3.89,18.12),(2.49,20.33),
          (-2.49,20.33),(-3.89,18.12)]
    raised(g,12.21,14.83,base)
    raised(g,14.81,14.95,[(x*1.025,z+.06) for x,z in base],c='light')
    for s in SIDES:
        x=3.45*s
        # Flat tops coincide with the feet of the separately posed artwork.
        g.block((x,11.308,21.88),(3.52,.264,3.42),'haze',.84,LINO)
        for z in (20.81,22.64):
            g.beam((s*3.8,10.08,z),(s*5.04,11.186,z),.135,.121,'steel')
        g.rail([(s*1.81,12.26,23.73),(s*1.81,12.26,27.65),(s*1.57,12.28,28.11),
                (s*1.57,12.28,30.15)],'light',.87,1.35)
        g.rail([(s*3.88,14.96,15.11),(s*3.88,14.96,18.07),(s*2.49,14.96,20.36)],'rail',.88,1.43)
        g.rail([(s*3.86,12.62,12.67),(s*3.86,12.62,14.45)],'light',.92)
        windows(g,(s*3.89,15.68),(s*3.89,18.02),13.56,.688,3,s,0)
        windows(g,(s*3.875,18.16),(s*2.55,20.24),13.56,.688,3,.84*s,.54)
        portholes(g,s*1.794,11.42,[24.04,25.12,26.2,27.28])
        vents(g,s*3.99,15.92,11.13,2,1.49,.89,1.17,10)
        cross_pipes(g,s*3.92,17.02,19.22,10.08)
        whip(g,2.09*s,14.96,20.19,5.93)
        whip(g,1.09*s,12.28,30.41,4.26)
        # Small access coamings beside the narrowing front gallery.
        for z in (26.59,29.28):
            g.block((2.703*s,9.71,z),(.93,.193,1.16),'steel',.09,'haze')
            g.box((2.703*s,9.835,z),(.457,.064,.056),'light')
            for h in SIDES:
                g.box((2.266*s,9.8,z+h*.26),(.134,.073,.105),'rail')
        ladder(g,s*1.72,29.39,9.71,12.923)
        col(g,2.089*s,14.95,15.767,.27,.39,'steel',10)
        g.ball((s*2.089,15.48,15.767),.325,'cream',10,6)
    windows(g,(-2.41,20.33),(2.41,20.33),13.56,.688,6,0,1)
    g.rail([(-2.5,14.96,20.32),(2.5,14.96,20.32)],'light',.8,1.7)
    # Large rounded forward cap, with a white lip and a narrow steel belt.
    col(g,0,14.9,18.31,1.836,.37,'steel',24,1.78)
    col(g,0,15.23,18.31,1.762,1.658,DOME,24)
    g.ball((0,16.78,18.31),(1.766,1.81,1.766),DOME,24,14)
    col(g,0,15.22,18.31,1.798,.105,'silver',24)
    col(g,0,16.69,18.31,1.783,.056,'steel',24)
    g.group('Sarych structure Pilot house')
    house(g,5.46,15.76,1.57,14.9,17.39,.51,r=.099)
    for s in SIDES:
        windows(g,(s*1.57,9.82),(s*1.57,14.6),16.23,.71,6,s,0)
        windows(g,(s*1.57,15.25),(s*1.06,15.76),16.23,.71,1,.71*s,.71)
        portholes(g,s*1.57,16.,[8.51,7.5])
        door(g,s*1.57,9.02,14.93)
        whip(g,s*1.58,17.39,9.62,5.41)
    windows(g,(-1.,15.76),(1.,15.76),16.23,.71,3,0,1)
    house(g,12.77,15.83,1.46,17.31,18.25,.62,r=.081,top='steel')
    col(g,0,18.25,14.48,.67,1.74,'steel',12,.41)
    col(g,0,19.91,14.48,.72,.23,'light',12)
    pedestal(g,0,20.14,14.48,k=1.35)


def galleries(g):
    """Outboard galleries, braces and the small raised bridge wings."""
    for s,label in zip(SIDES,['port','starboard']):
        g.group('Sarych structure Gallery '+label)
        def slab(points,h,t=.207):
            raised(g,h-t,h,[(s*x,z) for x,z in points],c='haze')
        slab([(4.17,.91),(8.56,.91),(8.56,6.99),(8.06,9.3),(4.17,9.3)],7.29)
        for z in (1.05,3.8,6.61,8.35):
            g.beam((s*4.,6.,z),(s*7.9,7.127,z),.19,.25,'steel')
            col(g,7.91*s,4.59,z,.103,2.658,'light',8)
        g.rail([(s*8.46,7.29,.87),(s*8.46,7.29,6.98),(s*8.0,7.29,9.17),
                (s*5.61,7.29,9.17)],'light',1.,1.61,.032)
        house(g,5.51,9.26,1.76,7.29,9.32,.32,5.77*s,r=.085)
        # Open knees leave the lower passage in view under the narrowing deck.
        slab([(4.17,9.3),(8.06,9.3),(6.22,14.58),(4.17,14.58)],7.29)
        for z,outer in ((9.6,7.94),(11.9,7.12),(14.27,6.29)):
            knee=[(s*5.56,7.117,z),(s*outer,7.117,z),(s*5.56,5.423,z)]
            g.loft(knee,np.add(knee,(0,0,.117)),'haze')
            col(g,5.56*s,4.59,z+.06,.106,2.597,'light',8)
        g.rail([(8.0*s,7.29,9.17),(6.32*s,7.29,14.114)],'light',.883,1.41,.03)
        house(g,9.1,14.54,1.086,7.21,9.32,.3,5.094*s,r=.053)
        door(g,s*7.54,8.191,7.31)
        vents(g,s*7.54,6.57,8.27,1,1.14,1.27,1.21,8)
        vents(g,s*6.18,11.02,8.27,2,1.146,1.23,1.46,8)
        portholes(g,s*6.18,8.62,[12.86,13.61])
        safety(g,4.083*s,3.8,8.636,True)
        ladder(g,4.18*s,4.78,7.39,10.64)
        door(g,s*4.068,2.34,7.37)
        g.block((7.24*s,7.98,1.97),(1.48,1.42,1.56),'haze',.19,'steel',.135)
        slab([(3.97,2.48),(8.565,5.59),(8.565,7.06),(7.582,8.51),(3.97,8.8)],10.13)
        for z in (5.66,6.851):
            g.beam((6.41*s,9.27,z),(8.22*s,10.01,z),.157,.19,'steel')
        g.rail([(s*5.01,10.13,3.33),(s*8.45,10.13,5.68),(s*8.45,10.13,7.031),
                (s*7.517,10.13,8.399),(s*4.16,10.13,8.618)],'light',.88,1.32,.028)
        col(g,6.94*s,10.13,6.42,.661,.232,'rail',12)
        pedestal(g,6.94*s,10.32,6.42,k=1.095)
        vents(g,s*4.028,6.08,11.198,3,1.73,1.25,1.49,11)
        door(g,s*4.021,3.08,10.13)
        door(g,s*4.006,9.842,9.33)
        portholes(g,s*3.999,11.13,[11.01,12.06,13.11,14.16])
        ladder(g,s*4.132,8.834,9.37,13.35)
        # Wing with a low windbreak, light on its outboard face, two close-set
        # vertical coamings below the rail, and brackets returning to the wall.
        plan=[(3.42,-.19),(5.802,-.19),(5.802,12.05),(4.084,14.58),(3.42,14.58)]
        slab(plan,12.62)
        for z in (.08,1.88,4.15,6.18,8.28,10.22,11.828):
            g.beam((3.91*s,11.32,z),(5.68*s,12.481,z),.108,.131,'steel')
        path=[(3.55*s,12.62,-.09),(5.7*s,12.62,-.09),(5.7*s,12.62,5.3)]
        g.rail(path,'light',.93,1.48,.027)
        path=[(5.746*s,12.62,5.24),(5.746*s,12.62,11.98),(4.056*s,12.62,14.52),
              (3.53*s,12.62,14.52)]
        for a,b in zip(path,path[1:]):
            for h,t,c in ((.53,1.09,'haze'),(1.11,.069,'light'),(.183,.076,'steel')):
                g.beam(np.add(a,(0,h,0)),np.add(b,(0,h,0)),.175 if h>1.0 else .109,t,c)
        g.box((5.86*s,13.263,11.15),(.168,.48,.874),'rail')
        g.box((5.97*s,13.285,11.15),(.107,.217,.59),'green' if s>0 else 'red')
        col(g,4.704*s,12.59,11.719,.15,.916,'light',7)
        g.box((4.704*s,13.57,11.79),(.623,.265,.369),'steel')
        g.box((4.704*s,13.62,11.58),(.542,.201,.062),'glass')
        portholes(g,s*3.54,13.919,[3.02,4.15,5.28,6.41,7.54,8.67,9.8])
        door(g,s*3.54,10.81,12.65)
        safety(g,3.54*s,12.08,13.653,True)
        stair(g,s*4.51,2.85,12.61,5.421,14.93)
        slab([(3.41,5.169),(5.06,5.169),(5.06,6.16),(4.16,7.048),(3.41,7.048)],14.93,.178)
        for z in (5.47,6.12):
            g.beam((3.48*s,13.48,z),(4.92*s,14.798,z),.096,.11,'steel')
        g.rail([(s*4.99,14.93,5.24),(s*4.99,14.93,6.12),(s*4.13,14.93,6.975),
                (s*3.31,14.93,6.975)],'light',.894)
        g.rail([(s*3.382,14.93,7.006),(s*3.382,14.93,14.529)],'light',.87,1.56,.028)
        col(g,2.91*s,14.93,12.05,.216,.318,'steel')
        g.ball((s*2.91,15.524,12.05),.383,'white',10,6)
        g.block((s*2.843,15.247,13.54),(.713,.676,.945),'haze',.091,'light')
        safety(g,s*3.206,13.54,15.276)


def mast(g):
    g.group('Sarych structure Foremast')
    house(g,1.34,5.62,1.89,14.86,18.96,.367,upper=(1.74,1.39,5.13),top='steel')
    house(g,1.366,5.17,1.77,18.89,21.704,.407,upper=(1.456,1.47,4.074),top='steel')
    for s in SIDES:
        ladder(g,s*1.94,3.02,14.95,18.97)
        for z in (1.96,4.63):
            g.beam((s*1.94,14.9,z),(s*1.71,18.93,z-.11),.111,.087,'steel')
            g.beam((s*1.71,18.93,z-.11),(s*1.47,21.75,2.78+(z-3.1)*.674),.111,.087,'steel')
        house(g,1.54,3.87,1.124,16.35,16.62,.26,2.672*s,r=.055,top='steel')
        g.beam((s*1.68,15.24,2.51),(s*3.64,16.47,2.51),.18,.164,'haze')
        g.rod((s*2.812,16.62,2.63),(s*2.812,17.33,2.63),.614,'steel',10,.418)
        col(g,s*2.812,17.26,2.63,.526,.463,'light',10,.474)
        house(g,5.14,7.209,1.455,17.06,17.31,.45,2.938*s,r=.071)
        for z in (5.46,6.78):
            g.beam((s*1.51,15.96,z),(s*3.86,17.123,z),.133,.143,'haze')
        # Each cable under the yard is split from the central tower at the
        # same elevation as its landing. Keep sag visible at midspan.
        a=(s*5.38,21.34,-17.51)
        b=(s*5.38,21.677,1.624)
        for dist in (0,-.183):
            pts=[np.multiply(a,1-t)+np.multiply(b,t)+(dist*s,-1.05*t*(1-t),0) for t in np.linspace(0,1,10)]
            for p,q in zip(pts,pts[1:]):
                thread(g,p,q,.019,'rail')
        thread(g,(s*4.9,21.68,1.706),(s*3.856,14.9,5.27),.018,'rail')
    # Forward and transverse yardarms share a single walk.
    raised(g,21.592,21.84,[(-5.614,1.412),(5.614,1.412),(4.594,3.024),(3.65,3.974),
            (-3.65,3.974),(-4.594,3.024)],c='light')
    raised(g,21.595,21.84,[(-1.36,3.508),(1.36,3.508),(.863,7.62),(.21,8.24),
            (-.21,8.24),(-.863,7.62)],c='light')
    for s in SIDES:
        g.beam((1.584*s,20.636,1.741),(5.33*s,21.669,1.741),.188,.268,'steel')
        g.beam((s*.759,20.435,4.083),(s*.41,21.687,7.879),.186,.214,'steel')
        g.rail([(s*5.43,21.84,1.491),(s*4.516,21.84,2.925),(s*3.53,21.84,3.898),
               (s*1.39,21.84,3.898)],'light',.66,1.13)
        g.rail([(s*1.279,21.84,4.133),(s*.789,21.84,7.59)],'light',.66,1.34)
        g.rail([(s*5.41,21.84,1.456),(s*1.36,21.84,1.456)],'light',.66,1.38)
    col(g,0,21.82,2.65,1.192,1.944,'steel',10,.785)
    for i in range(10):
        a,b=cos(i*tau/10),sin(i*tau/10)
        g.beam((1.17*a,21.86,2.65+1.17*b),(1.32*a,23.779,2.65+1.32*b),.162,.095,'haze')
    col(g,0,23.728,2.65,1.815,.181,'light',12)
    col(g,0,23.904,2.65,1.806,.058,LINO,12)
    col(g,0,23.948,2.65,.711,.336,'steel',16)
    col(g,0,24.21,2.65,.784,.126,'rail',16)


def arrays(g):
    # Three small independent antenna heads on the horizontal yard.
    for i,(x,z) in enumerate(((0,7.11),(-3.57,2.68),(3.57,2.68))):
        g.group('Sarych structure Foremast')
        col(g,x,21.831,z,.324,.997,'steel',10,.208)
        col(g,x,22.731,z,.286,.168,'light',10)
        g.group('Navigation array '+str(i),(x,22.883,z))
        col(g,x,22.874,z,.216,.237,'haze',9)
        g.box((x,23.169,z),(.691,.484,.47),'rail')
        for s in SIDES:
            g.beam((x,23.16,z),(x+1.107*s,23.41,z),.144,.146,'haze')
            g.beam((x+.86*s,23.35,z),(x+1.172*s,23.701,z),.105,.09,'light')
        g.rod((x,23.365,z-.259),(x,23.417,z+.441),.267,'steel',10,.37)
        g.rod((x,23.41,z+.439),(x,23.421,z+.496),.364,CAP,10,.412)
    g.group('Main array',(0,24.314,2.65))
    for a,b,r,t,c in [(24.301,24.62,.71,.67,'steel'),(24.61,26.469,.608,.453,'haze'),
                      (26.436,26.571,.713,.691,'rail')]:
        g.rod((0,a,2.65),(0,b,2.65),r,c,14,t)
    g.block((0,27.126,2.65),(2.024,1.193,1.502),'steel',.19,'haze')
    for s in SIDES:
        # Open lattice on one face, ribbed shield on the opposite face.
        def pos(u,v,d=0):
            return (u,27.046+v,2.65+s*(1.648-v*.195+.053*u*u+d))
        w,h=(2.578,1.789) if s>0 else (2.189,1.385)
        for q in SIDES:
            g.beam((q*.74,26.79,2.68),pos(w*.84,-h*.67),.133,.132,'haze')
            g.beam((q*.74,27.537,2.68),pos(w*.84,h*.73),.151,.13,'steel')
            g.beam((q*.408,27.29,2.65),pos(0,h*.36),.128,.128,'haze')
        for u in np.linspace(-w,w,13):
            g.beam(pos(u,-h),pos(u,h),.091,.066,'light' if s>0 else 'steel')
        for i in range(12):
            u,v=w*(i/6-1),w*((i+1)/6-1)
            for y in np.linspace(-h,h,7):
                g.beam(pos(u,y),pos(v,y),.093 if abs(y)==h else .044,.065,'haze')
            if s>0:
                g.face([pos(u,-h,.016),pos(v,-h,.016),pos(v,h,.016),pos(u,h,.016)],
                       CAP if i%2 else '#556f70',both=True)
                for j in np.linspace(-h+.12,h-.12,25):
                    thread(g,pos(u,j,.048),pos(v,j,.048),.018,'rail')
            else:
                for j in range(6):
                    a,b=h*(j/3-1),h*((j+1)/3-1)
                    thread(g,pos(u,a),pos(v,b),.024,'rail')
                    thread(g,pos(u,b),pos(v,a),.022,'rail')
        for q in SIDES:
            g.beam(pos(w*.807*q,-h),pos(w*.807*q,-h,.675),.073,.088,'steel')
            g.beam(pos(w*.807*q,-h,.675),pos(w*.807*q,h),.065,.079,'haze')
        g.beam(pos(-w*.8,-h,.675),pos(w*.8,-h,.675),.079,.076,'steel')
    col(g,0,27.653,2.648,.168,1.395,'light',8,.101)
    g.beam((-.803,29.011,2.655),(.803,29.011,2.655),.1,.104,'steel')
    for x in (-.68,0,.68):
        col(g,x,28.983,2.655,.042,.381,'light',6)


def build(g):
    hangar(g)
    funnel(g)
    bridge(g)
    galleries(g)
    mast(g)
    arrays(g)
    eyes(g)
