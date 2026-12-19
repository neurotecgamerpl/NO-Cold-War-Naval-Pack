"""Original cosmetic meshes for Atlant. Coordinates are local to the game art.
Only skin and submesh data are changed. All moving groups retain their pivots.
"""
from math import tau, cos, sin
import numpy as np


def _strip(g, a, b, color):
    # Ordered loops, including the last edge. When a profile doubles back
    # inside a recess its winding automatically changes to face the viewer.
    for i in range(len(a)):
        ink = color[i % len(color)] if isinstance(color, tuple) else color
        g.face((a[i-1], a[i], b[i], b[i-1]), ink, None)


def _turn(g, origin, frame, profile, n, start='black', end='nose'):
    # One shared ring at every change of paint, tangent or surface direction.
    # A closed annular shell reuses the first ring rather than adding caps.
    angles = np.arange(n) * (tau / n)
    rr = np.outer(np.cos(angles), frame[:, 0]) + np.outer(np.sin(angles), frame[:, 1])
    direction = frame[:, 2]
    first = prev = None
    for z, r, color in profile:
        ring = origin + z * direction + r * rr
        if prev is None:
            first = ring
        else:
            _strip(g, prev, ring, color)
        prev = ring
    if start:
        g.face(first[::-1], start, -direction)
    if end:
        g.face(prev, end, direction)


# The small strips are part of the skin. No overlaid cylinders or decals.
# The dark centre is a recessed, capped surface continuous with the rim.
_SKIN = [
    (-5.480, .109, None), (-5.481, .128, 'black'),
    (-5.503, .148, 'steel'), (-5.511, .172, 'black'),
    (-5.532, .188, 'steel'), (-5.562, .196, 'black'),
    (-5.739, .250, ('black', 'black', 'steel', 'black')),
    (-5.753, .253, 'black'), (-5.761, .264, 'plate'),
    (-5.803, .274, 'steel'), (-5.835, .274, 'black'),
    (-5.849, .283, 'light'), (-5.850, .291, 'steel'),
    (-5.841, .296, 'plate'), (-5.841, .320, 'hull'),
    (-5.832, .330, 'light'), (-5.778, .338, 'steel'),
    (-5.745, .344, 'plate'), (-5.704, .349, 'light'),
    (-5.682, .352, 'steel'), (-5.550, .370, 'body'),
    (-4.850, .424, 'body'), (-4.590, .432, 'body'),
    (-4.569, .433, 'plate'), (-3.800, .455, 'body'),
    (-2.565, .459, 'body'), (-2.544, .459, 'plate'),
    (-2.200, .460, 'body'), (-.400, .448, 'body'),
    (1.200, .446, 'body'), (1.865, .452, 'body'),
    (1.887, .452, 'red'), (1.930, .452, 'body'),
    (1.952, .453, 'red'), (2.800, .460, 'body'),
    (2.840, .460, 'body'), (2.862, .460, 'plate'),
    (3.250, .457, 'body'), (3.679, .434, 'body'),
    (3.700, .432, 'steel'), (4.100, .390, 'nose'),
    (4.450, .340, 'nose'), (4.850, .269, 'nose'),
    (5.160, .205, 'nose'), (5.470, .121, 'nose'),
    (5.720, .046, 'nose'), (5.850, .007, 'nose')
]
# The folded miniature is seen briefly behind a hatch. It has a complete
# underside, dark inset and the same silhouette ends as the detached prop.
_SMALL = [
    (-5.50, .194, None), (-5.83, .274, 'black'),
    (-5.85, .311, 'steel'), (-5.82, .33, 'light'),
    (-4.85, .424, 'body'), (-3.80, .455, 'body'),
    (-.40, .448, 'body'), (2.80, .46, 'body'),
    (3.70, .432, 'body'), (4.45, .34, 'nose'),
    (5.16, .205, 'nose'), (5.72, .046, 'nose'), (5.85, .007, 'nose')
]


