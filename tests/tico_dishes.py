"""Geometry regression test for the CG-47 art. Reads the actual TC01 export."""
from collections import Counter
import numpy as np
from tico_mesh import load


def shells(mesh):
    """Split the painted triangles by shared corners, without relying on UVs."""
    points, indices = np.unique(mesh[:, :, :3].reshape(-1, 3), axis=0, return_inverse=True)
    triangles = indices.reshape(-1, 3)
    graph = [set() for _ in points]
    for a, b, c in triangles:
        graph[a].update((b, c))
        graph[b].update((c, a))
        graph[c].update((a, b))
    left = set(range(len(points)))
    while left:
        cluster = set()
        queue = [left.pop()]
        while queue:
            i = queue.pop()
            cluster.add(i)
            unseen = left.intersection(graph[i])
            left.difference_update(unseen)
            queue.extend(unseen)
        selection = np.isin(triangles[:, 0], list(cluster))
        faces = triangles[selection]
        edges = Counter(tuple(sorted((a, b))) for face in faces for a, b in zip(face, np.roll(face, 1)))
        assert set(edges.values()) == {2}, 'unclosed skin or duplicate triangles'
        yield points[list(cluster)], len(faces)


def check(ship, index):
    pivot, painted = ship[f'Dish {index}']
    base, mount = ship[f'Dish base {index}']
    assert np.array_equal(base, pivot)
    s = 1 if index < 2 else -1
    normal = np.array([0, .543, .84 * s])
    normal /= np.linalg.norm(normal)
    origin = np.array([0, .43, .40 * s])

    def profile(xyz):
        offset = xyz - origin
        z = offset @ normal
        radius = np.linalg.norm(offset - z[:, None]*normal, axis=1)
        return radius, z - .24*radius**2

    # Every corner of the pedestal and its centre cap stays behind the
    # silver face. The cap reaches the back skin so there is no visible gap.
    _, separation = profile(mount[7][:, :, :3].reshape(-1, 3))
    assert -.086 < separation.max() < -.025
    front = back = bowls = 0
    for xyz, size in shells(painted[7]):
        r, gap = profile(xyz)
        if size > 200:
            bowls += 1
            assert np.all(np.minimum(np.abs(gap), np.abs(gap+.086)) < 1e-5)
        elif r.max() > 1.15 and r.min() < .4:
            # Raised ridges on the back skin may share end vertices. Only
            # the diagonal braces span the full gap to a central boss.
            if gap.min() >= -.17 and gap.max() < -.03:
                continue
            # Sample intervening sections of each straight support as well
            # as its endpoints. This catches chords cutting a curved face.
            a, b = xyz[r < .4], xyz[r > 1.15]
            t = np.linspace(0, 1, 21)[:, None, None, None]
            section = a[:, None, :] * (1-t) + b[None, :, :] * t
            _, clearance = profile(section.reshape(-1, 3))
            if gap.max() > 1.:
                assert clearance.min() > .005
                front += 1
            else:
                assert clearance.max() < -.09
                back += 1
    assert (front, back, bowls) == (4, 4, 1)
    for triangles in (painted[7], mount[7]):
        a, b, c = np.moveaxis(triangles[:, :, :3], 1, 0)
        geometric = np.cross(b-a, c-a)
        shading = triangles[:, :, 3:6]
        assert np.all((geometric[:, None] * shading).sum(axis=-1) > 0)


if __name__ == '__main__':
    ship = load('tico')[0]
    for n in range(4):
        check(ship, n)
    print('CG-47 four matching dish pivots, closed skins, winding and strut clearances passed.')
