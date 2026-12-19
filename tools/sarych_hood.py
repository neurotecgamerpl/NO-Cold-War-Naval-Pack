"""Prj.956 and 1164 shared game art. Local XYZ frame: right, up, forward.

The dome has a deep parallel recess, two swept flat facets and a raised
asymmetric gallery. All small details share the existing ship paint atlas.
"""
from math import cos, sin, tau, pi
import numpy as np
from tico_draw import circle, unit
from sarych_moving import insert, PITCH_Z, CHEEK_Z

X,Y,Z=np.eye(3)
SHELL='#85969f'
FACE='#778891'
BORDER='#647680'
SHADOW='#475962'
RIM='#99a9b0'
LINO='#975344'
# Draw each side as a sequence of nested U sections. The two vertical walls
# are parallel, including where the crown curves inwards above the drum.
# h, width, back, front edge, outer extent of flat cheek
STATIONS=np.array([
    (.010,2.704,2.48,2.590,1.980),
    (.066,2.745,2.53,2.620,1.965),
    (.210,2.75,2.55,2.636,1.923),
    (.475,2.75,2.55,2.646,1.841),
    (.760,2.75,2.55,2.650,1.764),
    (1.09,2.742,2.54,2.649,1.670),
    (1.39,2.720,2.512,2.644,1.591),
    (1.63,2.671,2.462,CHEEK_Z,1.520),
    (1.88,2.604,2.39,2.590,1.473),
    (2.12,2.508,2.29,2.535,1.427),
    (2.32,2.391,2.184,2.449,1.390),
    (2.52,2.241,2.043,2.340,1.356),
    (2.70,2.077,1.869,2.209,1.327),
    (2.86,1.903,1.684,2.062,1.295),
    (2.99,1.713,1.509,1.872,1.266),
    (3.10,1.535,1.307,1.68,1.213),
    (3.19,1.372,1.106,1.424,1.146),
    (3.252,1.225,.904,1.164,1.091),
    (3.286,1.126,.730,.904,1.047),
    (3.300,1.056,.558,.630,1.011)
])

def level(h):
    return [np.interp(h,STATIONS[:,0],col) for col in STATIONS[:,1:].T]


def section(row):
    h,w,b,c,edge=row
    f=c-.42*(edge-.941)
    # Upper return curves back over the drum, keeping the recess dark.
    inset=np.interp(h,[.01,1.9,2.52,2.7,2.86,2.99,3.10,3.19,3.252,3.286,3.30],
                    [-.919,-.919,-.636,-.439,-.212,-.068,.008,.024,.035,.038,.040])
    row=[(0,inset),(.839,inset),(.889,inset+.037),(.889,c-.041),(.919,c),(.941,c),(edge,f)]
    # Tangent transition into the sides. The bottom of the dome is nearly round.
    a0=np.arcsin(edge/w)
    for a in np.linspace(a0,pi/2,11)[1:]:
        row.append((w*sin(a),.04+(f-.04)*cos(a)/cos(a0)))
    row.append((w,-.22))
    for a in np.linspace(0,pi/2,14)[1:-1]:
        row.append((w*cos(a),-.22-(b-.22)*sin(a)))
    row.append((0,-b))
    return np.array([(x,h,z) for x,z in row])


def hood(g):
    half=np.array([section(row) for row in STATIONS])
    for side in (-1,1):
        rings=half*(side,1,1)
        for start,end,shade in [(0,1,'deck'),(1,2,'rail'),(2,3,SHADOW),(3,4,BORDER),(4,5,RIM),
                                (5,6,FACE),(6,rings.shape[1]-1,SHELL)]:
            strip=rings[:,start:end+1]
            normals=np.zeros_like(strip)
            faces=[]
            for j in range(len(strip)-1):
                for k in range(strip.shape[1]-1):
                    a,b,c,d=(j,k),(j,k+1),(j+1,k+1),(j+1,k)
                    for tri in ((a,b,c),(a,c,d)):
                        if side<0:tri=tri[::-1]
                        v=np.array([strip[t] for t in tri])
                        n=unit(np.cross(v[1]-v[0],v[2]-v[0]))
                        for t in tri:normals[t]+=n
                        faces.append((tri,n,v))
            if start==6:normals[:,-1,0]=0
            for tri,n,v in faces:
                ns=[unit(normals[t]) for t in tri]
                g.put(v,shade,[q if n@q>.45 else n for q in ns])
        for ring,up,col in ((rings[0],-Y,'steel'),(rings[-1],Y,SHELL)):
            # Bridge the concave notch to the widest point of each half.
            split=int(np.argmax(abs(ring[:,0])))+1
            cap=[(0,1,-1),(1,2,split)]
            cap.extend((2,j,j+1) for j in range(3,split))
            cap.extend((1,j,j+1) for j in range(split,len(ring)-1))
            for a,b,c in cap:
                g.face([ring[a],ring[b],ring[c]],col,up)


