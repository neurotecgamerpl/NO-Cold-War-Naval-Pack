"""Parametric cruiser loft in metres. The forward axis is +Z, the deck normal is +Y."""
from collections import defaultdict

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import ConvexHull


STERN, BOW = -86.4, 86.4216
WATER = .85
STATIONS = (STERN, -72, -57.5, -39, -25, -11, 2, 15, 29, 43, 54, 69, BOW)
FRACTURE = 100
COLLIDER = 101


def _curve(*controls):
    """Fair the hand-drawn offsets without ringing at the sheer or keel."""
    z, values = np.asarray(controls).T
    return PchipInterpolator(z, values)


_sheer = _curve((STERN, 4.96), (-72.42, 4.44), (-66.6, 4.24), (-66.4, 7.12),
                (28, 7.12), (43.27, 7.50), (54.18, 8.22), (72.48, 9.34), (BOW, 10.17))
_beam = _curve((STERN, 6.75), (-73, 7.20), (-53, 7.93), (-33, 8.29),
               (-12, 8.382), (9, 8.382), (27, 8.15), (42, 7.44), (54, 6.10),
               (65, 5.04), (72.5, 4.0), (80, 2.17), (84, .93), (BOW, 0))
_water_beam = _curve((STERN, 5.91), (-76, 6.47), (-57, 7.24), (-33, 7.9),
                     (-9, 8.15), (11, 8.13), (31, 7.67), (43, 6.53), (55, 4.55),
                     (64, 2.81), (71, 1.37), (76, .39), (78.6, 0), (BOW, 0))
_keel = _curve((STERN, -.29), (-75, -1.32), (-64, -2.42), (-58, -4.13),
               (-51, -5.42), (-36, -5.62), (46, -5.62), (54, -5.69), (59, -6.82),
               (64, -8.42), (70, WATER-10.0584), (73, -8.78), (75, -7.52),
               (76.8, -4.57), (78.6, WATER), (81, 4.03), (84, 7.48), (BOW, 10.17))
_bulb = _curve((STERN, 0), (53, 0), (59, .66), (64, 1.92), (70, 2.65),
               (73, 2.49), (76, 1.42), (78.6, 0), (BOW, 0))
_bulb_profile = _curve((0, 0), (.04, .39), (.14, .74), (.30, .98), (.39, 1),
                       (.51, .90), (.65, .56), (.78, .09), (.85, 0), (1, 0))


def deck(z):
    return float(_sheer(z))


def width(z):
    return float(_beam(z))


def bulwark(z):
    return deck(z) + 1.18*min(1., max(0., (z-55.)/2.))


def side_x(z, y):
    """Half-section at a given elevation. The flared bow tapers into a rounded bulb."""
    bottom = float(_keel(z))
    water_width = float(_water_beam(z))
    if y >= deck(z):
        return width(z)
    if y <= bottom:
        return 0.
    if y >= WATER:
        start = max(WATER, bottom)
        t = (y-start)/(deck(z)-start)
        return water_width + (width(z)-water_width)*t**1.14
    t = (y-bottom)/(WATER-bottom)
    fine = min(1., max(0., (z-38.)/24.))
    bilge = (1-fine)*np.sqrt(1-(1-t)**6) + fine*t**.78
    return water_width*bilge + float(_bulb(z)*_bulb_profile(t))


def _section(z):
    # The first point on the centerline is common to the two sides. Vertical
    # sampling is biased to the turn of the bilge and the lower bow.
    bottom = float(_keel(z))
    lower = np.array([0, .009, .04, .095, .16, .255, .39, .51, .65, .78, .88, 1.])
    upper = np.array([.18, .43, .73, 1.])
    knee = max(bottom, WATER)
    ys = np.r_[bottom + (knee-bottom)*lower, knee + (deck(z)-knee)*upper]
    side = [(side_x(z, y), y, z) for y in ys]
    side[0] = (0., bottom, z)
    lip = min(.105, width(z), bulwark(z)-deck(z))
    inner_z = z-.12 if z == BOW else z
    side.extend([(width(z), bulwark(z), z), (width(z)-lip, bulwark(z), inner_z),
                 (width(z)-lip, deck(z), inner_z)])
    return np.array(side)


