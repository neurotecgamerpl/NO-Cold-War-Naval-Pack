"""CG-47 silhouettes above the deckhouses, drawn in ship coordinates."""
from math import sin, cos, tau


def _wire(g, a, b, r=.014, shade='rail'):
    g.rod(a,b,r,shade,4,caps=False)


def _ball(g, x,y,z, r):
    # A thin bead and an off-white belly separate the two shells.
    g.rod((x,y,z),(x,y+.43*r,z),.9*r,'haze',16)
    g.ball((x,y+.58*r,z),(r,.98*r,r),'light',18,10)
    g.rod((x,y+.44*r,z),(x,y+.51*r,z),1.01*r,'steel',18)
    g.rod((x,y+.56*r,z),(x,y+.6*r,z),1.015*r,'silver',18)


def _truck(g,z,y,top):
    g.rod((0,y,z),(0,top,z),.17,'charcoal',10,.101)
    for i in range(3):
        h=top-.88-i*1.29
        g.rod((0,h-.45,z),(0,h,z),.415,'charcoal',12)
        g.rod((0,h-.43,z),(0,h-.37,z),.43,'black',12)
        g.rod((0,h,z),(0,h+.075,z),.404,'rail',12,.32)
    g.rod((0,top-.08,z),(0,top+.035,z),.20,'rail',10)


def _halyards(g,s):
    for i in (1.55,2.60,3.54,5.25):
        a,b=(s*i,29.52,18.1),(s*(4.8+.51*i),20.34,21.8)
        _wire(g,a,b,.021)
        g.rod(b,tuple(v+(w-v)*.0142 for v,w in zip(b,a)),.055,'steel',5)


def _ladder(g,z,a,b):
    # The rungs are separated from the pole and attached by saddle brackets.
    lz=z-.38
    n=round((b-a)/.33)
    for s in (-1,1):
        x=s*.20
        _wire(g,(x,a,lz),(x,b,lz),.03,'rail')
        for i in range(0,n+1,6):
            y=a+(b-a)*i/n
            _wire(g,(x,y,lz),(0,y,z),.045,'charcoal')
    for i in range(1,n):
        y=a+(b-a)*i/n
        _wire(g,(-.2,y,lz),(.2,y,lz),.023,'steel')


def _fore(g):
    g.group('Foremast')
    _ladder(g,18.1,21.4,30.19)
    g.rod((0,21.36,18.1),(0,30.5,18.1),.259,'charcoal',10,.201)
    for side in (-1,1):
        g.box((side*1.06,21.45,22.03),(.44,.12,.48),'steel')
        for i in range(3):
            y=21.4+i*1.76
            z=22.06-i*1.03
            q=(side*1.06,y,z)
            r=(side*1.06,y+1.76,z-1.03)
            g.rod(q,r,.161,'charcoal',6,caps=False)
            _wire(g,q,(0,y,18.1),.083,'charcoal')
            _wire(g,q,(0,y+1.76,18.1),.086,'charcoal')
            _wire(g,q,(-r[0],r[1],r[2]),.072,'charcoal')
        _wire(g,(0,27.18,18.1),(side*4.85,30.31,18.1),.093,'charcoal')
        _wire(g,(0,28.80,18.1),(side*1.36,30.25,20.7),.08,'charcoal')
        g.rod((side*1.5,30.16,18.1),(side*1.5,29.52,18.1),.056,'rail',5)
        g.rod((side*5.39,30.16,18.1),(side*5.39,29.52,18.1),.056,'rail',5)
        _wire(g,(side*1.5,29.52,18.1),(side*5.45,29.52,18.1),.04)
        _halyards(g,side)
    g.block((0,26.78,20),(3.45,.34,4.06),'haze',.63,'deck')
    _ball(g,0,26.95,20.38,1.49)
    g.box((0,30.33,18.1),(11.5,.34,.81),'haze')
    g.box((0,30.51,18.1),(11.52,.04,.79),'deck')
    g.block((0,30.32,17.35),(3.15,.36,1.45),'haze',.28,'deck')
    g.block((.91,30.32,19.86),(2.93,.36,3.17),'haze',.21,'deck')
    g.rail([(-1.48,30.5,17.82),(-1.48,30.5,16.79),(1.48,30.5,16.79),
            (1.48,30.5,17.82)])
    g.rail([(-.48,30.5,18.45),(-.48,30.5,21.3),(2.23,30.5,21.3),(2.23,30.5,18.45)])
    g.rod((5,30.45,18.11),(5,30.81,18.11),.18,'steel')
    g.rod((5,30.81,18.11),(5,36.54,18.11),.095,'silver',8,.043)
    _truck(g,18.1,30.46,35.86)
    _nav(g,'high',1.55,30.5,20.35,31.86)