def pipe(g,path,r=.016,c=RIM,n=5):
    """Sweep a single continuous strip over successive bends."""
    path=np.asarray(path)
    d=np.diff(path,axis=0)
    d/=np.linalg.norm(d,axis=1)[:,None]
    tangents=[d[0]]+[unit(a+b) for a,b in zip(d,d[1:])]+[d[-1]]
    v=circle(d[0],n)[0]
    angles=np.arange(n)*tau/n
    for j,(q,t) in enumerate(zip(path,tangents)):
        v=unit(v-t*(t@v))
        w=np.cross(t,v)
        normals=np.outer(np.cos(angles),v)+np.outer(np.sin(angles),w)
        edge=q+r*normals
        if j:
            for k in range(n):
                g.put([last[k-1],last[k],edge[k]],c,[old[k-1],old[k],normals[k]])
                g.put([last[k-1],edge[k],edge[k-1]],c,[old[k-1],normals[k],normals[k-1]])
        old,last=normals,edge


def stair(g,a,b,d,r=.016,c=RIM):
    a,b,d=map(np.asarray,(a,b,d))
    e=unit(b-a)*.029
    f=unit(d)*.029
    pipe(g,[a,a+d-f,a+d+e,b+d-e,b+d-f,b],r,c)


def front(x,h):
    return level(h)[2]-.42*(x-.941)


def gear(g):
    # Curved rows of individual U silhouettes, with flush edge dots.
    for sign in (-1,1):
        for h in (.245,.633,1.019,1.405,1.791,2.177,2.542,2.844,3.073):
            width=min(.372,level(h)[3]-1.025)
            a=np.array([sign*1.013,h,front(1.013,h)-.016])
            b=np.array([sign*(1.013+width),h,front(1.013+width,h)-.016])
            step=np.array([sign*.042,.046+max(0,h-1.6)*.04,.132])
            stair(g,a,b,step,.015,'light')
        for h in np.arange(.15,3.19,.175):
            o=np.array([.958*sign,h,front(.958,h)-.008])
            g.rod(o,o+.023*Z,.019,BORDER,5,caps=False)
            g.face(o+.023*Z+circle(Z,5)*.019,RIM,Z)
        for h in (.585,1.245):
            o=np.array([sign*1.465,h,front(1.465,h)])
            g.rod(o-.02*Z,o+.069*Z,.054,SHADOW,8,.041)
            g.rod(o+.051*Z,o+.099*Z-.114*Y,.021,'light',6)
        o=np.array((sign*1.243,2.965,1.465))
        g.ring(o+.164*Y,.081,.024,BORDER,10,(sign*.64,0,.76),5)
        g.beam(o-.207*Y,o+.118*Y,.105,.067,FACE)
    # A thin horizontal break runs around the pressed silhouette.
    for h in (.584,1.646):
        ring=section([h,*level(h)])
        for sign in (-1,1):
            points=ring[6:]*[sign,1,1]
            points+=np.array([unit(v*[1,0,1]) for v in points])*.007
            for a,b in zip(points,points[1:]):
                g.face([a,b,b+.011*Y,a+.011*Y],BORDER,(a+b)*[1,0,1])


