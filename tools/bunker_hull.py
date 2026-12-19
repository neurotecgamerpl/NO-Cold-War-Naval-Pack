"""CG-52 quarterdeck variant. Same hull seam, panel and UV conventions as CG-47."""
from collections import defaultdict
from pathlib import Path
import numpy as np
import tico_hull as h

# Dimensionless OBJ offsets converted into the class hull's coordinate frame.
# Only these landmarks are required for an offline rebuild of the game assets.
FORE, AFT = 41.81, -61.08
SHOULDER, TRANSITION, TIP = -60.64, -67.79, 2.34
RAW_WIDTH, RAW_LENGTH = 7.03, (9.18, 9.17)
LOW, HIGH = 4.30, 7.12
SIDE = h.width(SHOULDER)
BREAK = .09


def verify_reference(path):
    """Optional check against the user's unpacked Bunker_Hill.obj, Y up, Z forward."""
    groups = defaultdict(list)
    for line in Path(path).read_text().splitlines():
        if line.startswith("o "):
            key = line.rsplit('_hill_', 1)[-1].strip()
        elif line.startswith("v "):
            groups[key].append([float(x) for x in line.split()[1:]])
    deck = np.array(groups['deck_1'])
    deck = deck[deck[:,1] < .16]
    dx = 16.764 / np.ptp(deck[:,0])
    dz = (h.BOW - h.STERN) / (-2 * deck[:,2].min())
    offset = .5*(h.BOW+h.STERN)
    for i, label in enumerate(('vls_base_angled_39','vls_base_40')):
        pts = np.array(groups[label])
        width, _, length = np.ptp(pts,axis=0)*[dx,dz,dz]
        z = (pts[:,2].min()+pts[:,2].max())*.5*dz+offset
        np.testing.assert_allclose([width,length,z],[RAW_WIDTH,RAW_LENGTH[i],(FORE,AFT)[i]],atol=.006)
    deck = deck[(deck[:,2]<-.83)&(deck[:,2]>-1)&(deck[:,0]>0)]
    lo, hi = deck[:,2].min(), deck[:,2].max()
    np.testing.assert_allclose([lo*dz+offset,hi*dz+offset,deck[:,0].min()*dx],
                               [TRANSITION,SHOULDER,TIP],atol=.006)
    print("CG-52 reference landmarks verified.")


def outside(z):
    if z <= -69 or z >= SHOULDER+BREAK:
        return h.deck(z)
    return float(np.interp(z,[-69,SHOULDER,SHOULDER+BREAK],[h.deck(-69),LOW,HIGH]))


def wall(x):
    return float(np.interp(abs(x),[TIP,SIDE],[TRANSITION,SHOULDER]))


def hull():
    shell = h._loft()
    # Re-loft only the aft shoulder. Keep the two matching end sections, and
    # cut the new diagonal step before passing it through the fracture generator.
    for key, batch in shell.items():
        z = batch[:,:,2]
        shell[key] = batch[(z.min(axis=1)<-69) | (z.max(axis=1)>-58)]
    sections = []
    for z in (-69,SHOULDER,SHOULDER+BREAK,-58):
        sec = h._section(z)
        if z == SHOULDER:
            above = sec[:,1] > h.WATER
            sec[above,1] = h.WATER+(sec[above,1]-h.WATER)*(LOW-h.WATER)/(HIGH-h.WATER)
        sections.append(sec)
    plates, deck = [], []
    def quad(dest,a,b,c,d):
        dest.extend([(a,b,c),(a,c,d)])
    for sign in (-1,1):
        for a,b in zip(sections,sections[1:]):
            for k in range(len(a)-1):
                points = np.array([a[k],a[k+1],b[k+1],b[k]])*[sign,1,1]
                quad(plates,*(points if sign>0 else points[::-1]))
    spans = []
    for z in (-69,SHOULDER,SHOULDER+BREAK,-58):
        rim=[]
        for x in (-h.width(z),-TIP,TIP,h.width(z)):
            zz = z
            if abs(x)==TIP and z in (SHOULDER,SHOULDER+BREAK):
                zz=TRANSITION+(z-SHOULDER)
            rim.append([x,outside(z),zz])
        spans.append(rim)
    # Aft and forward walking surfaces have different heights. The sloped
    # shoulder is painted like the sides, with the same longitudinal UVs.
    stern,lo,hi,bow = spans
    # Match the unsplit deck edge at both ends of the patch. A fan centred on
    # each shoulder keeps the corners of the inset clean even at the break.
    deck.extend([(stern[0],lo[0],lo[1]),(stern[3],lo[2],lo[3]),
                 (bow[0],hi[1],hi[0]),(bow[3],hi[3],hi[2])])
    quad(deck,stern[0],lo[1],lo[2],stern[3])
    quad(deck,hi[1],bow[0],bow[3],hi[2])
    for j in range(3):
        quad(plates,lo[j],hi[j],hi[j+1],lo[j+1])
    shell[1]=np.concatenate([shell[1],h._surface(plates)])
    shell[4]=np.concatenate([shell[4],h._surface(deck,True)])
    return shell