def _chin(g, origin, frame, small):
    # Clockwise from the left as seen from the rear. A solid heel,
    # continuous roof seam and return lip replace the open U-shaped strips.
    uv = [(-1, 0), (-.98, .49), (-.85, .79), (-.57, .96), (-.23, 1),
          (.23, 1), (.57, .96), (.85, .79), (.98, .49), (1, 0)]
    rows = [(-4.53, .18, -.34, -.48), (-3.50, .255, -.30, -.66),
            (-2.47, .32, -.27, -.82), (-1.28, .362, -.25, -.89),
            (-.12, .377, -.24, -.94), (.58, .373, -.245, -.94),
            (1.12, .35, -.255, -.929)]
    if small:
        uv = [uv[k] for k in (0, 2, 4, 5, 7, 9)]
        rows = [rows[k] for k in (0, 2, 4, 6)]

    def loop(z, w, top, bottom):
        return [origin + frame @ (w*u, top+(bottom-top)*v, z) for u, v in uv]

    prev = loop(*rows[0])
    g.face(prev[::-1], 'body', -frame[:, 2])
    for row in rows[1:]:
        ring = loop(*row)
        _strip(g, prev, ring, 'body')
        prev = ring
    inner, back = loop(1.115, .311, -.279, -.861), loop(.66, .294, -.30, -.84)
    _strip(g, prev, inner, 'light')
    _strip(g, inner, back, 'steel')
    g.face(back, 'black', frame[:, 2])


def _foil(g, origin, frame, points, normal, width, color, small=False):
    # Both sides have explicit thickness. For the concave main piece,
    # the triangular root and the broad face are triangulated independently.
    q = np.array(points, float)
    n = g.unit(g.V(normal))
    # Work in the plane of the plate for consistent flat highlights.
    center = q.mean(axis=0)
    q -= np.outer((q-center) @ n, n)
    if np.dot(np.cross(q[1]-q[0], q[2]-q[1]), n) < 0:
        n = -n

    def ring(scale, height):
        return [origin + frame @ (center + scale*(v-center) + n*height) for v in q]
    a, b = ring(.986 if not small else 1, -width/2), ring(.986 if not small else 1, width/2)
    if small:
        _strip(g, a, b, 'nose')
    else:
        edge = ring(1, 0)
        _strip(g, a, edge, 'light')
        _strip(g, edge, b, 'plate')
    outward = np.cross(b[1]-b[0], b[2]-b[1])
    for loop, axis in ((a, -outward), (b, outward)):
        if len(points) == 8:
            g.face(loop[:6], color, axis)
            g.face([loop[i] for i in (0, 5, 6, 7)], color, axis)
        else:
            g.face(loop, color, axis)


def _fins(g, origin, frame, small=False):
    # This entire silhouette is independent from the central skin.
    for side in (-1, 1):
        wing = [(.35, 1.06), (1.70, -1.44), (1.738, -1.54), (1.728, -1.88),
                (1.67, -1.965), (.55, -2.025), (.365, -2.87), (.329, -2.92)]
        if small:
            wing = [wing[i] for i in (0, 2, 4, 7)]
        _foil(g, origin, frame, [(side*x, .065+.16*x, z) for x,z in wing],
              (-side*.16, 1, 0), .038, 'body', small)
        _foil(g, origin, frame, [(side*x, -.331, z) for x,z in
              [(.24, -3.56), (.98, -4.04), (.99, -4.32), (.24, -4.35)]],
              (0, 1, 0), .033, 'nose', small)
    _foil(g, origin, frame, [(0, -.33, -2.66), (0, -1.24, -4.52),
          (0, -1.25, -5.25), (0, -.325, -5.43)], (1, 0, 0), .071, 'body', small)
    if not small:
        for y,z0,z1 in [(-1.215, -5.55, -4.84), (-.553, -5.55, -4.37)]:
            g.cyl((0,y,z0), (0,y,z1), .035, 'nose', 12)


