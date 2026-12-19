"""Original meshes in metres. X starboard, Y up, Z forward. No source geometry is imported."""
import math, struct, gzip, pathlib
from collections import defaultdict
from functools import lru_cache
import numpy as np
from math import sin, cos, pi
ROOT=pathlib.Path(__file__).resolve().parents[1]
# Colours are authored sRGB swatches, used by both preview and game.
colors={'hull':'798992','plate':'8c9ca3','light':'afb9ba','deck':'a36048','edge':'63483f','lower':'8c4041','boot':'d4d8d1','steel':'49565a','glass':'294551','foam':'d6d3bd','black':'30383c','brass':'857151','body':'c3c6b8','nose':'677676','red':'a34a3c','blue':'557881','walk':'575f63','dome':'768365','white':'dde1db'}
colors.update({'barrel':'56616a','fortlid':'778683','fortdeck':'854d3d','pipe':'737c79'})
colors['fracture']='ffffff'
colors['fractureLong']='ffffff'
hull_edges=(-92.4,-77,-61,-45,-25,-12,0,15,30,44,62,76.8,93.2)
hull_stations=np.loadtxt(ROOT/'tools'/'hull_offsets.csv',delimiter=',',skiprows=1)
def deck_height(z):
 return float(np.interp(z,hull_stations[:,0],hull_stations[:,1]))
nodes={}
def group(name,p=(0,0,0)):
 global node
 if name not in nodes:nodes[name]=(np.array(p,dtype=float),defaultdict(list))
 node=nodes[name]
def V(a):return np.array(a,float)
def unit(v):return v/np.linalg.norm(v)
def tri(a,b,c,mat,desired=None):
 a,b,c=V(a),V(b),V(c)
 normal=np.cross(b-a,c-a)
 if np.linalg.norm(normal)<1e-8:return
 if desired is not None and np.dot(normal,desired)<0:b,c=c,b;normal=-normal
 node[1][mat].append(([a-node[0],b-node[0],c-node[0]],unit(normal)))
def face(points,mat,out):
 for j in range(1,len(points)-1):tri(points[0],points[j],points[j+1],mat,out)
def bridge(rings,mat,cap=True):
 centers=[np.mean(r,axis=0) for r in rings]
 for j,(a,b) in enumerate(zip(rings,rings[1:])):
  for i in range(len(a)):
   k=(i+1)%len(a);p=[a[i],a[k],b[k],b[i]];face(p,mat,np.mean(p,axis=0)-(centers[j]+centers[j+1])*.5)
 if cap:
  face(rings[0],mat,centers[0]-centers[1]);face(rings[-1],mat,centers[-1]-centers[-2])
def cyl(a,b,r,mat='plate',n=12,r2=None,cap=True):
 a,b=V(a),V(b);d=unit(b-a);u=unit(np.cross(d,(0,1,0) if abs(d[1])<.9 else (0,0,1)));v=np.cross(d,u);r2=r if r2 is None else r2
 vs=np.array([u*cos(i*2*pi/n)+v*sin(i*2*pi/n) for i in range(n)])
 bridge([a+vs*r,b+vs*r2],mat,cap)
