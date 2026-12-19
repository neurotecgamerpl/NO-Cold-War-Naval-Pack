"""Validate the three TC01 exports using only the packaged assets and NumPy."""
import gzip
from pathlib import Path
import struct

import numpy as np


ASSETS = Path(__file__).resolve().parents[1] / 'assets'


def load(name, prefix='tico'):
    with gzip.open(ASSETS / (name + '.mesh.gz'), 'rb') as stream:
        def integer():
            return struct.unpack('<i', stream.read(4))[0]

        def string():
            return stream.read(integer()).decode('utf-8')

        assert stream.read(4) == b'TC01'
        materials = {}
        for _ in range(integer()):
            key, texture = integer(), string()
            assert key not in materials
            materials[key] = stream.read(1) == b'\x01'
            if key == 101:
                assert texture == ''
            else:
                assert texture == ('fracture.png' if key == 100 else f'{prefix}-{key}.png')
                with (ASSETS / texture).open('rb') as image:
                    assert image.read(8) == b'\x89PNG\r\n\x1a\n'
        nodes = {}
        for _ in range(integer()):
            label = string()
            pivot = np.frombuffer(stream.read(12), '<f4').astype(float)
            assert label not in nodes and np.isfinite(pivot).all()
            groups = {}
            for _ in range(integer()):
                key, count = integer(), integer()
                assert key in materials and key not in groups and count > 0
                faces = np.frombuffer(stream.read(count * 96), '<f4').reshape(count, 3, 8)
                assert np.isfinite(faces).all()
                np.testing.assert_allclose(np.linalg.norm(faces[:, :, 3:6], axis=2), 1, atol=1e-5)
                groups[key] = faces
            assert groups
            nodes[label] = pivot, groups
        assert not stream.read(1)
        return nodes, materials


def check_hull(ship):
    panels = {f'{side} {i:02d}' for side in ('port', 'starboard') for i in range(12)}
    for prefix in ('Hull ', 'Plate collider '):
        assert {k[len(prefix):] for k in ship if k.startswith(prefix)} == panels
    unmatched, seams = {}, set()
    for name in sorted(panels):
        pivot, skin = ship['Hull ' + name]
        center, proxy = ship['Plate collider ' + name]
        assert set(skin) == {1, 4, 100} and set(proxy) == {101}
        assert np.array_equal(center, pivot)
        faces = proxy[101]
        points = faces[:, :, :3].reshape(-1, 3)
        assert len(faces) < 255 and np.linalg.matrix_rank(points-points.mean(0)) == 3
        # The outward planes of a convex collider contain all its vertices.
        normals = faces[:, 0, 3:6]
        planes = np.sum(faces[:, 0, :3]*normals, axis=1)
        assert np.max(points @ normals.T - planes) < 1e-4
        for face in skin[100]:
            # UVs and normal magnitudes survive the change in local origin.
            key = (tuple(abs(face[0, 3:6])), tuple(face[0, 6:]),
                   tuple(sorted(tuple(v[6:]) for v in face[1:])))
            xyz = face[:, :3] + pivot
            if key not in unmatched:
                unmatched[key] = name, xyz, face[0, 3:6]
                continue
            other, vertices, normal = unmatched.pop(key)
            assert np.max(abs(xyz-vertices[[0, 2, 1]])) < 2e-5
            assert np.array_equal(normal, -face[0, 3:6])
            seams.add((other, name))
    expected = {(f'{s} {i:02d}', f'{s} {i+1:02d}') for s in ('port','starboard') for i in range(11)}
    expected.update((f'port {i:02d}', f'starboard {i:02d}') for i in range(12))
    assert not unmatched and seams == expected


def check_pivots(ship):
    for side, sign in [('port', -1), ('starboard', 1)]:
        for location, z in [('Bow', 72.48), ('Aft', -83.23)]:
            p, material = ship[f'{location} {side} 47']
            assert sign*p[0] > 1 and abs(p[2]-z) < .1 and 20 in material
        for label in ('Rudder', 'Screw'):
            p = ship[f'{label} {side}'][0]
            assert sign*p[0] > 1 and p[1] < 0 and p[2] < -70
    assert 102 in ship['Transom name'][1]
    assert ship['Navigation high'][0][1] > ship['Navigation low'][0][1] > 15
    assert ship['Air search'][0][1] > 25
    for i, z in enumerate([54.18, -72.425, 3.638, 3.638]):
        p = ship[f'Gun mount {i}'][0]
        assert abs(p[2]-z) < .01 and np.array_equal(p, ship[f'Gun elevation {i}'][0])
        dish = ship[f'Dish base {i}'][0]
        assert dish[1] > 20 and np.array_equal(dish, ship[f'Dish {i}'][0])
    for i, z in enumerate([43.27, -62.223]):
        p = ship[f'Rail pedestal {i}'][0]
        assert abs(p[2]-z) < .01 and np.array_equal(p, ship[f'Rail pair {i}'][0])
        for j, x in enumerate([-1.443, 1.443]):
            display, printed = ship[f'Standard display {i} {j}']
            assert abs(display[0]-x) < .01 and abs(display[2]-z) < .5 and 7 in printed
    tubes = {tuple(ship[f'Canister {i}'][0]) for i in range(8)}
    assert len(tubes) == 8 and all(p[2] < -79 for p in tubes)


