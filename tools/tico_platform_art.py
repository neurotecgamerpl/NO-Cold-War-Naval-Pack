"""Original exterior artwork for the two deck displays and the stern rack."""
import numpy as np

from tico_hull import deck
from tico_draw import circle
from tico_round_art import display


def _plinth(g, i, s, h, z):
    g.group('Tico structure Plinth '+str(i))
    g.block((0,h+.153,z),(6.17,.73,4.14),'deck',.42,'steel',.055)
    g.block((0,h+.501,z),(6.08,.055,4.05),'rail',.41,'rail')
    g.rod((0,h+.51,z),(0,h+.657,z),1.025,'steel',20,.967)
    for u in (-1,1):
        x = u*1.443
        # Recessed dark opening just above the solid deck. Its lip and runners
        # stay with the plinth while the hatch moves outward on a separate node.
        k=z+.416*s
        g.block((x,h+.535,k),(.914,.014,.934),'charcoal',.058,'black')
        for d in (-1,1):
            g.box((x+d*.456,h+.554,k),(.032,.050,.96),'steel')
            g.block((x+u*.49,h+.57,k+.494*d),(1.974,.09,.078),'haze',.02,'steel')
            g.box((x+u*.49,h+.617,k+.494*d),(1.864,.012,.024),'charcoal')
            for n in (-.41,.42,1.37):
                g.rod((x+n*u,h+.61,k+d*.494),(x+n*u,h+.631,k+d*.494),.022,'silver',6)
        g.group(f'Rail door {i} {int(u>0)}',(x,h+.617,k))
        g.block((x,h+.615,k),(.963,.067,.948),'rail',.036,'steel')
        g.block((x,h+.658,k),(.945,.033,.913),'steel',.055,'haze',.019)
        for d in (-1,1):
            g.box((x+d*.371,h+.678,k),(.039,.015,.811),'light')
            g.block((x+u*.278,h+.68,k+.273*d),(.067,.017,.127),'rail',.018,'steel')
        g.group('Tico structure Plinth '+str(i))
        # Small contrasting enamel accents at the two front corners.
        q = np.array((x,h+.54,z+1.562*s))
        v = np.array((.95*u,.31,0.))
        g.block(q-(0,.008,0),(.54,.094,.404),'steel',.072,'haze')
        g.rod(q-.182*v,q+.178*v,.188,'light',10,.135)
        g.rod(q+.149*v,q+.217*v,.117,'rail',10)
        g.rod(q+.205*v,q+.413*v,.093,'red',10,.075)
        for t in (-1,1):
            g.box((u*2.63,h+.534,z+t*1.421),(.366,.024,.094),'steel')


def _housing(g, i, s, p, h):
    _,y,z = p
    g.group('Rail pedestal '+str(i),p)
    for a,b,r,c in [(h+.62,h+.776,.923,'light'),(h+.767,h+.828,.859,'steel'),
                    (h+.81,y-.971,.748,'haze'),(y-1.026,y-.943,.802,'rail'),
                    (y-.948,y-.861,.841,'steel')]:
        g.rod((0,a,z),(0,b,z),r,c,20)
    # A chamfered cuboid with shadow line, narrow rim and two top grilles.
    g.block((0,y-.034,z-.027*s),(1.79,1.703,1.58),'haze',.089,'steel')
    g.block((0,y+.794,z-.027*s),(1.806,.077,1.608),'light',.086,'light',.019)
    for u in (-1,1):
        g.block((u*.385,y+.839,z-.059*s),(.593,.027,1.006),'haze',.046,'steel')
        for k in range(-3,4):
            g.box((u*.385,y+.86,z+(.128*k-.059)*s),(.512,.025,.059),'light')
    g.box((.063,y-.054,z-.822*s),(.436,1.48,.057),'steel')
    for k in range(-2,3):
        g.box((.063,y-.04+k*.284,z-.88*s),(.414,.034,.09),'light')
    for u in (-1,1):
        g.box((u*.145+.063,y-.042,z-.858*s),(.046,1.477,.051),'haze')
    g.box((-.49,y+.287,z-.842*s),(.274,.268,.096),'steel')
    g.box((-.49,y+.287,z-.887*s),(.219,.211,.052),'light')
    for u in (-1,1):
        g.box((u*.762,y-.025,z+.761*s),(.037,1.49,.018),'light')
        g.box((u*.604,y-.68,z+.77*s),(.19,.084,.026),'steel')
        g.box((u*.604,y-.68,z+.789*s),(.126,.031,.019),'silver')