def _surface(triangles, deck_paint=False):
    points = np.asarray(triangles)
    a, b, c = points.transpose(1, 0, 2)
    normals = np.cross(b-a, c-a)
    lengths = np.linalg.norm(normals, axis=1)
    keep = lengths > 1e-8
    points = points[keep]
    faces = np.empty((*points.shape[:2], 8))
    faces[:, :, :3] = points
    faces[:, :, 3:6] = (normals[keep]/lengths[keep, None])[:, None, :]
    along = (points[:, :, 2]+87)/174
    if deck_paint:
        faces[:, :, 6] = (points[:, :, 0]+10)/20
        faces[:, :, 7] = along
    else:
        faces[:, :, 6] = along
        faces[:, :, 7] = (points[:, :, 1]+10)/24
    return faces


def _loft():
    # Keep the rise of the aft deck, turn of the keel and start of the bow
    # bulwark as explicit stations. The long parallel middle needs fewer rings.
    stations = np.r_[STERN, -84, -81, -78, -75, -72.42, -69, -66.6, -66.4, -64,
                       -62.223, -60, -58, -56, -54, -51, -48, -44, -39, -33, -26, -19,
                       -12, -6, 0, 5, 9, 15, 20, 24, 28, 31, 35, 38, 41, 43.27, 46, 48,
                       50, 52, 54.18, 55, 56, 57, 59, 61, 63, 64, 65, 66, 68, 69, 70,
                       71, 72.48, 73, 74, 75, 76, 76.8, 77.5, 78, 78.6, 79, 80, 81,
                       82, 83, 84, 85, 86, BOW]
    starboard = np.array([_section(z) for z in stations])
    port = starboard*[-1, 1, 1]
    plates, walking = [], []
    for rings in (starboard, port):
        side = []
        for a, b in zip(rings, rings[1:]):
            for k in range(len(a)-1):
                side.extend([(a[k], a[k+1], b[k+1]), (a[k], b[k+1], b[k])])
        if rings is port:
            side = [(a, c, b) for a, b, c in side]
        plates.extend(side)
    for i in range(len(stations)-1):
        a, b = port[i, -1], port[i+1, -1]
        c, d = starboard[i+1, -1], starboard[i, -1]
        walking.extend([(a, b, c), (a, c, d)])
    # The outer stem and its recessed inner lip already meet on the centerline.
    # Close the broad transom using the same rows as the two sides.
    for k in range(len(starboard[0])-1):
        a, b = port[0, k:k+2]
        d, c = starboard[0, k:k+2]
        plates.extend([(a, b, c), (a, c, d)])
    shell = {1: _surface(plates), 4: _surface(walking, True)}
    _smooth_skin(shell[1])
    return shell


def _smooth_skin(triangles):
    # Weld adjacent rings by position while preserving hard chines and the transom.
    corners = triangles.reshape(-1, 8)
    joints = defaultdict(list)
    for i, point in enumerate(corners[:, :3]):
        joints[tuple(point)].append(i)
    for ids in joints.values():
        normals = corners[ids, 3:6]
        nearby = normals @ normals.T > .80
        corners[ids, 3:6] = nearby @ normals / nearby.sum(axis=1, keepdims=True)


def _divide(polygon, distances):
    """Clip a convex polygon and interpolate normals/UVs at the common edge."""
    if min(distances) >= 0:
        return [], polygon, []
    if max(distances) <= 0:
        return polygon, [], []
    low, high, line = [], [], []
    for i, b in enumerate(polygon):
        da, db = distances[i-1], distances[i]
        if da * db < 0:
            a = polygon[i-1]
            point = a + (b-a) * (da / (da-db))
            low.append(point)
            high.append(point)
            line.append(point[:3])
        if db <= 0:
            low.append(b)
        if db >= 0:
            high.append(b)
        if db == 0:
            line.append(b[:3])
    return low, high, line