def gallery(g):
    # Offset, round-sided lookout with a sloping scalloped cut at the front.
    x,z=1.733,.872
    def point(a,y):
        return np.array([x+.787*cos(a),y,z+1.228*sin(a)])
    def roof(a):
        return point(a,3.37-.84*max(0.,sin(a)-sin(pi*3/22)))
    angles=np.linspace(0,tau,45)
    for l,r in zip(angles,angles[1:]):
        a,b=point(l,.53),point(r,.53)
        c,d=roof(r),roof(l)
        left=unit((a-[x,.53,z])*[1/.787**2,1,1/1.228**2])
        right=unit((b-[x,.53,z])*[1/.787**2,1,1/1.228**2])
        g.put([a,d,c],SHELL,[left,left,right])
        g.put([a,c,b],SHELL,[left,right,right])
    arc=np.array([roof(t) for t in angles[:-1]])
    g.face(arc[[i for i in range(-25,4)]],SHELL,Y)
    g.face(arc[3:20],RIM,Y+Z)
    # Arched rain hood and three recessed, tinted panes.
    centre=np.array([x,3.366,z+.084])
    def arch(w,h,at):
        return np.array([centre+np.array((w*u,h*v,at)) for u,v in
            [(-1,0),(-1,.68),(-.86,.94),(-.61,1),( .61,1),(.86,.94),(1,.68),(1,0)]])
    g.loft(arch(.399,.427,-.622),arch(.399,.427,.47),SHELL,SHADOW)
    g.loft(arch(.364,.396,.47),arch(.364,.396,.501),'rail','black')
    for s in (-1,1):
        g.box(centre+[s*.370,.145,.506],(.041,.312,.107),FACE)
    for j in (-1,0,1):
        g.box(centre+[j*.207,.157,.511],(.205,.281,.040),'steel')
        g.box(centre+[j*.207,.159,.538],(.165,.228,.018),'#463f45')
        g.box(centre+[j*.207,.247,.549],(.153,.032,.006),'#a29a85')
    g.box(centre+[0,.338,.523],(.696,.047,.147),BORDER)
    for k in (-1,1):
        g.rod(centre+[k*.346,.369,.401],centre+[k*.346,.369,.538],.021,SHELL,7)
    g.box(centre+[0,.034,.515],(.722,.052,.095),RIM)
    for i in range(4):
        h=.36+i*.368
        # The outer row follows the shell, ending below the upper door.
        a=np.array([2.635,h,.541])
        b=np.array([2.487,h,1.014])
        stair(g,a,b,[.218,.049,.043],.019)
    g.rod([1.727,2.513,2.05],[1.727,2.513,2.218],.057,'rail',8)
    g.box([1.727,2.462,2.204],(.156,.021,.063),RIM)


def oval(o,up,right,h,w,n=8):
    pts=[]
    for s in (-1,1):
        for a in np.linspace(0,pi,n+1):
            pts.append(o+s*(up*(h-w+w*sin(a))+right*w*cos(a)))
    return np.array(pts)


def door(g,o,out,w,h):
    # Rounded side cover, pressed rim, two hinge plates and dark latch handles.
    U=Y
    R=np.cross(U,out)
    def plate(offset,scale):
        return oval(o+offset*out,U,R,h*scale,w*scale)
    g.loft(plate(-.112,1.048),plate(.079,1.048),FACE,SHADOW)
    g.loft(plate(.079,1),plate(.122,1),BORDER)
    g.loft(plate(.122,1),plate(.149,.955),RIM,SHELL)
    for s in (-1,1):
        p=o+U*(s*h*.58)
        q=p-R*w
        g.beam(q+R*.096+out*.152,q-R*.136+out*.152,.076,.129,FACE)
        g.rod(q-U*.085+.181*out,q+U*.085+.181*out,.037,'light',8)
        q=p+R*w*.848
        g.rod(q+.132*out,q+.231*out,.053,BORDER,8)
        g.beam(q+.21*out-.128*R,q+.21*out+.127*R,.044,.036,'steel')
        g.rod(q+.205*out-.125*R,q+.253*out-.125*R,.025,'charcoal',6)
    q=o+R*(w+.164)
    stair(g,q-.328*U-.033*out,q+.328*U-.033*out,.217*out,.023)
    g.ring(o+.15*out+.296*h*U,.072,.012,'#425f70',12,out,4)


