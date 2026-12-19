"""Regression check for the packaged Prj.956 and 1164 turret artwork.

From the source root, with Blender 4.3:
blender -b --factory-startup --python-exit-code 1 --python tests/sarych_hood_bvh.py

Read the TC01 game mesh directly. No scene import, render or authoring step.
"""
from collections import Counter, defaultdict
from math import radians
from pathlib import Path
import sys

import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tico_mesh import load


ANGLES = range(-20, 95)


def tree(faces):
    vertices = faces.reshape(-1, 3)
    triangles = np.arange(len(vertices)).reshape(-1, 3)
    return BVHTree.FromPolygons(vertices.tolist(), triangles.tolist(), all_triangles=True)


def check_shell(faces, label):
    # The shell is the largest connected island. Separately modelled trim,
    # windows and handles do not need to be welded to its skin. Topology is
    # matched by position, ignoring deliberate UV and shading discontinuities.
    _, ids = np.unique(faces.reshape(-1, 3), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    neighbors = defaultdict(list)
    for t, tri in enumerate(ids):
        for v in tri:
            neighbors[v].append(t)
    unseen = set(range(len(ids)))
    shell = []
    while unseen:
        island = [unseen.pop()]
        for t in island:
            for v in ids[t]:
                for other in neighbors[v]:
                    if other in unseen:
                        unseen.remove(other)
                        island.append(other)
        if len(island) > len(shell):
            shell = island
    # Trim, step and handrail islands now outnumber the base shell. Identify
    # the shell by its required topology and XYZ span across the whole cover.
    span = np.ptp(faces[shell].reshape(-1,3),axis=0)
    if len(shell) < 2300 or not np.allclose(span, [5.50,3.29,5.20], atol=.002):
        raise AssertionError(f'{label} has no continuous main shell')
    edges = Counter((tri[i-1], tri[i]) for tri in ids[shell] for i in range(3))
    broken = sum(count != 1 or edges[b, a] != 1 for (a, b), count in edges.items())
    if broken:
        raise AssertionError(f'{label} has {broken} unmatched or duplicated edges')


def check_turret(ship, index):
    cover = f'Gun mount {index}'
    moving = f'Gun elevation {index}'
    foundation = f'AK-130 foundation {index}'
    if foundation not in ship:
        foundation = 'AK-130 foundation'
    origin = ship[moving][0]

    def relative(name):
        pivot, batches = ship[name]
        local = np.concatenate([batch[:, :, :3] for batch in batches.values()])
        return local + (pivot - origin)

    # In TC01 +Y is up. The aft model is already posed 180 degrees around Y,
    # so the same positive local pitch has the opposite sign in ship space.
    sign = 1 if index == 0 else -1
    hood = relative(cover)
    check_shell(hood, cover)
    pedestal = relative(foundation)
    stationary = tree(np.concatenate([hood, pedestal]))
    # Check separate fixed and rotating parts as well as the pitch display.
    anchor = origin-ship[cover][0]
    fixed = tree(pedestal+anchor)
    for yaw in range(0,360,5):
        transform = np.array(Matrix.Rotation(radians(yaw),3,'Y'))
        assert not fixed.overlap(tree((hood+anchor) @ transform.T)), (cover,yaw)
    assert np.max((hood+anchor)[:,:,1]) > 3.78
    assert np.all(((hood+anchor).reshape(-1,3)[(hood+anchor)[:,:,1].ravel()>3.53,0])*sign > 1)
    display = relative(moving)
    np.testing.assert_allclose(origin - ship[cover][0], (0, 1.63, sign*.5506), atol=1e-5)
    np.testing.assert_allclose((display[:, :, 2] * sign).max(), 7.7984, atol=1e-5)
    for angle in ANGLES:
        rotation = np.array(Matrix.Rotation(radians(-sign*angle), 3, 'X'))
        collisions = stationary.overlap(tree(display @ rotation.T))
        if collisions:
            raise AssertionError(f'{moving} intersects the cover or base at {angle} degrees '
                                 f'({len(collisions)} triangle pairs)')


if __name__ == '__main__':
    ship, _ = load('sarych', 'sarych')
    for index in (0, 1):
        check_turret(ship, index)
    twin,_ = load('atlant-twin','sarych')
    check_turret(twin, 0)
    print(f'PASS: all three TC01 hoods closed, revised pivots and tips checked, no moving mesh '
          f'intersections in 72 yaw poses and {len(ANGLES)} pitch poses each ({ANGLES[0]} to {ANGLES[-1]} degrees).')