def _fan(polygon):
    return [(polygon[0], polygon[i-1], polygon[i]) for i in range(2, len(polygon))]


def _clean(faces):
    result = np.asarray(faces, dtype=float).reshape(-1, 3, 8)
    a, b, c = result[:, :, :3].transpose(1, 0, 2)
    result = result[np.linalg.norm(np.cross(b-a, c-a), axis=1) > 1e-9]
    normals = result[:, :, 3:6]
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    return result


def _merge_straight_edges(contour):
    """Remove redundant intersections with source triangle diagonals."""
    neighbors = defaultdict(set)
    original = {}
    for a, b in contour:
        p = tuple(a.round(6))
        q = tuple(b.round(6))
        if p != q:
            original[p], original[q] = a, b
            neighbors[p].add(q)
            neighbors[q].add(p)
    for p in list(neighbors):
        if len(neighbors[p]) != 2:
            continue
        a, b = neighbors[p]
        chord = np.subtract(b, a)
        if np.linalg.norm(np.cross(np.subtract(p, a), chord)) > 2e-6*np.linalg.norm(chord):
            continue
        neighbors[a].remove(p)
        neighbors[b].remove(p)
        neighbors[a].add(b)
        neighbors[b].add(a)
        del neighbors[p]
    return np.array([(original[a], original[b]) for a, linked in neighbors.items()
                     for b in sorted(linked) if a < b])


class _Tear:
    """The cut axis depends on a piecewise linear profile and a sideways lean."""
    def __init__(self, axis, knots, values, lean):
        self.axis = axis
        self.u, self.v = (axis+1) % 3, (axis+2) % 3
        self.knots = knots
        self.values = values
        self.lean = lean

    def split(self, triangles, contour):
        # Most triangles sit entirely outside the region affected by this cut.
        projected = triangles[:, :, self.axis] - self.lean * triangles[:, :, self.u]
        below = projected.max(axis=1) < self.values.min()
        above = projected.min(axis=1) > self.values.max()
        low, high = list(triangles[below]), list(triangles[above])
        for tri in triangles[~(below | above)]:
            v = tri[:, self.v]
            knots = self.knots[(self.knots > v.min()) & (self.knots < v.max())]
            rest = list(tri)
            for stop in [*knots, None]:
                if stop is None:
                    strip = rest
                else:
                    strip, rest, _ = _divide(rest, [p[self.v]-stop for p in rest])
                distances = [p[self.axis] - self.lean*p[self.u] -
                             np.interp(p[self.v], self.knots, self.values) for p in strip]
                first, second, line = _divide(strip, distances)
                low.extend(_fan(first))
                high.extend(_fan(second))
                if len(line) == 2:
                    contour.append(line)
        return _clean(low), _clean(high)

    def cap(self, contour):
        # Sweep the section edges in the cut's own coordinates. Each row is
        # bounded by its two skin intersections, even where the keel curves.
        segments = _merge_straight_edges(contour)[:, :, [self.u, self.v]]
        a, b = segments[:, 0], segments[:, 1]
        rows = np.unique(segments[:, :, 1].round(7))
        faces = []
        for lo, hi in zip(rows, rows[1:]):
            middle = (lo + hi) / 2
            crossing = (a[:, 1] < middle) != (b[:, 1] < middle)
            if crossing.sum() < 2:
                continue
            start = a[crossing]
            delta = b[crossing] - start
            slope = delta[:, 0] / delta[:, 1]
            u = start[:, 0] + (middle-start[:, 1]) * slope
            # A row can cross a folded tear or an open bulwark more than
            # twice. Pair consecutive crossings to preserve those cut-outs.
            order = np.argsort(u)
            for i in range(0, len(order)-1, 2):
                edges = order[i:i+2]
                x = u[edges] + (np.array([[lo], [hi]])-middle) * slope[edges]
                points = np.zeros((4, 8))
                points[:, self.u] = x.ravel()
                points[:, self.v] = (lo, lo, hi, hi)
                points[:, self.axis] = self.lean*points[:, self.u] + np.interp(
                    points[:, self.v], self.knots, self.values)
                points[:, 6] = points[:, 0 if self.axis == 2 else 2] / 7
                points[:, 7] = points[:, 1] / 8
                faces.extend([points[[0, 1, 3]], points[[0, 3, 2]]])
        result = np.array(faces)
        a, b, c = result[:, :, :3].transpose(1, 0, 2)
        result[:, :, 3:6] = np.cross(b-a, c-a)[:, None, :]
        return _clean(result)