def _arm(g, u, s, p):
    _,y,z = p
    x = u*1.443
    def at(a,b,c):
        return x+u*a, y+b, z+s*c

    # Variable profile breaks the otherwise straight silhouette above the box.
    def strip(t, width, back):
        a = width/2
        return [at(dx,t,dz) for dx,dz in [
            (-a+.043,back),(-a,back+.052),(-a,.056),(-a+.026,.092),
            (a-.026,.092),(a,.056),(a,back+.052),(a-.043,back)]]
    rows = [(-2.055,.44,-.489),(-.156,.471,-.499),(.023,.471,-.62),
            (.852,.471,-.62),(.96,.465,-.566),(3.988,.317,-.111)]
    for j in range(1,len(rows)):
        g.loft(strip(*rows[j-1]),strip(*rows[j]),'steel' if j==2 else 'haze',
               top='silver' if j==len(rows)-1 else False,
               bottom='steel' if j==1 else False)

    # Recessed-looking inset panels on both visible faces of each arm.
    def profile(t, k):
        return np.interp(t,[row[0] for row in rows],[row[k] for row in rows])

    for q,b,d,w in [(-1.419,-.244,.436,.349),(-.418,-.253,.442,.34),
                    (.494,-.337,.35,.295),(1.583,-.253,.418,.243),
                    (2.301,-.196,.434,.19),(3.051,-.131,.457,.159)]:
        def panel(out,a,depth,height,color):
            # Flush decoration follows the taper on the top half.
            def corner(t,l):
                return at(profile(t,1)/2+a,t,b+l) if out else at(l,t,profile(t,2)-a)
            g.face([corner(q+dt,l) for dt,l in
                    [(-height/2,-depth/2),(-height/2,depth/2),
                     (height/2,depth/2),(height/2,-depth/2)]],
                   color,(u,0,0) if out else (0,0,-s))
        for out in (True,False):
            span = min(w, .82*profile(q,1)) if not out else w
            panel(out,.005,span,d,'steel')
            panel(out,.009,span-.049,d-.057,'haze')
            panel(out,.013,span*.48,.096,'light')
            panel(out,.017,span*.26,.036,'steel')
    # The dark vertical stripe and bright thin borders are separate, closed skins.
    g.box(at(0,.944,.099),(.302,6.044,.045),'charcoal')
    for k in (-1,1):
        g.box(at(.142*k,.944,.123),(.035,6.045,.066),'steel')
    for q in (-1.84,-1.128,.074,.686,1.249,2.973,3.951):
        g.box(at(0,q,.155),(.311,.056,.091),'haze')
    # Open silhouette underneath the miniature during its vertical animation.
    g.block(at(0,-2.059,.011),(.592,.058,.204),'steel',.048,'light',.019)
    for edge in (-1,1):
        g.block(at(edge*.419,-2.033,.318),(.073,.111,.525),'steel',.023,'light',.013)
        g.block(at(edge*.334,-2.021,.067),(.198,.112,.128),'haze',.025,'light')
    for q in (.791,.893):
        g.block(at(0,q,-.263),(.484,.047,.725),'steel',.058,'light')