def _main(g):
    g.group('Mainmast')
    _ladder(g,-2.60,13.18,32.27)
    # The three legs converge at different rates; the fore leg extends past
    # the main yard up to the truck. The bottom bays are painted haze grey.
    def leg(side,i):
        return (side*(3.08-.32*i),13.17+i*2.39,-7.37+.382*i)
    def spine(i):
        return (0,leg(0,i)[1],-2.60)
    for i in range(8):
        shade='charcoal' if i>=2 else 'haze'
        g.rod(spine(i),spine(i+1),.29-.013*i,shade,8,.29-.013*(i+1),False)
        _wire(g,leg(-1,i),leg(1,i),.077,shade)
        for s in (-1,1):
            a,b=leg(s,i),leg(s,i+1)
            g.rod(a,b,.157-.006*i,shade,7,.151-.006*i,False)
            _wire(g,a,spine(i),.091,shade)
            _wire(g,a,spine(i+1),.087,shade)
            _wire(g,a,leg(-s,i+1),.079,shade)
            if i<2:
                _wire(g,b,spine(i),.063,shade)
    for s in (-1,1):
        g.box((s*3.08,13.24,-7.37),(.53,.19,.53),'steel')
        # Galleries and the open triangular braces under them.
        g.rod(leg(s,3),(s*1.06,26.86,-10.65),.132,'charcoal',6)
        g.rod(leg(s,7),(s*.91,32.33,-7.29),.088,'charcoal',6)
        g.rod(spine(7),(s*3.35,32.33,-2.62),.1,'charcoal',6)
        g.rod(spine(8),(s*1.61,34.8,-1.34),.091,'charcoal',6)
        g.rod((s*2.75,32.42,-2.61),(s*2.75,36.08,-2.61),.077,'silver',8,.041)
        g.rod((s*5.83,32.42,-2.61),(s*5.83,34.51,-2.61),.071,'silver',8,.029)
        _wire(g,(s*1.88,31.58,-2.67),(s*6.66,31.58,-2.67),.038)
        for i in range(4):
            x=s*(1.9+1.57*i)
            _wire(g,(x,32.25,-2.67),(x,31.58,-2.67),.031)
            foot=(s*(1.85+i*.5),15.91,3.55)
            _wire(g,(x,31.58,-2.67),foot,.022)
            g.rod(foot,(foot[0],16.03,foot[2]),.072,'steel',5)
    g.block((0,13.24,-2.6),(.87,.21,.87),'steel')
    g.block((0,26.77,-8.22),(2.93,.34,6.34),'haze',.23,'deck')
    g.rail([(-1.4,26.94,-5.58),(-1.4,26.94,-11.19),(1.4,26.94,-11.19),(1.4,26.94,-5.58)])
    g.box((0,32.33,-2.63),(13.65,.34,1.01),'haze')
    g.box((0,32.51,-2.63),(13.65,.04,1.01),'deck')
    g.block((0,32.32,-5.11),(2.22,.36,4.93),'haze',.25,'deck')
    g.rail([(-1.02,32.5,-3.16),(-1.02,32.5,-7.34),(1.02,32.5,-7.34),(1.02,32.5,-3.16)])
    g.rod((0,34.6,-1.36),(0,34.94,-1.36),2,'haze',12)
    g.rod((0,34.94,-1.36),(0,34.98,-1.36),2,'deck',12)
    g.rail([(1.91*cos(i*tau/12),34.98,-1.36+1.91*sin(i*tau/12)) for i in range(13)],
           height=.59,r=.021)
    _ball(g,0,34.97,-.86,1.02)
    _truck(g,-2.60,32.27,41.45)
    g.rod((0,41.35,-2.6),(0,41.49,-2.6),.48,'light',14,.43)
    g.rod((0,41.49,-2.6),(0,41.58,-2.6),.43,'silver',14,.18)
    _aerial(g)