def polybox(x,y,z,w,h,l,mat='plate',wt=None,lt=None,bevel=.13):
 wt=w if wt is None else wt;lt=l if lt is None else lt
 def ring(y,w,l):
  a,b=w/2,l/2;c=min(a,b)*bevel
  return [V((x+i,y,z+j)) for i,j in [(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]]
 bridge([ring(y,w,l),ring(y+h,wt,lt)],mat)
def box(x,y,z,w,h,l,mat='plate'):polybox(x,y,z,w,h,l,mat,bevel=0)
def line(a,b,r=.04,m='steel'):cyl(a,b,r,m,6)
def rail(a,b):
 a,b=V(a),V(b);up=V((0,1,0))
 for h in (.48,1.04):line(a+up*h,b+up*h,.031,'light')
 for t in np.linspace(0,1,max(2,round(np.linalg.norm(b-a)/2.45)+1)):
  p=a+(b-a)*t;line(p,p+up*1.04,.04,'light')
def ringline(x,y,z,rx,rz,r,mat,n=40):
 points=[(x+rx*cos(i*2*pi/n),y,z+rz*sin(i*2*pi/n)) for i in range(n)]
 for a,b in zip(points,points[1:]+points[:1]):line(a,b,r,mat)
def house(z,y,w,h,l,wt=None,lt=None):
 polybox(0,y,z,w,h,l,'plate',wt,lt,.24);polybox(0,y+h-.02,z,(wt or w)+.24,.14,(lt or l)+.24,'deck',bevel=.24)
def dish(x,y,z,w,h,ang=0):
 # Parabolic wire reflector with perimeter, ribs and a feed boom.
 def p(u,v,depth=0):
  a=math.radians(ang);d=(u*u+v*v)*.52+depth
  return (x+u*w*.5,y+v*h*.5*cos(a)+d*sin(a),z-v*h*.5*sin(a)+d*cos(a))
 for f in (1,.62):
  pts=[p(f*cos(i*pi/20),f*sin(i*pi/20)) for i in range(40)]
  for a,b in zip(pts,pts[1:]+pts[:1]):line(a,b,.065,'plate')
 for v in np.linspace(-.9,.9,11):
  us=np.linspace(-math.sqrt(1-v*v),math.sqrt(1-v*v),9)
  for a,b in zip(us,us[1:]):line(p(a,v),p(b,v),.036,'steel')
 for i in range(12):
  u,v=cos(i*pi/6),sin(i*pi/6);line(p(0,0),p(u,v),.045,'light')
 for i in [0,2,4]:line(p(cos(i*pi/3),sin(i*pi/3)),p(0,0,1.8),.05,'steel')
 cyl(p(0,0,1.7),p(0,0,2.1),.18,'black',12)
def naval_array(x,y,z,w,h,tilt,octagon=True,reverse=False):
 # Cut-corner net backed by a truss. The front and rear screens have independent profiles.
 slope=math.radians(tilt);sg=-1 if reverse else 1
 def p(u,v,d=0):
  depth=d+.43*u*u
  return V((x+u*w*.5,y+v*.5*h*cos(slope)+depth*sin(slope),z+sg*(-v*.5*h*sin(slope)+depth*cos(slope))))
 def width(v):return (1-.52*max(0,(abs(v)-.18)/.82)) if octagon else 1
 path=[(-width(v),v) for v in (-1,-.18,.18,1)]+[(width(v),v) for v in (1,.18,-.18,-1)]
 for u0,v0 in path:
  line(p(u0,v0),p(u0,v0,-.46),.055,'light')
 for d in (0,-.46):
  for j,(a,b) in enumerate(zip(path,path[1:]+path[:1])):line(p(*a,d),p(*b,d),.09 if d==0 else .06,'plate')
 for v in np.linspace(-1,1,25):
  W=width(v)
  for a,b in zip(np.linspace(-W,W,7),np.linspace(-W,W,7)[1:]):line(p(a,v),p(b,v),.036,'steel')
 for u in np.linspace(-1,1,23):
  v=1 if not octagon or abs(u)<=.48 else .18+.82*(1-abs(u))/.52
  line(p(u,-v),p(u,v),.042,'hull')
 for u in (-.44,0,.44):
  line(p(u,-1,-.46),p(u,1,-.46),.092,'light')
 for v in (-1,0,1):
  line(p(-.44,v,-.46),p(.44,v,-.46),.074,'plate')
 for u in (-.44,.44):
  line(p(u,-1,-.46),p(0,0,-.46),.070,'hull');line(p(0,0,-.46),p(u,1,-.46),.070,'hull')
 cyl(p(0,0,-1.45),p(0,0,-.46),.31,'steel',16)
def disk(x,y,z,r,h,mat):cyl((x,y,z),(x,y+h,z),r,mat,28)
def bollard(x,y,z):
 box(x,y,z,.82,.12,1.15,'steel')
 for k in (-.32,.32):disk(x,y+.12,z+k,.23,.47,'steel')
# The two neighbours evaluate the same cut surface. Tearing moves the split
# along the original loft rather than adding protrusions to the intact ship.
@lru_cache(None)
def hull_profile(z):
 row=[np.interp(z,hull_stations[:,0],hull_stations[:,i]) for i in range(1,10)]
 deck,keel=row[:2]
 levels=np.array([0,.002,.08,.23,.47,.72,.95,.998,1])
 low=np.clip(-.34,keel,deck);high=np.clip(.38,keel,deck)
 bands=np.r_[np.linspace(keel,low,7),np.linspace(low,high,3)[1:],np.linspace(high,deck,8)[1:]]
 widths=np.interp(bands,keel+levels*(deck-keel),[0,*row[2:],row[-1]])
 return bands,widths

# Different seeded profiles on every boundary and on each side of the keel.
height_knots=np.linspace(0,1,16)
cross_knots=np.linspace(-1,1,13)
def make_tears():
 rng=np.random.default_rng(116409)
 tears={}
 for station in hull_edges[1:-1]:
  slope=rng.choice([-1,1])*rng.uniform(1.0,1.5)
  lean=rng.uniform(-1.6,1.6)
  broad=np.interp(height_knots,[0,.32,.67,1],rng.uniform(-1.3,1.3,4))
  noise=rng.uniform(-.95,.95,(len(height_knots),len(cross_knots)))
  tears[station]=noise+broad[:,None]+slope*cross_knots+lean*(height_knots[:,None]-.5)
 return tears
tears=make_tears()
def aperture_clearance(z):
 return min(1.,max(0.,(abs(z+71.32)-1.9)/2.0))

@lru_cache(None)
def hull_point(z,level,signed):
 ys,ws=hull_profile(z);fraction=ws[level]/max(ws[-1],.01)
 across=signed*fraction
 moved=z
 for station,grid in tears.items():
  distance=abs(z-station)
  if distance<5.4:
   moved+=np.interp(across,cross_knots,grid[level])*(1-distance/5.4)*aperture_clearance(z)
   break
 ys,ws=hull_profile(moved)
 y,w=ys[level],ws[level]
 # A crumpled longitudinal joint shared by the port and starboard sections.
 bend=(.84*sin(.46*z+.49*y)+.48*sin(.92*z-.85*y)+.31*sin(1.79*z+1.23*y))
 taper=min(1.,w/2.,max(0.,(z-hull_edges[0])/3.),max(0.,(hull_edges[-1]-z)/3.))
 x=signed*w+(1-abs(signed))*bend*taper*aperture_clearance(z)
 return V((x,y,moved))

def hull_panel(a,b,side):
 z0,z1=a[0],b[0]
 intervals=list(np.linspace(z0,z1,max(2,int(math.ceil((z1-z0)/2.3))+1)))
 cz=-71.32;radius=1.65
 intervals+= [z for z in (cz+radius*cos(k*pi/24) for k in range(25)) if z0<z<z1]
 cuts=sorted(set(intervals))
 top=len(height_knots)-1
 strips=np.linspace(0.,1.,7)
 for lo,hi in zip(cuts,cuts[1:]):
  for j in range(top):
   for t,mat,normal in [(side,'lower' if j<6 else 'boot' if j<8 else 'hull',(side,-.17,0)),
                        (0,'fractureLong',(-side,0,0))]:
    face([hull_point(lo,j,t),hull_point(hi,j,t),hull_point(hi,j+1,t),hull_point(lo,j+1,t)],mat,normal)
  def deck(z,opening):
   if not opening:return [strips]
   r=math.sqrt(max(0,radius**2-(z-cz)**2));w=hull_profile(z)[1][-1]
   return [strips*(4.87-r)/w,(4.87+r)/w+strips*(1-(4.87+r)/w)]
  opening=abs((lo+hi)/2-cz)<radius
  for L,H in zip(deck(lo,opening),deck(hi,opening)):
   for j in range(len(L)-1):
    face([hull_point(lo,top,side*L[j]),hull_point(lo,top,side*L[j+1]),
          hull_point(hi,top,side*H[j+1]),hull_point(hi,top,side*H[j])],'walk',(0,1,0))
 for z,axis in [(z0,-1),(z1,1)]:
  if z not in hull_edges:continue
  mat='fracture' if z in tears else 'hull'
  for j in range(top):
   for t,T in zip(strips,strips[1:]):
    face([hull_point(z,j,side*t),hull_point(z,j,side*T),
          hull_point(z,j+1,side*T),hull_point(z,j+1,side*t)],mat,(0,0,axis))

def footprint(y,h,stations,mat,dx=0):
 # Seven-sided and stepped outlines are easier to loft in plan than with boxes.
 outline=[(dx+w,z) for z,w in stations]+[(dx-w,z) for z,w in stations[::-1]]
 for j,(x,z) in enumerate(outline):
  X,Z=outline[(j+1)%len(outline)]
  face([(x,y,z),(X,y,Z),(X,y+h,Z),(x,y+h,z)],mat,(Z-z,0,x-X))
 for (z,w),(Z,W) in zip(stations,stations[1:]):
  for yy,n in [(y,-1),(y+h,1)]:
   face([(dx-w,yy,z),(dx+w,yy,z),(dx+W,yy,Z),(dx-W,yy,Z)],mat,(0,n,0))
def ladder(x,y,z,height,side=1):
 for dz in (-.24,.24):line((x,y,z+dz),(x,y+height,z+dz),.035,'light')
 for d in np.arange(.16,height,.32):line((x+side*.01,y+d,z-.24),(x+side*.01,y+d,z+.24),.029,'light')
def boat(x,z):
 rows=[(-5.3,.17,9.78),(-4.3,.93,9.9),(-2.6,1.30,10.05),(1.2,1.37,10.09),(3.45,1.03,10.24),(4.65,.53,10.47),(5.26,.04,10.58)]
 for a,b in zip(rows,rows[1:]):
  def section(q,side):
   dz,w,y=q
   return [V((x,y-1.10,z+dz)),V((x+side*w*.67,y-.86,z+dz)),V((x+side*w,y,z+dz)),V((x+side*w*.88,y+.10,z+dz)),V((x+side*w*.65,y-.52,z+dz))]
  for sign in (-1,1):
   A,B=section(a,sign),section(b,sign)
   for i,mat in enumerate(['hull','light','foam','edge']):
    face([A[i],A[i+1],B[i+1],B[i]],mat,(sign if i<2 else -sign,1 if i>=2 else -.15,0))
   midA=V((x,a[2]-.52,z+a[0]));midB=V((x,b[2]-.52,z+b[0]))
   face([A[-1],midA,midB,B[-1]],'walk',(0,1,0))
   for q,P,axis in [(a,A,-1),(b,B,1)]:
    if q is rows[0] or q is rows[-1]:
     face([P[0],P[1],P[2],P[3],P[4],(x,q[2]-.52,z+q[0])],'hull',(0,0,axis))
   line(A[2],B[2],.062,'hull')
 for zz in (-2.60,.20):
  box(x,9.45,z+zz,1.48,.58,.21,'hull')
 for dx in (-.45,.45):box(x+dx,10.39,z+2.10,.51,.37,.085,'glass')
 for dz in (-3.5,-1.7,.1,1.9):box(x,9.85,z+dz,1.87,.13,.31,'edge')
 polybox(x,10.02,z+.55,1.65,.99,3.8,'foam',1.45,2.9)
 for side in (-1,1):
  for dz in (-.52,.23,.98):slab_between([(x+side*.816,10.40,z+dz),(x+side*.816,10.40,z+dz+.51),
       (x+side*.774,10.74,z+dz+.51),(x+side*.774,10.74,z+dz)],(side*.02,0,0),'glass')
def tender_davit(x,z,sign):
 for dz in (-3.0,3.17):
  footx=x-sign*2.15
  disk(footx,deck_height(z+dz)-.03,z+dz,.40,.22,'plate')
  p=V((footx,deck_height(z+dz)+.16,z+dz));k=p+V((sign*.45,3.88,0));end=k+V((sign*1.7,.43,.09))
  line(p,k,.17,'hull');line(k,end,.14,'plate');line(k-[0,.85,0],end,.075,'steel');line(end,(x,9.76,z+dz),.035,'steel')
def life_ring(x,y,z,axis):
 u=V((0,1,0));v=unit(np.cross(u,V(axis)));c=V((x,y,z))
 for k in range(20):
  a=k*pi/10;b=(k+1)*pi/10
  line(c+.40*(u*cos(a)+v*sin(a)),c+.40*(u*cos(b)+v*sin(b)),.095,'foam' if k%5 in (0,1) else 'red')
def fort_deck():
 group('After deck',(0,7.5,-42))
 # Two raised plinths with separate drums. The service plates stay seated.
 polybox(0,7.38,-41.70,10.85,.055,17.72,'fortdeck',10.68,17.54,.18)
 for x in (-3.05,3.05):
  polybox(x,7.420,-41.70,4.52,.20,17.1,'edge',4.43,17.02,.16)
  polybox(x,7.62,-41.70,4.43,.13,17.0,'fortdeck',4.34,16.91,.16)
 for j in range(4):
  for k,x in enumerate((-3.05,3.05)):
   i=2*j+k;z=-47.7+4*j
   group(f'Fort drum {i}',(x,7.75,z))
   disk(x,7.75,z,1.91,.15,'edge');disk(x,7.90,z,1.80,.05,'fortdeck')
   for n in range(8):
    angle=n*pi/4;cx=x+1.23*sin(angle);cz=z+1.23*cos(angle)
    disk(cx,7.949,cz,.485,.053,'black')
    if n==0:group(f'F hatch {i}',(cx-.50,8.025,cz))
    disk(cx,8.00,cz,.459,.073,'fortlid')
    cyl((cx,8.073,cz),(cx,8.092,cz),.459,'fortlid',28,.428)
    if n==0:
     line((cx-.50,8.038,cz-.24),(cx-.50,8.038,cz+.24),.071,'steel')
     group(f'Fort drum {i}',(x,7.75,z))
   # Cast central mechanism, bolted feet and the rectangular bridge.
   for dz in (-.58,.59):
    box(x,7.95,z+dz,.74,.15,.28,'steel')
   polybox(x,8.07,z,.62,.27,1.57,'plate',.54,1.49)
   box(x,8.34,z+.23,.46,.085,.38,'fortlid')
   for dx in (-.19,.19):
    for dz in (-.44,.45):disk(x+dx,8.343,z+dz,.052,.044,'steel')
   line((x-.37,8.18,z-.71),(x+.37,8.18,z-.71),.105,'hull')
 for side in (-1,1):
  for x0 in (6.2,6.65):
   path=[(side*7.68,7.55,-51.8),(side*7.68,7.55,-46.8),(side*x0,7.55,-43.1),(side*x0,7.55,-38.9),(side*7.68,7.55,-35.6),(side*7.68,7.55,-32.1)]
   for a,b in zip(path,path[1:]):line(a,b,.052,'pipe')
   for xx,yy,zz in path:box(xx,7.39,zz,.19,.15,.13,'steel')
 for side in (-1,1):
  for zz in (-49.87,-45.7,-41.7,-37.7,-33.5):
   cyl((side*5.42,7.395,zz),(side*5.42,7.52,zz),.15,'plate',8,.12)
def new_bridge():
 group('Bridge',(0,15,23))
 footprint(7.38,8.18,[(9.1,3.55),(12.7,4.95),(29.2,4.95),(32.4,4.27),(33.85,3.2)],'hull')
 footprint(15.56,2.69,[(12.6,4.94),(29.0,4.96),(31.56,3.09)],'plate')
 shape=[(12.58,4.7),(13.7,6.14),(16.0,7.40),(19.0,6.20),(22.7,5.62),(26.4,6.09),(29.7,5.12),(31.98,3.07)]
 footprint(18.25,.25,shape,'hull');footprint(18.50,.09,shape,'deck')
 footprint(18.59,2.13,[(12.6,4.45),(19.2,4.48),(24.65,4.34),(25.7,5.44),(29.56,5.46),(32.3,3.05)],'plate')
 brow=[(23.95,4.0),(25.7,5.55),(29.7,5.60),(32.51,3.08)]
 footprint(20.72,.17,brow,'deck')
 for side in (-1,1):
  def window(a,b):
   normal=unit(np.cross(V(b)-V(a),(0,1,0)))
   for t in np.arange(.03,.96,1/max(1,round(np.linalg.norm(V(b)-V(a))/.86))):
    p=V(a)+(V(b)-V(a))*t; e=p+unit(V(b)-V(a))*.56
    face([p,e,e+[0,.61,0],p+[0,.61,0]],'glass',normal)
    face([p,e,e+[0,.61,0],p+[0,.61,0]],'glass',-normal)
  window((side*5.48,19.69,25.9),(side*5.48,19.69,29.52));window((side*5.48,19.69,29.57),(side*3.09,19.69,32.33))
  rail((side*6.13,18.60,13.8),(side*7.31,18.60,15.95));rail((side*7.31,18.60,15.95),(side*6.15,18.60,18.95))
  for j in range(9):box(side*4.968,16.65,14.2+1.63*j,.07,.45,.69,'glass')
  for zz in (16.25,22.26,27.8,31.0):
   box(side*4.985,10.1,zz,.09,1.59,.78,'light');box(side*5.038,11.06,zz,.03,.35,.42,'glass')
  life_ring(side*5.03,17.26,22.72,(side,0,0))
 for j in range(7):box((j-3)*.84,19.68,32.34,.59,.63,.08,'glass')
 # Long forward island carrying the two small bow mounts.
 footprint(7.4,5.83,[(34.15,3.65),(35.2,3.88),(54.6,3.88),(56.7,2.9),(57.65,1.15)],'hull')
 footprint(13.23,.20,[(34.15,3.70),(35.2,3.94),(54.6,3.94),(56.7,2.96),(57.65,1.19)],'deck')
 for side in (-1,1):
  for zz in np.arange(36.5,55,2.57):box(side*3.9,11.0,zz,.065,.63,.64,'steel')
  for zz in (36.2,44.1,51.5):ladder(side*3.96,9.05,zz,4.2,side)
 for z,y in ((36.3,15.9),(25.45,23.4)):
  polybox(0,13.43 if z>30 else 20.86,z,2.58,y-(13.43 if z>30 else 20.86),3.35,'plate',1.91,2.35)
  if z>30:bass_tilt(0,y,z)
  else:kite_screech()
 group('Fore mast',(0,25,15))
 tower([(20.72,16.22,8.55,7.10),(31.85,15.08,2.95,3.15)])
 for y,width,zz in ((23.08,8.6,18.0),(25.12,10.4,14.95),(28.72,8.6,11.67),(31.83,3.08,12.12)):
  polybox(0,y,zz,width,.20,2.0 if y<31 else 9.05,'hull')
 for sign in (-1,1):
  line((sign*1.05,26.8,14),(sign*6.18,29.3,10.1),.115,'light')
  line((sign*6.18,29.3,10.1),(sign*1.2,28.5,15.5),.09,'plate')
  line((sign*6.18,29.3,10.1),(sign*5.9,19.48,-14.5),.028,'steel')
  line((sign*5.65,28.84,10.0),(sign*4.7,22.7,10.6),.024,'steel')
  line((sign*5.63,28.77,10.18),(sign*5.12,24.22,10.18),.028,'steel')
  line((sign*5.12,24.22,10.18),(sign*3.1,23.78,14.4),.033,'steel')
  for k,(yy,col) in enumerate([(27.55,'blue'),(26.65,'foam'),(25.75,'red'),(24.85,'brass')]):
   x=sign*(5.6-.11*k);poly=[(x,yy,10.18),(x+sign*.66,yy-.09,10.32),(x+sign*.68,yy-.63,10.38),(x,yy-.51,10.18)]
   face(poly,col,(0,0,1));face(poly,col,(0,0,-1))
  cyl((sign*4.64,25.30,14.8),(sign*4.64,26.39,14.8),.51,'foam',16,.42)
 polybox(0,31.75,17.09,2.05,.20,2.62,'hull')
 palm_frond(0,31.94,18.05,82)
 for side in (-1,1):
  line((side*1.42,30.96,14.16),(side*4.05,30.78,11.49),.12,'hull')
  line((side*1.83,29.27,14.51),(side*4.05,30.78,11.49),.085,'plate')
  polybox(side*4.05,30.68,11.49,1.19,.20,1.32,'hull')
  palm_frond(side*4.05,30.88,11.49,-19*side)
 cyl((0,31.8,9.27),(0,41.18,9.27),.16,'steel',10,.045)
 group('Fore scanner',(0,31.9,15.05));disk(0,31.9,15.05,.92,3.60,'steel')
 for sign in (-1,1):
  line((0,33.85,15.05),(sign*.87,35.48,15.85),.11,'hull')
  line((0,33.45,15.05),(sign*.77,34.34,12.99),.11,'hull')
 naval_array(0,35.65,16.45,5.15,4.16,18,False);naval_array(0,34.4,12.44,4.18,1.5,20,False,True)
def funnels():
 group('Uptakes',(0,13,-21))
 footprint(7.38,3.16,[(-31.33,4.3),(-30.8,5.45),(-11.1,5.48),(-10.0,4.35)],'hull')
 for sign in (-1,1):
  # Broad, flat-sided, outward-canted twin uptakes with their dark caps.
  x=sign*3.54
  polybox(x,10.54,-18.95,4.02,3.54,10.72,'plate',4.31,10.31,.27)
  polybox(x+sign*.18,14.08,-18.42,4.28,4.83,10.31,'plate',4.84,9.74,.27)
  polybox(x+sign*.18,18.91,-18.42,4.86,.75,9.78,'black',4.90,9.7,.25)
  for zz in np.linspace(-22.48,-14.36,14):box(x+sign*.18,19.66,zz,3.70,.09,.13,'steel')
 group('Aft mast',(0,16,-6.8))
 footprint(7.4,2.91,[(-9.28,8.42),(-8.57,10.55),(-2.08,10.55),(-.98,8.0),(5.36,7.4),(7.98,5.5)],'hull')
 # The island roof supports a single tapered shaft all the way to the antenna bearing.
 polybox(0,10.29,-3.95,12.5,3.48,10.65,'hull',11.70,10.15)
 tower([(13.76,-6.12,9.12,6.20),(26.42,-7.38,1.66,1.83)])
 for sign in (-1,1):
  rail((sign*10.17,10.32,-6.27),(sign*10.17,10.32,-4.47))
 group('Aft scanner',(0,26.40,-7.38));disk(0,26.40,-7.38,.74,.27,'steel')
 for sign in (-1,1):
  line((sign*.54,26.59,-7.18),(sign*1.52,28.14,-5.62),.19,'hull')
  line((sign*.49,26.57,-7.46),(sign*1.11,26.01,-10.20),.16,'hull')
 naval_array(0,28.32,-5.2,8.75,9.44,24);naval_array(0,26.1,-10.65,6.70,4.6,28,True,True)

def round_course(x,y,z,levels,mat,segments=40):
 rings=[]
 for h,rx,rz,dx,dz in levels:
  rings.append([V((x+dx+rx*cos(i*2*pi/segments),y+h,z+dz+rz*sin(i*2*pi/segments))) for i in range(segments)])
 bridge(rings,mat)
def fasteners(x,y,z,rx,rz,count,r=.038):
 for j in range(count):
  a=j*2*pi/count
  cyl((x+rx*cos(a),y,z+rz*sin(a)),(x+rx*cos(a),y+.036,z+rz*sin(a)),r,'steel',6)
def slab_between(points,shift,mat):
 a=[V(p) for p in points];d=V(shift);b=[p+d for p in a]
 face(a,mat,-d);face(b,mat,d)
 for j in range(len(a)):
  k=(j+1)%len(a);out=(a[j]+a[k])*.5-np.mean(a,axis=0)
  face([a[j],a[k],b[k],b[j]],mat,out)
def tower(rows):
 # Shared section rings keep all four raked faces continuous across deck levels.
 rings=[]
 for y,z,w,l in rows:
  x=w/2;b=l/2;c=min(x,b)*.16
  rings.append([V((u,y,z+v)) for u,v in [(-x+c,-b),(x-c,-b),(x,-b+c),(x,b-c),(x-c,b),(-x+c,b),(-x,b-c),(-x,-b+c)]])
 bridge(rings,'plate')
def deck_guns():
 # Bases are separate from rotating housings. All pivots below use game artwork coordinates.
 group('AK-130 foundation',(0,8.52,63.18))
 cyl((0,8.25,63.18),(0,9.58,63.18),3.49,'hull',44,3.54)
 cyl((0,9.56,63.18),(0,9.83,63.18),3.85,'deck',44)
 cyl((0,9.82,63.18),(0,10.73,63.18),2.61,'plate',44,2.52)
 disk(0,10.73,63.18,2.60,.13,'steel')
 fasteners(0,9.84,63.18,2.96,2.96,24,.065)
 group('Gun mount 0',(0,10.84,63.18))
 # Faceted carapace with a cutaway in front. The moving mantlet fills the opening.
 outline=[(-2.51,-1.28),(-1.73,-2.36),(-.78,-2.61),(.96,-2.55),(2.08,-1.86),(2.60,-.66),
          (2.65,.70),(2.20,1.74),(1.36,2.22),(.97,2.30),(.97,1.44),(-1.0,1.44),
          (-1.0,2.30),(-1.55,2.22),(-2.57,1.38),(-2.66,-.42)]
 def armor_row(y,scale,dx,dz):
  return [V((dx+scale*x,y,63.14+dz+scale*z)) for x,z in outline]
 rows=[armor_row(*row) for row in [(10.85,1,0,0),(11.25,1.0,0,.02),(12.48,.94,-.10,.09),
       (13.22,.81,-.24,.06),(13.75,.65,-.48,.03),(14.04,.39,-.81,-.02)]]
 for row,nxt in zip(rows,rows[1:]):
  for j,pt in enumerate(row):
   k=(j+1)%len(row);v=row[k]-pt;face([pt,row[k],nxt[k],nxt[j]],'plate',(v[2],0,-v[0]))
 # Concave roof outline needs strips across the two shoulders of the opening.
 for r,n in [(rows[0],-1),(rows[-1],1)]:
  c=np.mean(r,axis=0);c[2]-=.64
  for j in range(len(r)):face([c,r[j-1],r[j]],'plate',(0,n,0))
 for side in (-1,1):
  xx=side*1.12
  slab_between([(xx,11.06,65.35),(xx,11.06,64.32),(xx,13.50,64.12),(xx,12.98,65.18)],(side*.18,0,0),'hull')
  # Tall cast side access plate, recessed cover and ladder rungs.
  x=side*2.50
  polybox(x,11.60,62.63,.18,1.43,.88,'hull',.16,.71)
  box(x+side*.10,11.84,62.63,.07,.87,.53,'steel')
  box(x+side*.14,11.89,62.63,.05,.75,.42,'plate')
  for yy in (11.00,11.18,11.36,11.54):
   line((x+side*.09,yy,62.35),(x+side*.09,yy,62.85),.045,'steel')
  # The reference's projecting work platform has a rounded lip and two underside braces.
  apron=[(side*.02,10.95,64.81),(side*1.03,10.95,64.81),(side*1.06,10.95,66.18),
         (side*.84,10.95,66.77),(side*.42,10.95,66.96),(side*.02,10.95,66.99)]
  slab_between(apron,(0,.086,0),'plate')
  line((side*.70,10.86,64.86),(side*.72,10.96,66.45),.072,'hull')
 polybox(-1.53,13.96,63.79,.61,.27,.68,'hull',.46,.51)
 box(-1.53,14.07,64.05,.32,.11,.08,'glass')
 group('Gun elevation 0',(0,12.47,65.05))
 for x in (-.475,.475):
  polybox(x,12.12,65.03,.82,.77,1.53,'black',.69,1.26,.24)
  for z,Z,r,R,mat in [(64.62,65.43,.287,.29,'black'),(65.43,66.38,.29,.26,'hull'),
      (66.38,67.43,.235,.215,'plate'),(67.43,67.65,.23,.23,'steel'),(67.65,70.22,.177,.142,'hull'),(70.22,71.45,.14,.12,'steel')]:
   cyl((x,12.47,z),(x,12.47,Z),r,mat,32,R,False)
  annulus((x,12.47,71.14),(x,12.47,71.46),.12,.092,'barrel',32)
  cyl((x,12.47,71.11),(x,12.47,71.14),.094,'black',24)
  for dx in (-.18,.18):line((x+dx,12.58,65.66),(x+dx,12.58,66.94),.038,'steel')
  # External return lines curve below the twin barrels and rejoin near the muzzles.
  sign=-1 if x<0 else 1
  path=[(65.48,.23,.03),(66.18,.27,-.11),(66.91,.29,-.39),(67.72,.31,-.47),
        (68.75,.30,-.46),(69.60,.26,-.32),(70.28,.22,-.13),(70.98,.13,-.10),(71.19,.08,-.13)]
  points=[(x+sign*dx,12.47+dy,z) for z,dx,dy in path]
  for a,b in zip(points,points[1:]):cyl(a,b,.055,'barrel',10)
  for zz,dy in [(67.65,-.43),(69.55,-.33),(70.93,-.10)]:
   line((x,12.44,zz),(x+sign*.25,12.47+dy,zz),.040,'steel')
 for i,(x,z,floor,y) in enumerate([(0,48.02,13.43,15.17),(0,53.92,13.43,14.4),
                 (-8.89,-8.25,10.30,10.68),(8.89,-8.25,10.30,10.68),(-8.89,-2.46,10.30,10.68),(8.89,-2.46,10.30,10.68)],1):
  group(f'AK-630 foundation {i}',(x,floor,z))
  disk(x,floor-.04,z,.92,.11,'edge')
  h=y-floor
  round_course(x,floor,z,[(.06,.88,.86,0,0),(.09+.26*h,.86,.84,0,0),(.74*h,.69,.69,0,0),
       (.90*h,.66,.65,0,0)],'hull',32)
  cyl((x,y-.13,z),(x,y-.035,z),.64,'plate',36,.61)
  disk(x,y-.04,z,.55,.055,'steel');fasteners(x,floor+.075,z,.86,.83,14,.034)
  group(f'Gun mount {i}',(x,y,z))
  round_course(x,y,z,[(0,.53,.53,0,0),(.12,.55,.55,0,0),(.255,.55,.55,0,-.013),
      (.34,.545,.54,0,-.015),(.47,.48,.49,0,-.032),(.56,.36,.38,0,-.045),
      (.62,.21,.23,0,-.044),(.643,.046,.068,0,-.04)],'plate',40)
  annulus((x,y+.107,z),(x,y+.14,z),.56,.535,'hull',40)
  for side in (-1,1):
   for j in range(3):
    zz=z-.24+j*.16;xx=x+side*(.525-.035*abs(j-1))
    box(xx,y+.169,zz,.046,.092,.107,'steel')
   line((x+side*.36,y+.43,z-.27),(x+side*.34,y+.50,z-.18),.019,'light')
  cyl((x,y+.30,z+.34),(x,y+.30,z+.55),.15,'black',24,.129)
  group(f'Gun elevation {i}',(x,y+.30,z+.105))
  cyl((x,y+.30,z+.22),(x,y+.30,z+.74),.116,'barrel',24,.105)
  # Long, tapered cooling shroud. The six bores remain distinct at the muzzle.
  annulus((x,y+.30,z+.73),(x,y+.30,z+1.50),.100,.083,'hull',28)
  for j in range(6):
   a=2*pi*j/6;xx=x+.055*cos(a);yy=y+.30+.055*sin(a)
   cyl((xx,yy,z+.70),(xx,yy,z+1.55),.029,'barrel',12)
   annulus((xx,yy,z+1.55),(xx,yy,z+1.619),.029,.019,'barrel',12)
  for zz in (.74,1.46,1.55):annulus((x,y+.30,z+zz),(x,y+.30,z+zz+.039),.108,.079,'steel',26)
def bass_tilt(x,y,z):
 global node
 parent=node
 group('Bass Tilt '+('bow' if x==0 else 'port' if x<0 else 'starboard'),(x,y,z))
 disk(x,y,z,.61,.20,'steel')
 disk(x,y+.19,z,.58,.13,'plate')
 for sign in (-1,1):
  p=x+sign*.43
  slab_between([(p,y+.31,z-.57),(p,y+.31,z+.57),(p,y+1.21,z+.35),(p,y+1.29,z-.32)],(sign*.092,0,0),'hull')
  cyl((p,y+1.19,z),(p+sign*.15,y+1.19,z),.185,'steel',18)
 # Closed cylindrical cover and rounded front face of the small director.
 for z0,z1,r,r1,mat in [(-.68,-.54,.48,.60,'hull'),(-.54,.39,.60,.605,'plate'),(.39,.55,.605,.535,'hull'),(.55,.69,.535,.347,'plate'),(.69,.75,.347,.12,'plate')]:
  cyl((x,y+1.30,z+z0),(x,y+1.30,z+z1),r,mat,30,r1)
 for zz in (-.46,.36):annulus((x,y+1.30,z+zz),(x,y+1.30,z+zz+.045),.617,.587,'hull',32)
 for side in (-1,1):
  xx=x+side*.54
  cyl((xx,y+1.13,z-.13),(xx+side*.12,y+1.13,z-.13),.245,'plate',24)
  for angle in range(0,360,60):
   q=angle*pi/180;a=(xx+side*.116,y+1.13+.18*cos(q),z-.13+.18*sin(q))
   cyl(a,V(a)+[side*.036,0,0],.028,'steel',6)
  line((x+side*.44,y+.38,z-.45),(x+side*.50,y+.96,z-.22),.067,'steel')
 node=parent
def kite_screech():
 global node
 parent=node
 group('Kite Screech',(0,23.41,25.39))
 x,y,z=0,23.41,25.39
 disk(x,y,z,.65,.29,'hull');polybox(x,y+.29,z,1.36,.91,1.64,'plate',1.21,1.43)
 cyl((0,y+1.08,z-.34),(0,y+1.46,z+.21),.55,'steel',24)
 for side in (-1,1):
  polybox(side*.69,y+.73,z-.21,.47,.86,1.37,'hull',.39,1.19,.28)
  for yy in (.87,1.08,1.29):box(side*.907,y+yy,z-.21,.042,.063,.87,'steel')
 disk_y=y+1.39; dish_z=z+.64
 # Two dished skins and a closed rim; front normals follow the concave face.
 for j in range(32):
  a=j*pi/16;b=(j+1)*pi/16
  def pt(r,t,depth):return V((r*cos(t),disk_y+r*sin(t),dish_z-.22+.27*r*r+depth))
  for depth,out,mat in [(0,(0,0,1),'light'),(-.079,(0,0,-1),'hull')]:
   for lo,hi in zip((0,.27,.54,.82),(.27,.54,.82,1.10)):
    face([pt(lo,a,depth),pt(hi,a,depth),pt(hi,b,depth),pt(lo,b,depth)],mat,out)
  face([pt(1.10,a,0),pt(1.10,b,0),pt(1.10,b,-.079),pt(1.10,a,-.079)],'plate',(cos(a),sin(a),0))
 for a in range(0,360,45):
  q=a*pi/180;tip=(1.04*cos(q),disk_y+1.04*sin(q),dish_z+.078)
  line((0,disk_y,dish_z-.265),tip,.040,'hull')
  if a in (0,135,225):line(tip,(0,disk_y,dish_z+.85),.038,'steel')
 cyl((0,disk_y,dish_z+.76),(0,disk_y,dish_z+1.01),.132,'hull',16,.091)
 node=parent
def pop_group(x,y,z):
 global node
 parent=node
 suffix='port' if x<0 else 'starboard'
 group('Pop base '+suffix,(x,y,z))
 # Octagonal equipment cabinet, flared cornice, riveted service doors.
 def octrow(h,rx,rz):
  return [V((x+rx*cos((k+.5)*pi/4),y+h,z+rz*sin((k+.5)*pi/4))) for k in range(8)]
 bridge([octrow(.00,1.03,.96),octrow(.82,1.03,.96),octrow(.89,1.17,1.08),octrow(1.03,1.02,.94)],'hull')
 for side in (-1,1):
  for dz in (-.24,.24):
   box(x+side*.955,y+.09,z+dz,.052,.63,.39,'plate')
   for yy in (.16,.35,.55,.65):box(x+side*.99,y+yy,z+dz+.10,.018,.024,.044,'steel')
 disk(x,y+1.025,z,.54,.11,'steel')
 group('Pop Group '+suffix,(x,y+1.13,z))
 disk(x,y+1.13,z,.44,.17,'hull')
 for sx in (-.32,.32):
  polybox(x+sx,y+1.28,z,.18,.51,.58,'plate',.15,.42)
 group('Pop elevation '+suffix,(x,y+1.67,z))
 polybox(x,y+1.39,z,.99,.61,.81,'hull',.99,.80)
 for sx,r,yy in ((-.37,.35,1.73),(.32,.23,1.55)):
  cyl((x+sx,y+yy,z-.20),(x+sx,y+yy,z-.61),r,'steel',32,r)
  cyl((x+sx,y+yy,z-.61),(x+sx,y+yy,z-.66),r*1.02,'hull',32)
  cyl((x+sx,y+yy,z-.66),(x+sx,y+yy,z-.69),r*.92,'light',32)
 cyl((x+.10,y+1.78,z-.33),(x+.10,y+1.78,z-.55),.074,'black',16)
 box(x+.515,y+1.46,z+.06,.05,.40,.48,'light');box(x+.55,y+1.50,z+.06,.028,.31,.38,'hull')
 disk(x,y+1.99,z,.20,.21,'steel')
 # Flat upper antenna has rounded ends and a distinct narrow rear spine.
 rows=[]
 for dx,r in ((-.66,.056),(-.57,.14),(-.45,.16),(.44,.16),(.57,.14),(.66,.056)):
  rows.append([V((x+dx,y+2.35+r*cos(q*pi/8),z+.29*sin(q*pi/8))) for q in range(16)])
 bridge(rows,'plate')
 box(x,y+2.26,z+.16,.94,.13,.23,'hull')
 node=parent
def palm_frond(x,y,z,angle):
 global node
 parent=node
 group('Palm Frond '+('bow' if x==0 else 'port' if x<0 else 'starboard'),(x,y,z))
 a=angle*pi/180;u=V((cos(a),0,sin(a)));depth=V((-sin(a),0,cos(a)));p=V((x,y,z));up=V((0,1,0))
 disk(x,y,z,.23,.114,'hull');line(p+up*.09,p+up*.58,.078,'steel')
 for sign in (-1,1):
  k=p+u*(sign*.77)+up*.69-depth*.25
  line(p+up*.43,k,.044,'plate');line(p+up*.53,k+depth*.32,.035,'steel')
  slab_between([k-depth*.28,k+depth*.31,k+depth*.29+up*.31,k-depth*.23+up*.42],u*.044,'hull')
 slab_between([p-u*.69+up*.58,p+u*.69+up*.58,p+u*.69+up*.77-depth*.05,p-u*.69+up*.77-depth*.05],depth*.048,'plate')

 node=parent
def annulus(a,b,outer,inner,mat='plate',n=32):
 a,b=V(a),V(b);axis=unit(b-a)
 u=unit(np.cross(axis,(0,1,0) if abs(axis[1])<.9 else (0,0,1)));v=np.cross(axis,u)
 rays=[u*cos(2*pi*j/n)+v*sin(2*pi*j/n) for j in range(n)]
 for j,q in enumerate(rays):
  Q=rays[(j+1)%n]
  for r,out in [(outer,q+Q),(inner,-q-Q)]:
   face([a+r*q,a+r*Q,b+r*Q,b+r*q],mat,out)
  for c,out in [(a,-axis),(b,axis)]:
   face([c+outer*q,c+outer*Q,c+inner*Q,c+inner*q],mat,out)
def top_dome():
 group('Top Dome foundation',(0,13.33,-59))
 polybox(0,13.24,-59,5.12,.33,5.18,'hull',5.21,5.24,.44)
 polybox(0,13.57,-59,5.20,1.58,5.20,'plate',4.42,4.51,.44)
 disk(0,15.15,-59,2.01,.22,'steel')
 group('Top Dome',(0,13.33,-59))
 disk(0,15.37,-59,1.84,.23,'hull')
 for side in (-1,1):
  x=side*1.35
  slab_between([(x,15.50,-60.26),(x,15.50,-57.37),(x,17.22,-56.92),(x,18.55,-58.63),(x,17.98,-60.04)],(side*.27,0,0),'hull')
  cyl((x,17.91,-59.30),(x+side*.43,17.91,-59.30),.59,'steel',32)
  cyl((x+side*.43,17.91,-59.30),(x+side*.48,17.91,-59.30),.51,'plate',32)
 d=unit(V((0,.383,-.924)));p=V((0,18.02,-59.78))
 for lo,hi,r,R,m in [(-2.20,-1.88,.75,1.12,'steel'),(-1.88,-1.25,1.12,1.40,'hull'),(-1.25,-.83,1.40,1.73,'plate'),(-.83,-.76,1.75,1.79,'steel'),(-.76,-.70,1.79,1.82,'hull')]:
  cyl(p+d*lo,p+d*hi,r,m,48,R)
 angles=np.linspace(math.asin(-.70/1.91),pi/2,20)
 for lo,hi in zip(angles,angles[1:]):
  cyl(p+d*(1.91*sin(lo)),p+d*(1.91*sin(hi)),1.95*cos(lo),'dome',48,max(.009,1.95*cos(hi)),False)
 cyl(p+d*1.904,p+d*1.912,.025,'dome',16,.008)
 group('Top Dome foundation')
 # Access panels on the stationary pedestal.
 for sx in (-1,1):
  xx=sx*2.39
  cyl((xx,14.24,-58.97),(xx+sx*.12,14.24,-58.97),.22,'steel',16)
  cyl((xx+sx*.12,14.24,-58.97),(xx+sx*.15,14.24,-58.97),.17,'hull',16)
  for yy in (13.76,14.03,14.30,14.57):line((sx*.32,yy,-61.36),(sx*.79,yy,-61.36),.035,'plate')
 for side in (-1,1):
  group('Top Dome')
  line((side*.84,15.64,-57.91),(side*.84,17.01,-56.99),.19,'steel')
  line((side*.84,16.79,-57.16),(side*.84,17.51,-57.45),.098,'light')
def osa_mount(side):
 i=0 if side<0 else 1;x=side*4.87;z=-71.32;y=7.66
 group(f'Osa rim {i}',(x,y,z))
 annulus((x,5.50,z),(x,7.36,z),1.88,1.66,'hull',48)
 annulus((x,7.36,z),(x,y,z),1.90,1.66,'edge',48)
 polybox(x,3.98,z,1.18,2.88,1.12,'hull',1.06,1.02)
 box(x,6.83,z,1.11,.16,1.08,'steel')
 annulus((x,3.98,z),(x,7.55,z),1.68,1.63,'steel',48);disk(x,3.92,z,1.67,.08,'black')
 for sign,letter in [(-1,'A'),(1,'B')]:
  group(f'Osa lid {letter} {i}',(x,y,z))
  outline=[(x+1.70*cos(t),y,z+sign*(.014+1.70*sin(t))) for t in np.linspace(0,pi,25)]
  slab_between(outline,(0,.11,0),'plate')
  for dx in (-.90,.90):box(x+dx,y+.11,z+sign*.12,.23,.036,.068,'steel')
 group(f'Osa lift {i}',(x,5.83,z))
 polybox(x,2.68,z,.82,3.24,.86,'hull',.76,.81)
 polybox(x,5.71,z,1.24,.41,1.11,'plate',1.09,.98)
 for dx in (-.42,.42):box(x+dx,4.18,z-.34,.095,1.65,.18,'steel')
 group(f'Osa cradle {i}',(x,5.99,z))
 for sign in (-1,1):
  xx=x+sign*.71
  line((x,5.99,z),(xx,5.99,z),.19,'steel')
  polybox(xx,4.48,z,.29,2.50,.37,'hull',.25,.36)
  for dx in (-.17,.17):box(xx+dx,4.52,z+.09,.07,2.43,.18,'plate')
  for yy in (4.72,5.36,6.37,6.79):box(xx,yy,z-.20,.37,.11,.075,'steel')
def ship():
 offsets=hull_stations
 for i,(a,b) in enumerate(zip(offsets,offsets[1:])):
  z,h,bot=a[:3];Z,H,Bot=b[:3];w,W=a[-1],b[-1]
  edges=hull_edges
  bay=int(np.searchsorted(edges[1:],(z+Z)*.5))
  for side in (-1,1):
   label=('port' if side<0 else 'starboard')+' '+str(bay).zfill(2)
   center=(edges[bay]+edges[bay+1])*.5
   pivot=(side*np.interp(center,offsets[:,0],offsets[:,-1])*.75,1,center)
   group('Hull '+label,pivot);hull_panel(a,b,side)
   rail_end=Z-.06 if i==len(offsets)-2 else Z
   rail((side*w*.986,h,z),(side*W*.986,H,rail_end))
   if -85<z<65 and Z-z>3:
    for t in (.26,.7):
     xx=side*(w+(W-w)*t-.09);yy=h+(H-h)*t-.91;zz=z+(Z-z)*t
     cyl((xx-side*.13,yy,zz),(xx+side*.13,yy,zz),.143,'steel',12)
 # Lightweight closed collision meshes cover the outer skin without closing the Osa deck openings.
 for bay,(lo,hi) in enumerate(zip(edges,edges[1:])):
  for side in (-1,1):
   label=('port' if side<0 else 'starboard')+' '+str(bay).zfill(2)
   pivot=nodes['Hull '+label][0];group('Plate collider '+label,pivot)
   rings=[]
   for z in np.linspace(lo,hi,4):
    outer=[hull_point(z,j,side) for j in (0,3,7,11,15)]
    inner=[(side*max(0,abs(x)-.46),y,Z) for x,y,Z in reversed(outer)]
    rings.append(outer+inner)
   bridge(rings,'hull')
 group('Stern machinery',(0,-3,-77))
 for s in (-1,1):
  cyl((s*3,-3,-62),(s*3.4,-4.4,-77),.34,'steel',12)
  cyl((s*3.4,-4.4,-78),(s*3.4,-4.4,-76),.65,'brass',16)
  for i in range(5):
   a=2*pi*i/5;u=V((cos(a),sin(a),0));v=V((-sin(a),cos(a),0));p=V((s*3.4,-4.4,-77))
   pts=[p+.45*u,p+2.25*u+.36*v,p+2.1*u+1*v,p+.7*u+.62*v]
   slab_between(pts,(0,0,.08),'brass')
 polybox(0,-6.5,-82,.6,4.4,4.1,'lower',.7,5.7)
 group('Hangar',(0,8,-63))
 footprint(7.39,2.35,[(-63.75,3.90),(-62.17,5.46),(-53.02,5.55),(-51.05,4.71)],'hull')
 footprint(9.74,.19,[(-63.75,3.98),(-62.17,5.56),(-53.02,5.66),(-51.05,4.80)],'deck')
 house(-56.92,9.94,8.10,2.48,9.56,6.1,8.74)
 for j in range(8):box(0,7.50+j*.48,-73.005,min(4.45,5.31-j*.27),.37,.12,'plate')
 house(-59,12.03,5.2,1.24,6.3,4.7,5.8)
 top_dome()
 fort_deck();funnels();new_bridge()
 deck_guns()
 for j in range(4):
  for k,(s,dx) in enumerate([(-1,9.14),(1,9.14),(-1,6.55),(1,6.55)]):
   i=4*j+k;x=s*dx;z=42-j*11.41
   a=V((x,9.0,z));b=V((x,12.93,z+12.02));d=unit(b-a);up=unit(V((0,d[2],-d[1])))
   group(f'Bazalt tube {i}',(x,10.96,z+6.01))
   group(f'Load {i}',b-d*.40)
   for label,p,di in [('B hatch',b,d),('B rear',a,-d)]:
    group(f'{label} {i}',p+up*1.16)
    cyl(p-di*.053,p+di*.14,1.145,'plate',28)
    cyl(p+di*.14,p+di*.2,.87,'hull',24)
    for s2 in (-1,1):
     u=V((s2*.50,0,0));line(p+u-up*.67+di*.21,p+u+up*.67+di*.21,.055,'light')
    line(p+up*1.16+V((-.44,0,0)),p+up*1.16+V((.44,0,0)),.12,'steel')
 group('Forecastle',(0,8,78))
 # Aft helicopter platform stands clear of the lower transom deck.
 group('Stern fittings')
 footprint(7.23,.32,[(-92.1,3.54),(-90.7,5.17),(-76.05,5.17),(-73.12,3.62)],'hull')
 footprint(7.55,.09,[(-92.15,3.54),(-90.7,5.17),(-76.05,5.17),(-73.12,3.62)],'deck')
 for sign in (-1,1):
  for zz in (-89.8,-86.5,-82.8,-79.1,-75.7):
   line((sign*4.05,5.48,zz+.70),(sign*4.98,7.23,zz),.11,'plate')
  for a,b in [((-90.8,4.87),(-76.22,4.87)),((-76.22,4.87),(-74,3.35)),((-90.8,4.87),(-91.87,3.45))]:
   line((sign*a[1],7.66,a[0]),(sign*b[1],7.66,b[0]),.071,'foam')
 ringline(0,7.67,-83.3,3.43,3.43,.060,'foam',32)
 for x in (-.79,.79):box(x,7.666,-83.3,.17,.025,2.50,'foam')
 box(0,7.667,-83.3,1.58,.025,.18,'foam')
 for s in (-1,1):
  group('Stern fittings')
  for z in (-73.8,-69.3,-52.6,-29.4):bollard(s*8.15,deck_height(z),z)
  group('Hangar')
  for zz in (-65.1,-61.1,-57.2):
   box(s*4.41,8.05,zz,.20,1.60,.79,'hull')
   box(s*4.53,8.99,zz,.07,.29,.45,'glass')
  polybox(s*5.36,7.37,-63.38,2.48,2.15,2.73,'hull',2.24,2.55)
  pop_group(s*5.45,9.52,-63.38)
  box(s*4.12,8.25,-51.04,.39,.76,.19,'steel')
  life_ring(s*4.12,8.54,-50.90,(0,0,-1))
  for zz in (-61.82,-60.44,-59.06):
   box(s*10.67,5.36,zz,.08,1.33,1.31,'hull')
   for yy in (5.5,6.51):box(s*10.718,yy,zz,.038,.071,1.15,'steel')
  for zz in (-78.68,-86.15):
   group('Stern fittings');floor=deck_height(zz)
   ladder(s*5.31,floor,zz,7.68-floor,s)
   for dz in (-.24,.24):
    line((s*5.05,7.40,zz+dz),(s*5.31,7.40,zz+dz),.057,'plate')
    box(s*5.31,floor-.02,zz+dz,.16,.07,.17,'steel')
  osa_mount(s)
 group('Uptakes')
 disk(0,10.54,-30.42,1.2,1.11,'plate');disk(0,11.65,-30.42,.98,1.5,'steel')
 # The crane is stowed forward alongside the funnels.
 for x in (-.47,.47):
  line((x,12.9,-30.4),(x,16.9,-31.42),.16,'hull');line((x,16.9,-31.42),(x,18.55,-12.1),.115,'light')
  line((x,12.9,-30.4),(x,15.78,-13),.089,'plate')
  for k in range(7):
   t=k/7;u=(k+1)/7
   line((x,16.9+t*1.65,-31.42+t*19.32),(x,13+u*2.78,-30.4+u*17.4),.065,'steel')
 line((0,18.54,-12.09),(0,15.65,-12.09),.038,'steel')
 group('Fore battery')
 for xx in (-2.47,2.47):
  disk(xx,13.43,40.90,.65,.82,'plate')
  for sx in (-1,1):
   x=xx+sx*.37
   slab_between([(x,14.18,40.46),(x,14.18,41.49),(x,14.83,41.28),(x,14.96,40.76)],(sx*.11,0,0),'hull')
  for j in range(12):
   t=math.radians(-38+j*256/11);x=xx+.68*cos(t);y=14.85+.61*sin(t)
   annulus((x,y-.13,40.36),(x,y+.16,42.01),.153,.125,'barrel',16)
   cyl((x,y-.13,40.34),(x,y-.126,40.38),.15,'steel',16)
  for zz in (40.62,41.58):
   for j in range(11):
    a=math.radians(-38+j*256/11);b=math.radians(-38+(j+1)*256/11)
    line((xx+.57*cos(a),14.83+.53*sin(a),zz),(xx+.57*cos(b),14.83+.53*sin(b),zz),.083,'hull')
 # Support framing between adjacent P-500 canisters and their service gallery.
 for j in range(4):
  group('Bazalt bench '+str(j));z=42-j*11.41
  for s in (-1,1):
   for f in (.18,.72):
    zz=z+12.02*f;yy=9+3.93*f
    box(s*7.84,yy-1.53,zz,4.83,.24,.63,'plate')
    for xx in (6.48,9.10):
     line((s*xx,7.45,zz-.92),(s*xx,yy-1.32,zz+.32),.15,'hull')
   line((s*4.92,9.54,z-.18),(s*4.92,13.02,z+11.60),.075,'light')
   for dz in (1,4,7,10):line((s*4.92,7.51,z+dz),(s*4.92,9.65+.285*dz,z+dz),.081,'plate')

 hull_and_deck_fittings()

def hull_and_deck_fittings():
 group('Hangar')
 # Telescoping hangar roof, narrowed at the crown with successive sliding seams.
 def canopy(z,w,h):
  return [(x,y,z) for x,y in [(-w,7.53),(-w+.14,9.1),(-w*.73,h-.62),(-w*.53,h),(w*.53,h),(w*.73,h-.62),(w-.14,9.1),(w,7.53)]]
 covers=[(-72.99,2.50,12.0),(-70.6,2.78,12.10),(-68.1,3.04,12.16),(-65.62,3.23,12.23),(-63.15,3.41,12.30),(-60.7,3.60,12.37)]
 for (a,w,h),(b,W,H) in zip(covers,covers[1:]):
  r=canopy(a,w,h);R=canopy(b,W,H);bridge([r,R],'hull')
  for A,B in zip(R,R[1:]):line(A,B,.078,'light')
 for s in (-1,1):
  line((s*2.50,7.54,-73.01),(s*1.48,11.86,-73.01),.11,'light')
  for zz in (-65.15,-61.9,-58.72):
   box(s*8.01,7.49,zz,.52,.45,.84,'plate')
  for zz in (-62.6,-55.15):
   ladder(s*5.61,7.5,zz,3.08,s)
 for zz in (-52.3,-53.4,-54.4):
  for xx in (-3.82,3.82):
   box(xx,8.52,zz,.67,.95,.77,'hull');box(xx,8.58,zz+.395,.51,.55,.032,'steel')
 group('Fore mast')
 for s in (-1,1):
  for yy,w,z in ((23.08,4.23,18.3),(25.12,5.08,15.0),(28.72,4.21,11.6)):
   for dz in (-.58,.58):
    line((s*1.28,yy-.91,15.19),(s*(w-.26),yy+.02,z+dz),.12,'hull')
    line((s*1.26,yy+.03,15.19),(s*(w-.26),yy+.03,z+dz),.09,'plate')
   rail((s*(w-.2),yy+.2,z-.75),(s*(w-.2),yy+.2,z+.75))
  for zz in (13.55,14.01,14.47):
   line((s*3.48,20.80,zz),(s*1.41,31.48,zz),.064,'steel')
  for k in range(24):
   t=k/23;x=s*(3.48-2.07*t);yy=20.96+t*10.36
   line((x,yy,13.55),(x,yy,14.46),.047,'light')
  for zz in (11.4,17.92):
   line((s*1.95,29.00,15.32),(s*3.71,29.68,zz),.105,'plate')
   cyl((s*3.71,29.66,zz),(s*3.71,32.15,zz),.065,'steel',8,.036)
 group('Bridge')
 for s in (-1,1):
  # High gallery beside the missile bank and its pair of small radomes.
  for z in (14.2,16.75):
   line((s*4.68,10.96,z),(s*9.30,14.13,z),.19,'plate')
  polybox(s*7.42,14.1,15.49,5.77,.25,2.99,'plate',bevel=.23)
  for zz in (14.23,16.75):rail((s*5.49,14.35,zz),(s*9.67,14.35,zz))
  disk(s*8.88,14.35,15.5,.91,.85,'steel')
  for yy,rr,rr1,dy in [(15.2,.88,.97,.45),(15.65,.97,.96,1.35),(17,.96,.78,.62),(17.62,.78,.40,.45),(18.07,.40,.035,.15)]:
   cyl((s*8.88,yy,15.5),(s*8.88,yy+dy,15.5),rr,'white',24,rr1)
  for zz in (17.2,20.14,22.72,25.63,28.17):
   for yy in (11.46,14.25):cyl((s*4.94,yy,zz),(s*5.07,yy,zz),.153,'black',12)
  box(s*4.85,19.06,25.20,.83,.44,.28,'hull')
  life_ring(s*5.27,19.33,25.20,(s,0,0))
  for zz in (27.4,30.33):
   line((s*3.75,20.89,zz),(s*3.75,23.91,zz),.055,'plate')
   box(s*3.57,20.9,zz,.55,.74,.66,'hull')
 for x in (-1.9,1.9):polybox(x,20.91,27.46,1.18,1.1,1.38,'plate',1.04,1.22)
 group('Uptakes')
 for side in (-1,1):
  # Vents and ladder attach to a common steel casing and raised jambs.
  box(side*5.18,10.48,-18.68,1.04,2.03,13.86,'hull')
  box(side*5.37,12.48,-18.71,.90,2.67,9.58,'plate')
  for zz in np.linspace(-24.57,-12.81,10):
   box(side*5.71,10.77,zz,.08,1.39,.98,'black')
   for k in range(5):box(side*5.76,10.82+k*.26,zz,.10,.079,1.01,'plate')
  for zz in (-22.06,-20.04,-18.02,-16.0):
   box(side*5.85,12.84,zz,.10,1.90,1.70,'steel')
   for k in range(7):box(side*5.93,12.90+k*.25,zz,.12,.097,1.76,'plate')
  for yy in (14.84,15.85,17.17,18.32):line((side*5.58,yy,-21.5),(side*6.06,yy,-21.5),.09,'hull')
  ladder(side*6.04,14.46,-21.5,4.12,side)
  # Walkways, pipes and four davits between funnels and deck.
  for zz in (-31.02,-24.12,-13.02):
   box(side*4.91,8.05,zz,.8,1.39,.68,'hull')
  rail((side*5.26,10.56,-30.65),(side*5.26,10.56,-24.85))
  for k in range(4):box(side*(1.8+k*1.10),8.03,-31.37,.60,.68,.06,'glass')
  line((side*5.38,8.15,-31.23),(side*5.38,8.15,-24.6),.089,'plate')
 group('Aft mast')
 for s in (-1,1):
  for zz in (-7.15,-4.75,.65,4.55):
   disk(s*7.22,10.41,zz,.51,.78,'hull');disk(s*7.22,11.19,zz,.55,.12,'light')
  polybox(s*8.18,10.12,5.4,3.54,.20,2.76,'plate')
  for zz in (4.38,6.43):
   line((s*6.80,8.43,zz),(s*9.68,10.14,zz),.18,'hull')
   line((s*6.80,9.99,zz),(s*9.68,10.14,zz),.14,'plate')
  polybox(s*8.72,10.31,5.4,2.32,2.95,2.47,'hull',1.78,2.05)
  bass_tilt(s*8.72,13.26,5.43)
  for yy in (15.22,16.3,17.37):
   box(s*(4.56-(yy-13.79)*.449),yy,-6.09,.12,.43,1.08,'steel')
  for zz in (-8.56,-4.98):
   line((s*3.1,13.82,zz),(s*1.72,19.42,zz),.09,'light')
  # Tall storage racks to the rear of the bridge, with inclined access ladders.
  for zz in (1.3,3.6):
   polybox(s*4.47,10.31,zz,1.68,2.52,1.9,'plate')
  polybox(s*5.52,13.40,8.90,1.42,.19,1.37,'plate')
  for dz in (-.48,.48):line((s*3.20,11.86,8.9+dz),(s*5.99,13.42,8.9+dz),.12,'hull')
  polybox(s*5.52,9.35,3.31,1.02,.22,.85,'hull')
  line((s*5.83,13.58,8.89),(s*5.83,9.57,3.31),.088,'light')
  line((s*5.24,13.58,8.89),(s*5.24,9.57,3.31),.088,'light')
  for k in range(14):
   t=k/13;line((s*5.24,9.57+4.01*t,3.31+5.58*t),(s*5.83,9.57+4.01*t,3.31+5.58*t),.06,'plate')
 group('Fore battery')
 # Gun foundation is lofted from the deck below the revolving ring.
 for s in (-1,1):
  # Solid curved splinter screens on the gun platform end below the elevating barrels.
  for a,b in zip(np.linspace(-1.85,.88,10),np.linspace(-1.85,.88,10)[1:]):
   def panel(t,rr,yy):return V((s*rr*cos(t),yy,63.18+rr*sin(t)))
   quad=[panel(a,3.71,9.82),panel(b,3.71,9.82),panel(b,3.71,10.64),panel(a,3.71,10.64)]
   slab_between(quad,(s*.05*cos((a+b)/2),0,.05*sin((a+b)/2)),'hull')
   line(quad[3],quad[2],.040,'light');line(quad[0],quad[3],.045,'plate')
  for zz in (45.75,50.9,55.25):
   line((s*3.70,13.42,zz),(s*3.70,16.81,zz),.045,'steel')
 for j in range(4):
  z=42-j*11.41; group('Bazalt bench '+str(j))
  for s in (-1,1):
   # Each muzzle is cradled by a deep triangular side frame.
   for x in (5.28,10.42):
    pts=[(s*x,7.46,z+4.6),(s*x,7.46,z+11.61),(s*x,12.98,z+12.02),(s*x,11.31,z+9.52)]
    slab_between(pts,(-s*.048,0,0),'plate')
    line(pts[0],pts[-1],.13,'light');line(pts[1],pts[2],.14,'hull')
   for dx in (6.55,9.14):
    for f in (.28,.55,.79):
     yc=9+3.93*f;zc=z+12.02*f
     line((s*(dx+.93),yc+.625,zc-.25),(s*(dx+.93),yc+.805,zc+.29),.045,'steel')
   for zz in (z+2,z+9):ladder(s*10.37,7.44,zz,1.65 if zz<z+4 else 3.8,s)
 group('Stern machinery')
 for s in (-1,1):
  for z in (-11.55,9.56):
   A=V((s*8.2,-2.14,z));B=V((s*12.23,-4.57,z-1.08))
   foil=[A+[0,0,1.35],A+[0,0,-1.30],B+[0,0,-.7],B+[0,0,.91]]
   face(foil,'lower',(0,1,0));face([u-[0,.18,0] for u in foil],'lower',(0,-1,0))
   for j in range(4):
    a=foil[j-1];b=foil[j];face([a,b,b-[0,.18,0],a-[0,.18,0]],'lower',(s,0,0))
 group('Stern fittings')
 line((0,5.48,-92.31),(0,11.96,-93.144),.065,'light')

def write(name):
 # Smooth curved plating across stations, including the painted boot stripe.
 # The independent damage sections retain separate meshes. A crease prevents
 # the bulkhead, deck and wing edges from blending into the shell.
 def smooth(label,mat):
  return (label.startswith('Hull ') and mat in ('lower','boot','hull')) or (label=='P-500' and mat in ('body','nose')) or (label.startswith('Gun mount ') and label!='Gun mount 0' and mat=='plate') or (label=='Top Dome' and mat=='dome')
 def vertex_key(label,point):
  return (label=='P-500',*np.rint(point*10000).astype(int))
 directions=defaultdict(list)
 for label,(pivot,sections) in nodes.items():
  for mat,tris in sections.items():
   if not smooth(label,mat):continue
   for vs,n in tris:
    for v in vs:
     key=vertex_key(label,v+pivot);group_normals=directions[key]
     if not any(np.dot(other,n)>.99999 for other in group_normals):group_normals.append(n)
 dst=ROOT/'assets'/name
 with gzip.GzipFile(filename=str(dst),mode='wb',mtime=0) as f:
  def num(n):f.write(struct.pack('<i',n))
  def string(s):b=s.encode();num(len(b));f.write(b)
  f.write(b'CWN2');num(len(colors))
  for col in colors.values():f.write(bytes.fromhex(col))
  num(len(nodes))
  for label,(pivot,sections) in nodes.items():
   string(label);f.write(struct.pack('<fff',*pivot));num(len(sections))
   for material,tris in sections.items():
    per_vertex=smooth(label,material)
    num(list(colors).index(material));num(len(tris));f.write(bytes([per_vertex]))
    for vs,n in tris:
     if per_vertex:
      normals=[unit(np.sum([d for d in directions[vertex_key(label,v+pivot)] if np.dot(d,n)>.84],axis=0)) for v in vs]
      f.write(struct.pack('<18f',*normals[0],*vs[0],*vs[1],*vs[2],*normals[1],*normals[2]))
     else:f.write(struct.pack('<12f',*n,*vs[0],*vs[1],*vs[2]))
if __name__=='__main__':
 import sys,atlant_bridge,atlant_stern,atlant_tail,atlant_bow
 g=sys.modules[__name__]
 ship()
 atlant_bow.build(g)
 atlant_bridge.build(g)
 atlant_stern.build(g)
 atlant_tail.finish_ship(g)
 write('atlant.mesh.gz')
 print('ship:',len(nodes),'groups,',sum(len(t) for _,s in nodes.values() for t in s.values()),'triangles')
 nodes.clear()
 atlant_tail.finish(g)
 write('bazalt.mesh.gz')