def check_dimensions(ship):
    water=.85
    sides=np.vstack([d[1][:,:,:3]+p for name,(p,d) in ship.items() if name.startswith('Hull ')])
    bounds=sides.reshape(-1,3)
    dims=np.ptp(bounds,axis=0)
    # Overall hull dimensions in the NAVSEA entry for CG-47. The folding
    # gallery nets and the raised lettering are outside the shell.
    np.testing.assert_allclose([dims[2],dims[0],water-bounds[:,1].min()],
                               np.array([567.,55.,33.])*.3048,atol=.00005)
    np.testing.assert_allclose(np.max(abs(bounds[:,0])),8.382,atol=.00002)
    visual=[len(faces) for _,d in ship.values() for k,faces in d.items() if k!=101]
    print('CG-47 hull %.4f x %.4f m, maximum draught %.4f m. %d visual triangles.' %
          (dims[2],dims[0],water-bounds[:,1].min(),sum(visual)))
    assert not any(n.startswith('Hull ') and set(d)!={1,4,100} for n,(_,d) in ship.items())
    # Animated accessories are attached to a valid tracker even in the rest pose.
    for j in range(2):
        ps,sd=ship['Rail pedestal '+str(j)]
        pf,fd=ship['Tico structure Plinth '+str(j)]
        bottom=sd[7][:,:,1].min()+ps[1]
        top=fd[7][:,:,1].max()+pf[1]
        assert -.2 < bottom-top < .02
    for j in (2,3):
        p,sd=ship['Gun mount '+str(j)]
        assert abs(sd[7][:,:,1].min()+p[1]-15.92)<.05


def check_model_poses(ship):
    # Both orientations of the static displays must give the same visible
    # mesh and normals as the detached game prefab under a rigid rotation.
    local = load('standard')[0]['Standard'][1][46]
    for i, sign in enumerate((1, -1)):
        pose = np.array([[sign, 0, 0], [0, 0, 1], [0, -sign, 0]])
        assert np.linalg.det(pose) == 1
        for j in (0, 1):
            display = ship[f'Standard display {i} {j}'][1][7]
            for start in (0, 3):
                sl = slice(start, start+3)
                np.testing.assert_allclose(local[:, :, sl] @ pose.T, display[:, :, sl], atol=1e-5)
            lid, surfaces = ship[f'Rail door {i} {j}']
            origin = ship[f'Standard display {i} {j}'][0]
            np.testing.assert_allclose(lid[[0,2]], origin[[0,2]], atol=1e-5)
            closed = surfaces[7][:, :, :3] + lid
            assert np.max(closed[:, :, 1]) < np.min(display[:, :, 1]) + origin[1]
            assert np.max(np.abs(closed[:, :, 0]-lid[0])) + np.max(np.abs(display[:, :, 0])) < .985
            # At the lower keyframe even the highest visible point is hidden.
            assert np.max(display[:, :, 1]) + origin[1] - 5.3 < lid[1]-.12
    assert len([n for n in ship if n.startswith('Rail door ')])==4
    # The visible end of each animated node meets the existing game effect.
    for i, (axis, sign, offset) in enumerate(((2,1,54*.127),(2,-1,54*.127),(0,-1,1.604),(0,1,1.604))):
        face = ship[f'Gun elevation {i}'][1][7]
        assert abs(np.max(face[:, :, axis] * sign) - offset) < 1e-4


if __name__ == '__main__':
    ship, mats = load('tico')
    assert set(mats)=={1,4,7,20,100,101,102} and {k for k in mats if mats[k]}=={20,102}
    check_hull(ship)
    check_dimensions(ship)
    check_pivots(ship)
    check_model_poses(ship)
    for name, key in [('Standard', 46), ('Harpoon', 47)]:
        prop, materials = load(name.lower())
        assert set(prop) == {name} and set(materials) == {key}
        pivot, groups = prop[name]
        assert np.all(pivot == 0) and np.ptp(groups[key][:, :, 2]) > 2.5
    print("TC01 geometry, 24 colliders, 34 paired seams, markings, pivots and both props passed.")
