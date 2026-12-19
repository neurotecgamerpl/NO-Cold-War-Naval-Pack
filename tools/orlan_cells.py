"""Recessed foredeck insert and its animated artwork. Coordinates in ship space."""
from math import cos,sin,pi,tau,sqrt
import numpy as np
from orlan_hull import deck

X=np.array((1.,0.,0.))
Y=np.array((0.,1.,0.))
Z=np.array((0.,0.,1.))
AXIS=(Y+Z)/sqrt(2.)
UP=(Y-Z)/sqrt(2.)
GN=(29.625,47.475,6.58,.22)
FT=(48.26,63.7,6.43,7.16)
RUST='#975344'
CAP='#82918e'
LIP='#643b32'
SEA='#667e82'
PANEL='#9d5643'
GY=9.63


def recess(stations,left,right,i):
    """Continuous walk, including both recesses. Keep each shared edge paired."""
    za,zb=stations[i:i+2]
    a,b=left[i:i+2,-1]
    d,c=right[i:i+2,-1]
    faces=[]
    def quad(a,b,c,d):
        faces.extend(((a,b,c),(a,c,d)))
    for start,end,half,low in (GN,FT):
        if zb<start or za>end:
            continue
        def row(z):
            return [np.array([x,deck(z),z]) for x in (-half,half)]
        if zb==start:
            l,r=row(zb)
            return [(a,b,l),(a,l,r),(a,r,d),(r,c,d)]
        if za==end:
            l,r=row(za)
            return [(a,b,l),(l,b,c),(l,c,r),(r,c,d)]
        if not start<=za<end:
            continue
        # The forward bank recedes aft underneath the uncut deck. Bottom
        # vertices share the very same longitudinal interpolation at each rib.
        def floor(z):
            back=(deck(start)-low+.06)*(end-z)/(end-start) if start==GN[0] else 0
            return [np.array([x,low,z-back]) for x in (-half,half)]
        la,ra=row(za);lb,rb=row(zb)
        La,Ra=floor(za);Lb,Rb=floor(zb)
        quad(a,b,lb,la)
        quad(la,lb,Lb,La)
        quad(La,Lb,Rb,Ra)
        quad(Ra,Rb,rb,ra)
        quad(ra,rb,c,d)
        if za==start:
            quad(la,La,Ra,ra)
        if zb==end:
            quad(lb,rb,Rb,Lb)
        return faces
    return [(a,b,c),(a,c,d)]


def bridge(g,a,b,c,flip=False):
    """Join two rings, ordered counterclockwise in the XZ plan view."""
    for k in range(len(a)):
        v=(a[k-1],a[k],b[k],b[k-1])
        g.face(v[::-1] if flip else v,c)


def radial(g,a,b,normals,c,inside=False):
    # Shared normals down each straight generator of the tube.
    if inside:
        a,b,normals=b,a,-normals
    for j in range(len(a)):
        l,k=normals[j-1],normals[j]
        g.put((a[j-1],b[j-1],b[j]),c,(l,l,k))
        g.put((a[j-1],b[j],a[j]),c,(l,k,k))


def rectangle(u,v,w,d):
    t=np.maximum(abs(u),abs(v))
    return np.column_stack((u*w/t,np.zeros_like(u),v*d/t))


def load_mesh(g,tip):
    # This display is hidden by the game when the actor's visible child appears.
    # Preserve the livery, recess and nose cap of the separate game miniature.
    def p(z):
        return tip+(z-5)*AXIS
    rows=[(-5,.375,'rail'),(-4.3,.395,'steel'),(-4.03,.46,'haze'),
          (-2.06,.55,'light'),(.03,.551,'silver'),(.075,.552,'red'),
          (.13,.551,'silver'),(.185,.552,'red'),(1.63,.546,'silver'),
          (3.33,.469,'silver'),(4,.407,'light'),(4.3,.356,'silver')]
    for (a,r,_),(b,q,c) in zip(rows,rows[1:]):
        g.rod(p(a),p(b),r,c,12,q,caps=False)
    g.rod(p(4.30),p(4.31),.35,'charcoal',16)
    g.rod(p(4.31),p(4.70),.218,SEA,16,.114)
    g.rod(p(4.7),tip,.114,SEA,16,.004)
    g.rod(p(-5),p(-4.97),.378,'charcoal',12)