def sides(g):
    door(g,np.array([-2.701,.882,.249]),-X,.387,.733)
    door(g,np.array([2.483,2.486,.684]),X,.372,.665)
    for sign in (-1,1):
        q=np.array([2.45*sign,.804,-1.153])
        d=unit(np.array([.931*sign,0,-.398]))
        g.rod(q-.135*d,q+.134*d,.353,SHADOW,20)
        g.rod(q+.134*d,q+.169*d,.347,SHELL,20,.333)
        for v in circle(d,8):
            a=q+d*.161+v*.296
            g.rod(a,a+.032*d,.028,'steel',5)
        for h in (.123,-.079):
            o=np.array([2.48*sign,h,.115])
            stair(g,o,o-.438*Z,[.442*sign,0,0],.024,BORDER)
        # Lower folding footstep.
        u=sign*X
        o=u*2.568-.09*Y+.097*Z
        for z in (.03,-.437):
            g.beam(o+z*Z,o+z*Z+.32*u,.052,.045,BORDER)
            g.beam(o+z*Z+.31*u,o+z*Z+.19*u-.415*Y,.046,.039,FACE)
        g.rod(o+.193*u-.415*Y+.053*Z,o+.193*u-.415*Y-.46*Z,.03,RIM,8)
    # Low-profile hand rails and small access panel on the crown.
    for x,z,y in [(-1.22,-.444,3.154),(-1.499,.826,3.034)]:
        stair(g,[x,y-.357,z-.42],[x,y-.357,z+.42],[-.045,.528,0],.022,BORDER)
    o=np.array([-.283,3.3,-.284])
    g.block(o+.006*Y,(.802,.036,.606),BORDER,.132)
    g.block(o+.031*Y,(.761,.029,.561),SHELL,.129,RIM,.005)
    stair(g,o+[-.177,.034,0],o+[.177,.034,0],.093*Y,.017,BORDER)
    for h in (.34,.738,1.136,1.535,1.91,2.26,2.572,2.84):
        w,b,c,e=level(h)
        a=np.array([.334,h,-b+.122])
        stair(g,a,a-.668*X,[0,.04,-.256],.021)


def balcony(g):
    g.rod(-.16*Y,-.084*Y,2.487,'steel',48,2.624)
    g.rod(-.084*Y,.008*Y,2.72,BORDER,48,2.72)
    # Narrow platform with a low double scallop, carried by the rotating node.
    g.block([0,.021,2.536],(2.373,.105,1.476),BORDER,.132,FACE)
    g.block([0,.083,2.785],(2.136,.032,.819),'deck',.058)
    for dx in np.linspace(-1,1,13):
        g.box([dx,.103,2.773],(.019,.025,.79),BORDER)
    for dz in np.linspace(2.43,3.130,5):
        g.box([0,.105,dz],(2.077,.018,.021),FACE)
    for k in (-1,1):
        a=np.array([k*.995,.086,3.115])
        g.rod(a,a+.877*Y,.026,RIM,8)
        g.rod(a,a+.087*Y,.053,FACE,8)
        g.rod(a+.874*Y,[k*1.262,.972,2.485],.019,'light',7)
        g.rod(a+.14*Y,[k*1.197,.081,2.469],.018,'light',7)
    g.rod([-.995,.238,3.115],[.995,.238,3.115],.019,RIM,7)
    rail=[]
    for k in (-1,1):
        centre=.49*k
        for a in np.linspace(-pi/2,pi/2,15):
            rail.append([centre+.452*sin(a),.921-.604*cos(a)**.74,3.115])
    rail[0][0]=-.995
    rail[-1][0]=.995
    pipe(g,rail,.019,RIM,7)
    for side in (-1,1):
        g.beam([.857*side,-.023,3.086],[.857*side,-.127,2.345],.085,.082,SHADOW)