def _aerial(g):
    # A shallow curved frame made from bars, showing real sky through the mesh.
    z=-9.52
    g.rod((0,26.92,z),(0,27.15,z),.66,'steel',12,.49)
    g.rod((0,27.15,z),(0,28.10,z),.46,'haze',12,.34)
    g.rod((0,27.63,z),(0,27.86,z),.49,'rail',12)
    g.group('Air search',(0,28.18,z))
    g.rod((0,28.04,z),(0,28.38,z),.43,'charcoal',10)
    g.box((0,28.34,z),(1.6,.245,.85),'rail')
    def edge(u,v):
        return 2.98*u,29.88+1.29*v, z+.78-.78*u*u-.51*v-.26*v*v
    for v in range(-5,6):
        w=.85 if abs(v)==5 else 1.
        for u in range(-3,3):
            _wire(g,edge(w*u/3,v/5),edge(w*(u+1)/3,v/5),.041 if abs(v)==5 else .021,'charcoal')
    for u in range(-10,11):
        for v in (-1,0):
            if abs(u)==10:
                _wire(g,edge(u/10,v*.8),edge(u/10,(v+1)*.8),.049,'rail')
            elif abs(u)==9:
                _wire(g,edge(u/10,v*.93),edge(u/10,(v+1)*.93),.024,'rail')
            else:
                _wire(g,edge(u/10,v),edge(u/10,v+1),.029,'rail')
    for s in (-1,1):
        for v in (-1,1):
            _wire(g,edge(.85*s,v),edge(s,.8*v),.049,'rail')
        _wire(g,edge(.79*s,-1),(s*.58,28.32,z),.119,'charcoal')
        _wire(g,edge(.46*s,1),(s*.58,28.32,z),.077,'charcoal')
        _wire(g,edge(.62*s,-1),(s*1.08,29.4,z-1.42),.059,'rail')
        _wire(g,(s*1.08,29.4,z-1.42),(s*.2,28.33,z),.06,'rail')
    g.box((0,29.4,z-1.42),(2.36,.18,.21),'light')
    g.rod((0,28.23,z),(0,29.4,z-1.42),.136,'steel',8,.078)


def _nav(g,name,x,bottom,z,y):
    g.rod((x,bottom-.05,z),(x,y-.05,z),.116,'haze',10,.094)
    g.rod((x,y-.27,z),(x,y-.08,z),.19,'rail',10)
    g.group('Navigation '+name,(x,y,z))
    g.box((x,y,z),(2.06,.158,.32),'light')
    g.box((x,y+.025,z+.161),(1.97,.086,.016),'white')
    g.box((x,y-.015,z),( .29,.25,.35),'haze')


# Common drawing frame for the shell, edge trim, front struts and rear boss.
# The same frame is mirrored at the stern. All nodes retain their old origins.
_DISHES=((-3.4,22.94,23.5),(3.4,22.94,23.5),
         (-5.1,25.29,-19.3),(-2.73,22.57,-24.))