def granit(g,i):
    x=(i%4-1.5)*3.29
    z=45.69-3.57*(i//4)
    p=np.array((x,GY,z))
    base=p-11.69*AXIS
    g.group('Granit cell '+str(i),base)
    theta=np.arange(32)*tau/32
    u,v=np.cos(theta),np.sin(theta)
    n=u[:,None]*X-v[:,None]*UP
    offset=u[:,None]*X+(sqrt(2)*v)[:,None]*Z
    edge=p+rectangle(u,v,1.645,1.785)
    outer=p+.965*offset
    inner=p+.891*offset
    # The lower rim is circular, the intersection with horizontal plating
    # is an ellipse. The bore stays open through the raised deck insert.
    radial(g,base+.965*n,outer,n,'steel')
    radial(g,base+.891*n,inner,n,'charcoal',True)
    g.face(base+.891*n,'black',AXIS)
    bridge(g,outer,edge,RUST)
    bridge(g,inner,outer,'light')
    g.rod(base-AXIS*.047,base,.974,'rail',20)
    for dz in (.22,3.8,7.36,10.36):
        a=base+AXIS*dz
        g.rod(a,a+.097*AXIS,.99,'rail',24,caps=False)
    for j in (-1,1):
        g.box((x+1.505*j,GY+.021,z),(.079,.042,3.49),LIP)
        g.box((x,GY+.02,z+j*1.72),(3.03,.04,.05),LIP)
    # A lip follows the oblique cut exactly, including the back and front.
    for a,b,col in [(.966,1.043,'steel'),(1.043,1.087,CAP)]:
        bridge(g,p+a*offset+.053*Y,p+b*offset+.053*Y,col)
    bridge(g,p+1.087*offset,p+1.087*offset+.053*Y,'steel',True)
    bridge(g,inner,p+.966*offset+.053*Y,'rail')
    s=-1 if x<0 else 1
    for q in (-.98,.98):
        g.block((x+s*1.415,GY+.118,z+q),(.34,.235,.36),'steel',.045,'haze',.037)
    tip=p-.19*AXIS
    g.group('Load '+str(i),tip)
    load_mesh(g,tip)
    # Side hinges, flat chamfered covers, two short raised arms and a
    # gasket on the underside. No rectangular block inside the hull.
    y=GY+.202
    pivot=(x+s*1.424,y,z)
    g.group('G hatch '+str(i),pivot)
    g.block((x,y-.024,z),(2.683,.186,3.187),'steel',.302,CAP,.018)
    g.block((x,y+.102,z),(2.66,.111,3.155),'haze',.296,'light',.069)
    g.block((x,y+.167,z),(2.425,.038,2.911),'light',.26,'haze',.023)
    g.rod((x,y-.135,z),(x,y-.116,z),.569,'rail',20)
    for q in (-.98,.98):
        g.rod((pivot[0],y,z+q-.207),(pivot[0],y,z+q+.207),.109,'steel',12)
        g.beam((x+s*1.407,y+.02,z+q),(x+s*1.246,y+.222,z+q),.103,.106,'light')
        g.box((x+s*.928,y+.232,z+q),(.697,.088,.114),'light')
        g.box((x-s*1.134,y+.193,z+q),(.205,.033,.062),'steel')


def fort(g,i,x,z):
    # One aperture on a shallow, crowned panel; the other seven game rounds
    # are represented exclusively in the magazine counter.
    y=deck(z)+.048
    p=np.array((x,y,z))
    g.group('Fort drum '+str(i),p)
    theta=np.arange(24)*tau/24
    u,v=np.cos(theta),np.sin(theta)
    n=np.column_stack((u,np.zeros_like(u),v))
    def surface(ring):
        a=ring.copy()
        a[:,1]=[deck(q)+.048 for q in a[:,2]]
        return a
    edge=surface(p+rectangle(u,v,1.64,1.93))
    mouth=surface(p+.615*n)
    bridge(g,mouth,edge,PANEL)
    radial(g,p+.615*n-2.15*Y,mouth,n,'charcoal',True)
    g.face(p+.615*n-2.15*Y,'black',Y)
    rim=p+.635*n+.075*Y
    bridge(g,mouth,rim,'steel')
    bridge(g,rim,p+.707*n+.075*Y,'rail')
    bridge(g,p+.707*n+.075*Y,surface(p+.707*n),'steel')
    for s in (-1,1):
        g.box((x-.803,y+.089,z+.57*s),(.227,.192,.224),'steel')
    # Slightly pitched crown as seen in the supplied prop.
    g.group('F hatch '+str(i),(x-.803,y+.145,z))
    g.block((x,y+.135,z),(1.54,.103,1.86),'steel',.105,'haze',.028)
    g.block((x,y+.198,z),(1.50,.048,1.821),'haze',.094,'light',.026)
    corn=np.array([(x+u,y+.222,z+v) for u,v in
            ((-.646,-.868),(-.711,-.803),(-.711,.803),(-.646,.868),
             (.646,.868),(.711,.803),(.711,-.803),(.646,-.868))])
    for j in range(8):
        g.face((corn[j-1],corn[j],(x,y+.357,z-.024)),'haze',Y)
    for q in (-.57,.57):
        g.rod((x-.803,y+.145,z+q-.132),(x-.803,y+.145,z+q+.132),.078,'light',10)
        g.beam((x-.797,y+.175,z+q),(x-.486,y+.28,z+q),.086,.066,'light')
    g.box((x+.716,y+.201,z),(.17,.067,.302),'light')


def build(g):
    for i in range(20):
        granit(g,i)
    # Keep the offset empty lane in the OBJ and its three four-cover runs.
    for i in range(12):
        fort(g,i,(-4.79,-1.51,4.79)[i%3],50.19+3.86*(i//3))
    g.group('Orlan cell deck')
    # Close the margins of the inserts against the surrounding sheer.
    for start,end,half,low in (GN,FT):
        for side in (-1,1):
            x=half*side
            for z0,z1 in zip(np.linspace(start,end,17),np.linspace(start,end,17)[1:]):
                def lip(z):
                    return GY if start==GN[0] else deck(z)+.048
                g.face([(x,deck(zz)-.094,zz) for zz in (z0,z1)]+[(x,lip(zz),zz) for zz in (z1,z0)],RUST,(side,0,0))
            for z in (start,end):
                g.face([(x,deck(z)-.087,z),(0,deck(z)-.087,z),(0,lip(z),z),(x,lip(z),z)],RUST,(0,0,-1 if z==start else 1))
    # Edges of the 3.28-wide plates are -6.43, -3.15, .13, 3.15, 6.43.
    for j in range(4):
        z=48.26+j*3.86
        g.face([(x,deck(zz)+.048,zz) for x,zz in ((.13,z),(.13,z+3.86),(3.15,z+3.86),(3.15,z))],PANEL,Y)
    for side in (-1,1):
        for x in (7.07,7.34):
            for z0,z1 in zip([29.43,38.44,47.79,55.78],[38.44,47.79,55.78,64.54]):
                g.rod((x*side,deck(z0)+.21,z0),(x*side,deck(z1)+.21,z1),.072,'steel',7)
        for z in np.arange(29.5,65.,2.15):
            g.box((side*7.205,deck(z)+.089,z),(.52,.187,.109),'haze')