def _back(faces):
    opposite = faces[:, [0, 2, 1]].copy()
    opposite[:, :, 3:6] *= -1
    return opposite


def _tears():
    rng = np.random.default_rng(4709)
    z = np.linspace(-89.5, 89.5, 106)
    center = rng.uniform(-.88, .88, len(z)) + .33*np.sin(.44*z)
    center *= np.clip((86-np.abs(z))/8, 0, 1)
    longitudinal = _Tear(0, z, center, .019)
    transverse = []
    y = np.linspace(-9.85, 12.35, 17)
    for station in STATIONS[1:-1]:
        rough = rng.uniform(-.93, .93, len(y)) + y*rng.uniform(-.077, .077)
        lean = rng.choice((-1, 1))*rng.uniform(.09, .16)
        transverse.append(_Tear(2, y, station+rough, lean))
    return longitudinal, transverse


def _collider(skin, cuts):
    """Bound a convex game collider with a sparse set of surface support points."""
    xyz = np.concatenate([skin, *cuts])[:, :, :3].reshape(-1, 3)
    directions = np.indices((5, 5, 5)).reshape(3, -1) - 2
    directions = directions[:, np.max(np.abs(directions), axis=0) == 2]
    selected = np.argmax(xyz @ directions, axis=0)
    # Quantize only the collider to suppress sliver faces from nearly identical
    # cap and plating vertices. The visible geometry keeps the original precision.
    vertices = np.unique(xyz[selected].round(3), axis=0)
    hull = ConvexHull(vertices)
    points = vertices[hull.simplices]
    normals = hull.equations[:, :3]
    a, b, c = points.transpose(1, 0, 2)
    reverse = np.sum(np.cross(b-a, c-a)*normals, axis=1) < 0
    points[reverse] = points[reverse][:, [0, 2, 1]]
    faces = np.zeros((len(points), 3, 8))
    faces[:, :, :3] = points
    faces[:, :, 3:6] = normals[:, None]
    return faces


def split_hull(emit, shell=None):
    if shell is None:
        shell = _loft()
    longitudinal, transverse = _tears()
    last_caps, last_edges = None, []
    for index in range(len(STATIONS)-1):
        next_edges, contour = [], []
        section = {}
        if index < len(transverse):
            tear = transverse[index]
            for material, faces in shell.items():
                section[material], shell[material] = tear.split(faces, contour)
            next_caps = longitudinal.split(tear.cap(contour), next_edges)
        else:
            section = shell
            next_caps = None
        contour = last_edges + next_edges
        skins = {mat: longitudinal.split(mesh, contour) for mat, mesh in section.items()}
        center = longitudinal.cap(contour)
        for side, label in enumerate(('port', 'starboard')):
            cuts = [center if side == 0 else _back(center)]
            if last_caps is not None:
                cuts.append(_back(last_caps[side]))
            if next_caps is not None:
                cuts.append(next_caps[side])
            name = f'{label} {index:02d}'
            skin = skins[1][side]
            xyz = skin[:, :, :3].reshape(-1, 3)
            pivot = (xyz.min(axis=0)+xyz.max(axis=0)) / 2
            for material, pair in skins.items():
                emit('Hull '+name, pivot, material, pair[side])
            emit('Hull '+name, pivot, FRACTURE, np.concatenate(cuts))
            emit('Plate collider '+name, pivot, COLLIDER, _collider(skin, cuts))
        last_caps, last_edges = next_caps, next_edges