def finish(g):
    """Replace the old miniature, keeping the pivot at the origin."""
    origin, frame = np.zeros(3), np.eye(3)
    g.group('P-500')
    g.nodes['P-500'][1].clear()
    _turn(g, origin, frame, _SKIN, 40)
    _chin(g, origin, frame, False)
    for side in (-1, 1):
        _foil(g, origin, frame, [(side*x, y, z) for x,y,z in
              [(.35,-.32,1.10), (.263,-.614,1.10), (.17,-.50,1.59),
               (.107,-.415,1.80), (.27,-.32,1.66)]], (side,-.45,.25), .026, 'body')
    for i in range(10):
        p = .308 * np.array([cos(i*tau/10), sin(i*tau/10), 0])
        g.cyl(p+(0,0,-5.848), p+(0,0,-5.836), .008, 'steel', 6, .010)
    g.group('P-500 display fins')
    g.nodes['P-500 display fins'][1].clear()
    _fins(g, origin, frame)


def _sleeve(g, a, frame, length):
    # The wall turns inward at the two ends and back at the rear. A shared
    # circumference closes all the openings between the lining and hoops.
    profile = [(.052, 1.055, None), (.052, 1.106, 'steel'), (.052, 1.155, 'light'),
               (.084, 1.19, 'plate'), (.192, 1.19, 'light'), (.225, 1.13, 'plate')]
    for f in (.09, .38, .63, .90):
        z = length*f
        profile.extend([(z-.115, 1.13, 'hull'), (z-.095, 1.19, 'plate'),
                        (z+.095, 1.19, 'light'), (z+.115, 1.13, 'plate')])
    profile.extend([(length-.225, 1.13, 'hull'), (length-.192, 1.19, 'plate'),
                    (length-.084, 1.19, 'light'), (length-.052, 1.155, 'plate'),
                    (length-.052, 1.106, 'light'), (length-.052, 1.055, 'steel'),
                    (length-.215, 1.055, 'steel'), (.215, 1.055, 'black'),
                    (.052, 1.055, 'steel')])
    _turn(g, a, frame, profile, 28, None, None)


def _saddle(g, p, frame):
    # The upper row fits the painted exterior. The two tiny hidden ends
    # are buried in the metal instead of appearing in the hollow centre.
    rings = []
    for angle in np.linspace(-.85, .85, 9):
        x, y = sin(angle), -cos(angle)
        def arc(r, z):
            return p + frame @ (x*r, y*r, z)
        def foot(z):
            return g.V((p[0] + x*1.21/sin(.85), g.deck_height(p[2]+z)-.035, p[2]+z))
        rings.append([foot(-.625), arc(1.235, -.56), arc(1.115, -.51),
                      arc(1.115, .51), arc(1.235, .56), foot(.625)])
    for a,b in zip(rings, rings[1:]):
        _strip(g, a, b, ('hull', 'hull', 'plate', 'hull', 'plate', 'hull'))
    for loop, side in ((rings[0], -1), (rings[-1], 1)):
        g.face([loop[i] for i in (0,1,4,5)], 'hull', frame[:,0]*side)
        g.face(loop[1:5], 'plate', frame[:,0]*side)


def finish_ship(g):
    """Replace the open shells and shortened display caps of the base art."""
    for i in range(16):
        # The original hinge pivots define the basis, including the tilt.
        name = f'Bazalt tube {i}'
        g.group(name)
        g.nodes[name][1].clear()
        d = g.unit(g.nodes[f'B hatch {i}'][0] - g.nodes[f'B rear {i}'][0])
        up = np.array((0, d[2], -d[1]))
        frame = np.column_stack(((1, 0, 0), up, d))
        a, b = [g.nodes[f'{label} {i}'][0] - up*1.16 for label in ('B rear', 'B hatch')]
        length = np.linalg.norm(b-a)
        _sleeve(g, a, frame, length)
        for f in (.18, .72):
            _saddle(g, a + (b-a)*f, frame)
        name = f'Load {i}'
        g.group(name)
        g.nodes[name][1].clear()
        center = b - 6.07*d
        _turn(g, center, frame, _SMALL, 16)
        _chin(g, center, frame, True)
        _fins(g, center, frame @ np.diag((.51, .51, 1)), True)