def refit(g):
    """Rails and steps follow the new oblique break under the rear deck gallery."""
    g.groups.pop('Stern access')
    g.group('Stern access')
    g.rod((0,4.84,-85.29),(0,10.06,-85.29),.105,'rail',8,.036)
    for s,side in [(-1,'port'),(1,'starboard')]:
        g.group('Stern access')
        g.beam((s*1.381,4.82,-85.29),(0,7.36,-85.29),.059,.063,'steel')
        for k,(lo,hi) in enumerate(((-72.4,SHOULDER-.08),(SHOULDER+.19,-51)),1):
            name = f'Bulwark {side} {k}'
            g.groups.pop(name)
            g.group(name)
            path=[(s*(h.width(z)-.098),outside(z),z) for z in np.linspace(lo,hi,7)]
            g.rail(path,c='charcoal',spacing=2.2,r=.032)
            for a,b in zip(path,path[1:]):
                g.rod(np.add(a,[0,.235,0]),np.add(b,[0,.235,0]),.019,'charcoal',4,caps=False)
                g.beam(np.add(a,[0,.037,0]),np.add(b,[0,.037,0]),.115,.11,'steel')
        g.group('Quarterdeck stairs '+side)
        slope = (SHOULDER-TRANSITION)/(SIDE-TIP)
        u = np.array([s,0,slope])/np.hypot(1,slope)
        out = np.array([s*slope,0,-1])/np.hypot(1,slope)
        p = np.array([s*5.2,0,wall(5.2)])
        def pt(x,y,d):
            return p+u*x+[0,y,0]+out*d
        for sign in (-1,1):
            a=pt(.48*sign,LOW,2.38)
            b=pt(.48*sign,HIGH,-.11)
            g.beam(a,b,.074,.142,'haze')
            g.rail([a,b],height=.87,spacing=1.89)
        for k in range(12):
            q=pt(0,LOW+(k+.76)*(HIGH-LOW)/12,2.38-(k+.5)*2.49/12)
            g.beam(q-.49*u,q+.49*u,.275,.066,'light' if k%4==3 else 'steel')
        for u0,u1 in ((-3.99,-.61),(.61,3.8)):
            g.rail([pt(u0,HIGH,-.17),pt(u1,HIGH,-.17)],r=.026)
        for x in (-2.32,2.07):
            g.beam(pt(x-.583,5.75,.012),pt(x+.583,5.75,.012),.102,1.86,'steel')
            g.beam(pt(x-.485,5.75,.077),pt(x+.485,5.75,.077),.038,1.66,'haze')
            for k in range(5):
                g.beam(pt(x-.37,6.17+.083*k,.11),pt(x+.37,6.17+.083*k,.11),.041,.036,'rail')
            g.beam(pt(x+.15,5.67,.132),pt(x+.37,5.67,.132),.077,.058,'light')
        g.group('Quarterdeck fittings '+side)
        g.block((s*4.76,HIGH+.04,-57.12),(1.36,.18,1.77),'steel',.12,'haze')
        g.block((s*4.76,HIGH+.16,-57.12),(1.12,.084,1.59),'light',.12,'haze')
        g.box((s*4.76,HIGH+.225,-57.12),(.25,.058,.068),'rail')
        g.rod((s*5.94,HIGH,-59.89),(s*5.94,HIGH+1.23,-59.89),.143,'steel',10)
        g.rod((s*5.94,HIGH+1.13,-59.89),(s*5.94,HIGH+1.41,-59.89),.27,'light',10)
        g.rod((s*5.94,HIGH+1.41,-59.89),(s*5.94,HIGH+1.51,-59.89),.249,'haze',10,.165)
    g.group('Aft safety rail')
    g.rail([(-2.31,HIGH,TRANSITION+.21),(2.31,HIGH,TRANSITION+.21)],r=.027)
    g.box((0,5.75,TRANSITION+.017),(3.62,.31,.16),'steel')
    g.box((0,6.34,TRANSITION+.013),(3.81,.061,.14),'light')
    for s in (-1,1):
        g.rod((s*1.82,5.75,TRANSITION-.08),(s*1.82,5.75,TRANSITION-.27),.165,'haze',9)
        g.rod((s*1.82,5.75,TRANSITION-.27),(s*1.82,5.75,TRANSITION-.28),.125,'cream',9)
        g.ring((s*1.58,5.08,TRANSITION-.093),.398,.082,'orange',18,(0,0,1),5)
        for dx,dy in ((.398,0),(-.398,0),(0,.398),(0,-.398)):
            g.box((s*1.58+dx,5.08+dy,TRANSITION-.093),(.164 if dx else .104,.164 if dy else .104,.168),'cream')
