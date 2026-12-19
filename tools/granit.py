"""Original, two-part Granit miniature for the CWNP art library.

The silhouette, shoulder-mounted swept wings, paired red bars and grey finish
are inspired by the supplied prop. No third-party mesh or bitmap is loaded.
"""
from math import cos, sin, tau

import numpy as np

from tico_draw import Draw, unit
from tico_textures import palette_map
from ticonderoga import Model

PAINT = 48
STEPS = 24


def shell(g):
    # A continuous profile from the recessed aft disc, over the outer skin,
    # around the bright front lip and back out to the small green-grey point.
    # Each row holds the paint for the strip ending at this ring.
    rings = [
        (-4.741, .000, None), (-4.741, .174, '#1b2025'),
        (-4.748, .19, 'rail'), (-4.768, .225, 'charcoal'),
        (-4.982, .302, '#282b30'), (-5.000, .317, 'steel'),
        (-5.000, .371, 'charcoal'), (-4.984, .39, 'light'),
        (-4.951, .396, 'rail'), (-4.918, .396, 'steel'),
        (-4.891, .387, 'silver'), (-4.244, .387, '#828c93'),
        (-4.203, .404, 'rail'), (-4.200, .43, 'silver'),
        (-4.161, .456, 'steel'), (-4.060, .46, '#919da7'),
        (-4.025, .462, 'silver'), (-3.945, .464, '#58646d'),
        (-3.903, .464, 'light'), (-3.045, .515, '#a3aeb6'),
        (-3.012, .517, 'steel'), (-2.966, .519, 'silver'),
        (-2.097, .549, '#abb3ba'), (-1.843, .553, 'light'),
        (-1.813, .553, '#69747a'), (-1.76, .553, 'silver'),
        (-.657, .553, '#b4bdc2'), (-.627, .553, '#808990'),
        (.013, .553, '#bfc6c9'), (.066, .553, 'mark'),
        (.117, .553, '#bfc6c9'), (.17, .553, 'mark'),
        (1.201, .553, '#bfc6c9'), (1.233, .553, 'steel'),
        (1.26, .553, 'silver'), (1.438, .55, '#adb8be'),
        (2.189, .53, '#b5c0c6'), (2.219, .529, '#8a9398'),
        (2.726, .507, '#bfc6c9'), (3.321, .473, '#bfc6c9'),
        (3.343, .471, '#78858b'), (3.927, .417, '#b4bdc2'),
        (3.974, .412, 'steel'), (4.009, .407, 'silver'),
        (4.267, .369, '#a3aeb6'), (4.304, .355, 'silver'),
        (4.308, .329, '#e0e3e1'), (4.282, .32, 'steel'),
        (4.061, .31, '#242d32'), (4.061, .232, 'black'),
        (4.218, .227, 'charcoal'), (4.273, .223, 'rail'),
        (4.312, .216, '#7b8b8b'), (4.545, .161, '#6d7f7d'),
        (4.782, .085, '#6d7f7d'), (4.974, .022, '#6d7f7d'),
        (5., .0, '#9da7a2')
    ]
    phi = np.arange(STEPS)*tau/STEPS
    circle = np.stack((np.cos(phi), np.sin(phi), np.zeros_like(phi)), 1)
    rows = np.array([a[:2] for a in rings])
    vertices = [r*circle + (0, 0, z) for z,r in rows]
    slopes = np.array([unit(delta) for delta in np.diff(rows, axis=0)])

    def normal(ring, strip):
        direction = slopes[strip]
        # Smooth curved paintwork, but keep the inset and rims crisp.
        if 0 < ring < len(rows)-1:
            a, b = slopes[ring-1:ring+1]
            if np.dot(a,b) > .87:
                direction = unit(a+b)
        return direction[0]*circle - (0, 0, direction[1])

    for j in range(len(rings)-1):
        a,b = vertices[j:j+2]
        n,m = normal(j,j),normal(j+1,j)
        for k in range(STEPS):
            c = rings[j+1][2]
            if c == 'mark':
                c = '#aa342a' if k%(STEPS//2) in (0,1,11) else '#bfc6c9'
            if j in (3,10) and k%3 == 0:
                c = '#363a3e' if j == 3 else '#73818b'
            if j == 16 and k%6 in (0,1):
                c = '#36424a'
            if j == 24 and k%6 == 3:
                c = 'charcoal'
            if rings[j][1]:
                g.put((a[k-1],a[k],b[k]), c, (n[k-1],n[k],m[k]))
            if rings[j+1][1]:
                g.put((a[k-1],b[k],b[k-1]), c, (n[k-1],m[k],m[k-1]))


def foil(g, angle, elevation, sections):
    # Each section is closed, with a folded highlight over the leading edge.
    # Adjacent sections share the same positions, including at the paint breaks.
    def ring(r, aft, front, h, color):
        result = []
        for u,w in [(0,0),(.075,-.45),(.66,-1),(.91,-.6),(1,0),
                    (.91,.6),(.66,1),(.075,.45)]:
            result.append((r*cos(angle)-h*w*sin(angle),
                           elevation + r*sin(angle)+h*w*cos(angle),
                           aft+u*(front-aft)))
        return np.array(result)

    frame = [ring(*s) for s in sections]
    outward=np.array([cos(angle),sin(angle),0])
    g.face(frame[0], 'steel', -outward)
    g.face(frame[-1], 'light', outward)
    for j,(inner,outer) in enumerate(zip(frame,frame[1:])):
        for i in range(len(inner)):
            color = sections[j+1][4]
            if i in (0,1):
                color='steel'
            elif i in (4,5):
                color='silver'
            elif i in (2,7) and color == 'light':
                color='#919da7'
            g.face([inner[i-1],outer[i-1],outer[i],inner[i]], color)


def build():
    g = Draw()
    g.group('Granit', (0,0,0))
    shell(g)
    g.group("Granit fins",(0,0,0))
    for side in (0, tau/2):
        foil(g, side, .205, [
            (.422,-2.063,.697,.059,None), (.586,-2.061,.451,.052,'light'),
            (.618,-2.061,.393,.051,'steel'), (1.031,-2.061,-.402,.039,'silver'),
            (1.424,-2.061,-1.192,.022,'#b4bdc2'), (1.46,-2.061,-1.26,.021,'light'),
            (1.58,-2.061,-1.526,.018,'silver'), (1.613,-2.038,-1.601,.015,'light')])
    for k in range(4):
        vertical = k%2
        span = 1.307 if vertical else 1.188
        back = -4.033 if vertical else -4.086
        foil(g, k*tau/4, 0., [
            (.405,back,-2.63 if vertical else -2.803,.037,None),
            (.582,back,-2.684 if vertical else -2.872,.036,'light'),
            (.707,back,-2.726 if vertical else -2.938,.032,'#a8b2ba'),
            (.742,back,-2.782 if vertical else -2.986,.031,'steel'),
            (span-.047,back,-3.627 if vertical else -3.72,.016,'silver'),
            (span,back+.023,-3.705 if vertical else -3.782,.014,'light')])
    foil(g, -tau/4, 0., [
        (.448,-2.608,1.693,.036,None), (.566,-2.561,1.613,.032,'#a8b2ba'),
        (.642,-2.51,-2.079,.024,'light')])
    model = Model()
    g.flush(model.add, PAINT)
    palette_map(g.palette, PAINT, 'granit')
    model.write('granit', 'granit')


if __name__ == '__main__':
    build()