def twin(g, i, s, z, y):
    p = (0,y,z)
    h = deck(z)
    _plinth(g,i,s,h,z)
    _housing(g,i,s,p,h)
    g.group('Rail pair '+str(i),p)
    for u in (-1,1):
        for a,b,r,c in [(.87,.968,.532,'steel'),(.956,1.056,.474,'rail'),
                        (1.049,1.147,.436,'haze'),(1.122,1.28,.315,'steel')]:
            g.rod((a*u,y,z),(b*u,y,z),r,c,14)
        _arm(g,u,s,p)
    for j,u in enumerate((-1,1)):
        position = (u*1.443,y+.29,z+.416*s)
        g.group(f'Standard display {i} {j}',position)
        display(g,'Standard',position,s)
    g.group('Rail pair '+str(i),p)


def _canister(g, index, p, axis, up):
    g.group('Canister '+str(index),p)
    def tube(start,end,r,c,r2=None):
        g.rod(p+start*axis,p+end*axis,r,c,14,r2)
    tube(-2.176,2.176,.25,'haze')
    for end in (-1,1):
        # Stepped, contrasting painted end faces.
        tube(2.083*end,2.18*end,.267,'steel')
        tube(2.176*end,2.208*end,.268,'light',.259)
        tube(2.205*end,2.218*end,.234,'rail')
        tube(2.216*end,2.226*end,.216,'tan',.202)
        g.face(p+2.23*end*axis+.164*circle(axis,14),'cream',end*axis)
        for d in (.632,1.675):
            tube((d-.029)*end,(d+.029)*end,.26,'light')
    for dz,c in [(.248,'steel'),(-.248,'light')]:
        a = p+(0,0,dz)
        g.beam(a-.255*axis,a+.255*axis,.018,.104,c)
        g.beam(a-.182*axis+up*.01,a+.041*axis+up*.01,.024,.039,'silver')


def _frame(g, s, z1, z2, axis, up):
    g.group('Stern cradles')
    z = (z1+z2)*.5
    h = deck(z)
    p = np.array((-4.31,6.53,z))
    w = (z2-z1)*.5+.302
    across = np.array((0,0,w))
    # Clipped feet and open trusses, using the same slant as the display skins.
    for k in (-1,1):
        base = p+axis*(k*1.24)-up*.32
        x = base[0]
        g.block((x,h+.039,z),(.621,.198,2*w+.104),'steel',.071,'light')
        g.box((x,h+.204,z),(.216,.165,2*w-.076),'haze')
        for t in (-1,1):
            a = (x,h+.22,z+t*(w-.087))
            b = base+t*(w-.087)*np.array((0,0,1))
            if b[1]>h+.22:
                g.beam(a,b,.136,.13,'steel')
    for t in (-1,1):
        a = p+t*(w-.087)*np.array((0,0,1))-up*.324
        g.beam(a-axis*1.563,a+axis*1.563,.149,.124,'steel')
        g.beam((a[0]-s*.903,h+.19,a[2]),a+axis*.756,.09,.079,'haze')
        g.beam((a[0]+s*1.026,h+.19,a[2]),a-axis*.591,.105,.093,'light')
    for d in (-1.51,-.124,1.51):
        a = p+d*axis
        lo,hi = a-up*.277,a+up*.849
        for c in (-1,1):
            g.beam(lo+c*across,hi+c*across,.054,.068,'light')
        for center in (lo,hi):
            g.beam(center-across,center+across,.062,.054,'haze')
        g.beam(lo,hi,.048,.084,'steel')


def bank(g):
    for k,(z1,z2) in enumerate(((-82.51,-81.74),(-80.66,-79.92))):
        s = 1 if k==0 else -1
        axis = np.array((.819*s,.574,0))
        up = np.array((-.574*s,.819,0))
        _frame(g,s,z1,z2,axis,up)
        for i,z in enumerate((z1,z2)):
            for j in (0,1):
                p = np.array((-4.31-.31*s*j,6.53+.47*j,z))
                _canister(g,k*4+i*2+j,p,axis,up)
    g.group('Stern cradles')