def base(g,depth):
    for a,b,r,t,c in [(depth-.22,-1.03,3.54,3.52,'haze'),
                      (-1.03,-.94,3.59,3.63,'steel'),
                      (-.94,-.84,3.61,3.61,LINO),
                      (-.84,-.59,2.19,2.19,FACE),
                      (-.59,-.518,2.215,2.215,RIM),
                      (-.518,-.23,2.21,2.24,SHADOW),
                      (-.23,-.166,2.21,2.21,'rail')]:
        g.rod(Y*a,Y*b,r,c,48,t)
    for k in range(24):
        u=np.array((cos(tau*k/24),0,sin(tau*k/24)))
        a=3.469*u-.84*Y
        g.rod(a,a+.046*Y,.055,'steel',6,.052)
        if k%2==0:
            b=2.21*u-.825*Y
            g.beam(b+.005*Y,b+.559*Y,.075,.062,BORDER)
    # Low metal edge around the walk with a rolled upper lip.
    for a,b,r,t,c in [(-.848,-.631,3.589,3.589,FACE),(-.631,-.848,3.544,3.544,'steel'),
                      (-.631,-.598,3.589,3.600,RIM),(-.598,-.592,3.600,3.542,RIM),
                      (-.592,-.631,3.542,3.544,RIM)]:
        g.rod(Y*a,Y*b,r,c,64,t,caps=False)


def build(g,i,y,z,deck):
    p=np.array((0.,y,z))
    s=1 if i==0 else -1
    rot=np.array([s,1,s])
    def instanced(name,anchor,*parts):
        g.group(name+str(i),anchor)
        for part in parts:part(g)
        for group in g.batch.values():
            for j,(tri,normals) in enumerate(group):
                group[j]=(np.array(tri)*rot+p,None if normals is None else np.array(normals)*rot)
    instanced('AK-130 foundation ',(0.,deck,z),lambda a:base(a,deck-y))
    instanced('Gun mount ',p,hood,gear,gallery,sides,balcony)
    q=p+(0.,1.63,s*PITCH_Z)
    g.group('Gun elevation '+str(i),q)
    insert(g,q,s)

def stencil(ship,palette):
    """Wrap original two-colour game lettering over the cheeks, using a spare tile."""
    from PIL import Image,ImageDraw,ImageFont
    slot=len(palette)
    assert slot<64
    key='Sarych warning paint'
    palette[key]=SHELL[1:]
    def print_tile(atlas,side):
        # Art is generated at the atlas resolution with horizontal UV compression.
        panel=Image.new('RGB',(192,192),SHELL)
        ink=ImageDraw.Draw(panel)
        def label(x,y,word,size,col):
            ink.text((x,y),word,font=ImageFont.truetype('DejaVuSans-Bold.ttf',size),anchor='mm',fill=col)
        label(95,65,'ПРИ',22,'#edefe7')
        label(95,107,'ОПАСНО',31,'#af3028')
        for x in (29,128):
            for h in (61,67,73):
                ink.rectangle((x,h,x+32,h+2),'#e6e9e3')
        i,j=(slot%8)*side,(7-slot//8)*side
        atlas[j:j+side,i:i+side]=np.array(panel)
    def coords(u,v,sign):
        h=.891+.225*v
        section_points=section([h,*level(h)])[6:17]
        # Increase strip index to follow the paint from the front towards the side.
        t=1.86+1.79*(u if sign<0 else 1-u)
        i=int(t)
        a,b=section_points[i:i+2]
        n=unit(np.cross(b-a,Y))
        q=(a+(b-a)*(t-i)+n*.009)*[sign,1,1]
        normal=n*[sign,1,1]
        normal[1]=.093
        return q,unit(normal)
    for k in (0,1):
        name='Gun mount '+str(k)
        p=ship.items[name][0]
        rot=np.array([1-2*k,1,1-2*k])
        faces=[]
        for sign in (-1,1):
            def vertex(u,v):
                q,n=coords(u,v,sign)
                uv=((slot%8+.035+.93*u)/8,(slot//8+.035+.93*v)/8)
                return np.r_[p+q*rot,n*rot,uv]
            for a,b in zip(np.arange(8)/8,np.arange(1,9)/8):
                A,B,C,D=vertex(a,0),vertex(b,0),vertex(b,1),vertex(a,1)
                for tri in ([A,B,C],[A,C,D]):
                    x,y,z=tri
                    if np.cross(y[:3]-x[:3],z[:3]-x[:3])@x[3:6]<0:tri.reverse()
                    faces.append(tri)
        ship.add(name,p,7,np.array(faces))
    return print_tile