def _dish(g,index,x,y,z):
    import numpy as np
    s=1 if index<2 else -1
    pivot=(x,y+2.18,z)
    origin=np.array((x,y+2.61,z+.40*s))
    axis=np.array((0.,.543,.84*s))
    axis/=np.linalg.norm(axis)
    lateral=np.array((1.,0.,0.))
    high=np.array((0.,abs(axis[2]),-s*axis[1]))
    steps=24
    radial=[cos(tau*i/steps)*lateral+sin(tau*i/steps)*high for i in range(steps)]
    def at(r,i,depth):
        return origin+radial[i%steps]*r+axis*depth

    def axial(a,b,r,paint,n=12,end=None):
        g.rod(at(0,0,a),at(0,0,b),r,paint,n,end)

    g.group('Dish base '+str(index),pivot)
    g.rod((x,y-.03,z),(x,y+.11,z),.8,'steel',16)
    g.rod((x,y+.11,z),(x,y+.43,z),.74,'haze',14,.55)
    g.rod((x,y+.42,z),(x,y+.59,z),.61,'rail',14)
    g.rod((x,y+.58,z),(x,y+1.86,z),.57,'light',14,.45)
    # End the neck well behind the back skin, with a matching angled pad.
    axial(-.71,-.26,.322,'haze',14,.234)
    axial(-.285,-.177,.285,'steel',16,.312)
    axial(-.179,-.042,.316,'haze',16,.355)
    for side in (-1,1):
        g.beam((x+side*.49,y+1.42,z),(x+side*.49,y+2.16,z+.14*s),.28,.25,'haze')
    def cross(a,b,r,c,r2=None):
        g.rod((x+a,y+2.14,z+.09*s),(x+b,y+2.14,z+.09*s),r,c,14,r2)
    cross(-.82,.82,.31,'haze')
    for side in (-1,1):
        cross(side*.759,side*.81,.319,'steel')
        cross(side*.81,side*.836,.318,'light',.288)
        cross(side*.832,side*.86,.213,'steel')

    g.group('Dish '+str(index),pivot)
    # Two curved skins with opposite windings, joined by a continuous rolled rim.
    def ring(r,offset):
        return [at(r,i,.24*r*r+offset) for i in range(steps)]
    def skin(offset,direction,paint):
        last=None
        for r in (0.,.33,.66,.97,1.225,1.31):
            pts=ring(r,offset)
            normals=[direction*(axis-.48*r*vec)/(1+(.48*r)**2)**.5 for vec in radial]
            if last is not None:
                for i in range(steps):
                    # The rim is part of the closed skin, not an overlapping disk.
                    face='light' if r==1.31 and direction>0 else paint
                    def strip(points,ns):
                        if direction*s<0:
                            points=points[::-1]
                            ns=ns[::-1]
                        g.put(points,face,ns)
                    strip((last[i-1],pts[i-1],pts[i]),(prev[i-1],normals[i-1],normals[i]))
                    if r>.33:
                        strip((last[i-1],pts[i],last[i]),(prev[i-1],normals[i],prev[i]))
            last,prev=pts,normals
        return last
    front=skin(0.,1,'silver')
    rear=skin(-.086,-1,'haze')
    for i in range(steps):
        g.face([front[i-1],front[i],rear[i],rear[i-1]],'steel',radial[i]+radial[i-1])

    # The painted centre cap and each front rod use the same local datum.
    axial(-.013,.044,.157,'light',14,.148)
    axial(.044,.075,.132,'steel',14,.115)
    axial(.07,1.345,.091,'haze',10,.049)
    axial(1.295,1.351,.121,'steel',12,.127)
    axial(1.349,1.496,.126,'rail',12,.099)
    axial(1.495,1.517,.097,'steel',12,.083)

    # Keep the rear ridges on their side of the curved sheet. Separate legs
    # land on pads inside the rim instead of passing through its outer edge.
    for i in range(0,steps,2):
        for r,t in ((.26,.66),(.66,.97),(.97,1.26)):
            a=at(r,i,.24*r*r-.105)
            b=at(t,i,.24*t*t-.105)
            g.rod(a,b,.032,'steel',5,caps=True)
    for i in range(0,steps,steps//4):
        r=1.253
        d=.24*r*r
        # A small pad seats each end. The rods themselves clear both skins.
        foot=at(r,i,d+.049)
        g.rod(at(r,i,d-.029),foot,.055,'steel',8,.043)
        g.rod(foot,at(.102,i,1.378),.0225,'rail',6)
        g.rod(at(r,i,d-.066),at(r,i,d-.16),.055,'steel',8,.052)
        g.rod(at(r,i,d-.157),at(.247,i,-.277),.039,'haze',7)


def build(g):
    _fore(g)
    _main(g)
    g.group('Starboard repeater stand')
    g.rod((5.8,19.09,31.7),(5.8,19.27,31.7),.43,'haze',10,.27)
    _nav(g,'low',5.8,19.1,31.7,19.95)
    for i,base in enumerate(_DISHES):
        _dish(g,i,*base)
