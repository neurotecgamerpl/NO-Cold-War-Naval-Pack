"""Painted game miniatures. The deck displays and detached props share the same art."""
from math import cos, sin, tau

import numpy as np


class _Miniature:
    def __init__(self, g, origin, pose):
        self.g = g
        self.origin = np.array(origin, dtype=float)
        # Both deck poses are rotations, so a change of side preserves winding.
        self.frame = (np.array([[pose, 0, 0], [0, 0, 1], [0, -pose, 0]])
                      if pose else np.eye(3))

    def point(self, x, y, z):
        return self.origin + self.frame @ (x, y, z)

    def skin(self, rows, end, steps=20):
        # Shared shading normals along the curved silhouette. The ring joins
        # are open inside the mesh, each painted strip uses only its outer skin.
        rings, normals = [], []
        for j, (z, r, _) in enumerate(rows):
            a, b = rows[max(0, j-1)], rows[min(j+1, len(rows)-1)]
            slope = (a[1]-b[1])/(b[0]-a[0])
            spots, dirs = [], []
            for n in range(steps):
                t = tau*n/steps
                spots.append(self.point(r*cos(t),r*sin(t),z))
                dirs.append(self.frame @ (cos(t),sin(t),slope) / (1+slope*slope)**.5)
            rings.append(spots)
            normals.append(dirs)
        self.g.face(rings[0][::-1],end)
        for j in range(1,len(rows)):
            a,b = rings[j-1:j+1]
            u,v = normals[j-1:j+1]
            color = rows[j][2]
            for i in range(steps):
                self.g.put((a[i-1],a[i],b[i]),color,(u[i-1],u[i],v[i]))
                self.g.put((a[i-1],b[i],b[i-1]),color,(u[i-1],v[i],v[i-1]))
        self.g.face(rings[-1],rows[-1][2])

    def plate(self, t, silhouette, thickness, color, edge='light'):
        # Closed beveled polygons in a local radial plane. A ridge catches
        # highlights as the view passes over an otherwise edge-on surface.
        def rim(w, scale):
            center = np.mean(silhouette,axis=0)
            return [self.point(r*cos(t)-w*sin(t),r*sin(t)+w*cos(t),z)
                    for z,r in center+(np.asarray(silhouette)-center)*scale]
        wide = rim(0,1.)
        self.g.loft(rim(-thickness,.91),wide,edge,bottom=color,top=False)
        self.g.loft(wide,rim(thickness,.91),edge,bottom=False,top=color)

    def paint(self, t, radius, z, width, length, color):
        # Paint rectangles hug the curvature of the swatch underneath.
        def at(q,h):
            a = t+q*width/radius
            return self.point(radius*cos(a),radius*sin(a),z+h*length)
        count = max(1,round(width/.036))
        for i in range(count):
            lo,hi = i/count-.5,(i+1)/count-.5
            self.g.face([at(lo,-.5),at(hi,-.5),at(hi,.5),at(lo,.5)],color)


def _standard(art):
    art.skin([
        (-2.33,.146,None),(-2.31,.161,'rail'),(-2.25,.166,'silver'),
        (-2.03,.166,'white'),(-2.016,.166,'silver'),(-1.168,.166,'#d7dadb'),
        (-1.104,.166,'#815333'),(-.88,.166,'white'),(-.86,.166,'silver'),
        (.353,.166,'#d7dadb'),(.367,.166,'light'),(.436,.166,'white'),
        (.659,.166,'rubber'),(.709,.166,'white'),(.751,.166,'#ce9e47'),
        (1.25,.166,'#d7dadb'),(1.261,.166,'light'),(1.464,.166,'white'),
        (1.478,.166,'silver'),(1.61,.166,'white'),(1.756,.158,'white'),
        (1.915,.135,'white'),(2.07,.098,'white'),(2.197,.057,'white'),
        (2.312,.011,'white'),(2.33,.002,'cream')],'charcoal')
    for k in range(4):
        t = (k+.5)*tau/4
        art.plate(t,[(-2.321,.152),(-2.236,.453),(-2.095,.53),
                     (-1.965,.15)],.013,'white','silver')
        art.plate(t,[(-1.154,.159),(-.985,.28),(.041,.28),
                     (.267,.214),(.493,.214),(.559,.159)],
                  .012,'white','silver')
        art.plate(t,[(-2.178,.161),(-2.17,.308),(-2.134,.308),(-2.128,.161)],
                  .023,'silver','light')
        art.paint(t+tau/8,.1678,-.714,.054,.21,'silver')
        art.paint(t+tau/8,.1682,-.714,.017,.155,'steel')
        for z in (-1.993,-.934,.323,1.205,1.433):
            art.paint(t+tau/8,.168,z,.016,.018,'light')
        art.paint(t+tau/8,.1677,1.384,.046,.09,'silver')
    art.plate(-tau/4,[(1.26,.158),(1.344,.188),(1.406,.188),(1.472,.158)],
              .027,'light','silver')


def _harpoon(art):
    art.skin([
        (-1.78,.121,None),(-1.739,.146,'rail'),(-1.609,.146,'silver'),
        (-1.599,.146,'light'),(-1.404,.146,'silver'),(-1.336,.146,'#b0723f'),
        (-1.085,.146,'silver'),(-1.072,.146,'light'),(-.563,.146,'silver'),
        (-.544,.146,'light'),(-.024,.146,'silver'),(-.01,.146,'steel'),
        (.657,.146,'silver'),(.681,.146,'light'),(.803,.146,'silver'),
        (.861,.146,'#d7ad50'),(.907,.146,'silver'),(.925,.146,'light'),
        (1.476,.146,'silver'),(1.493,.146,'steel'),(1.567,.141,'silver'),
        (1.636,.131,'silver'),(1.696,.112,'silver'),(1.745,.080,'silver'),
        (1.771,.044,'silver'),(1.78,.014,'silver')],'charcoal')
    for k in range(4):
        t = (k+.5)*tau/4
        art.plate(t,[(-1.738,.137),(-1.738,.406),(-1.603,.406),(-1.444,.137)],
                  .011,'silver','light')
        art.plate(t,[(-.705,.135),(-.594,.412),(-.239,.412),(-.03,.135)],
                  .012,'silver','light')
        art.plate(t,[(-1.691,.138),(-1.684,.227),(-1.547,.227),(-1.536,.138)],
                  .016,'light','silver')
        art.plate(t,[(-.693,.139),(-.661,.219),(-.09,.219),(-.043,.139)],
                  .017,'light','silver')
        art.paint(t+tau/8,.1478,-1.207,.083,.115,'light')
        art.paint(t+tau/8,.1478,.209,.056,.072,'white')
        art.paint(t+tau/8,.1478,.611,.056,.072,'white')
        for z in (-1.116,-1.045,-.06,.041,.952,1.444):
            art.paint(t+tau/8,.1479,z,.013,.012,'steel')
    for t in (0,tau/2):
        art.paint(t,.148,1.291,.046,.145,'rail')
        art.paint(t,.148,-.972,.014,.101,'steel')
    art.plate(-tau/4,[(-.961,.134),(-.774,.177),(-.585,.177),(-.52,.134)],
              .046,'light','silver')
    art.plate(-tau/4,[(1.054,.133),(1.072,.168),(1.163,.168),(1.325,.133)],
              .048,'light','silver')
    art.paint(-tau/4,.1486,.27,.078,.297,'rail')


def display(g,title,p=(0,0,0),s=0):
    art = _Miniature(g,p,s)
    {'Standard':_standard, 'Harpoon':_harpoon}[title](art)
