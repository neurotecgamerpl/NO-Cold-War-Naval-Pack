"""Verify the visual revision offline. Optionally pass the 1.4.4 or 1.4.5 source ZIP for a numeric comparison."""
import argparse
import hashlib
import io
from pathlib import Path
import struct
import sys
import zipfile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from kidd import read_parts


# Hull and collider hashes date from 1.4.4. The fitting hash includes the
# revised CG-47 profiles. Hash pivots, connectivity, material slots, vertex
# positions and normals. UV and paint may change.
BASELINE = {
    'Hull': '7dcda2157eacbec4930d44bd2ecb5f99408a1f8b14d88c4811c86af7aa633334',
    'Colliders': '54bedda459de074c532883e910d2979ede5b156c43b686f423f6c120c87f7025',
    'Fittings': '2016acefa6d8a1deb2b55aed267a71b5c2d78e9dd424d311b88f1c35e9e2ba35',
}
FITTINGS = ('Gun mount ', 'Gun elevation ', 'Rail pedestal ', 'Rail pair ', 'Rail door ',
            'Standard display ', 'Canister ', 'Tico structure Plinth ', 'Dish ',
            'Screw ', 'Rudder ', 'Stern frame ')


def protected_nodes(parts):
    return {
        'Hull': sorted(name for name in parts if name.startswith('Hull ')),
        'Colliders': sorted(name for name in parts if name.startswith('Plate collider ')),
        'Fittings': sorted(name for name in parts if name.startswith(FITTINGS)
                           or name in ('Air search', 'Navigation low')),
    }


def check_shape(parts, section, names):
    digest = hashlib.sha256()
    triangles = 0
    for name in names:
        pivot, groups = parts[name]
        digest.update(name.encode('utf8') + b'\0')
        digest.update(pivot.tobytes())
        for key, faces in sorted(groups.items()):
            digest.update(struct.pack('<ii', key, len(faces)))
            digest.update(faces[:, :, :6].tobytes())
            triangles += len(faces)
    assert digest.hexdigest() == BASELINE[section], section + ' geometry or pivots differ from baseline'
    print(f'{section}: {len(names)} nodes, {triangles:,} triangles and pivots match baseline.')


def check_new_art(assets, materials, parts):
    for sign, side in ((-1, 'port'), (1, 'starboard')):
        for kind in ('Raft station', 'Launch fittings', 'Flight deck safety nets',
                     'Bridge life rings', 'Kidd anchor gear', 'Kidd quarterdeck winch'):
            name = f'{kind} {side}'
            pivot, groups = parts[name]
            assert pivot[0] * sign > 0 and sum(map(len, groups.values())) > 0, name
    for kind in ('Bridge and wings', 'Uptake galleries forward', 'Uptake galleries aft',
                 'Hangar access', 'Fore mast platforms', 'Main mast platforms'):
        assert 'Kidd topsides ' + kind in parts, kind

    # Each side of the hull addresses its own half of the vertical atlas.
    # Omit centreline faces where a triangle can straddle the two sides.
    for name, (pivot, groups) in parts.items():
        if not name.startswith('Hull '):
            continue
        faces = groups[1]
        x = faces[:, :, 0] + pivot[0]
        v = faces[:, :, 7]
        assert (v[x.min(axis=1) > .01] >= .5-1e-5).all(), name
        assert (v[x.max(axis=1) < -.01] <= .5+1e-5).all(), name
    with Image.open(assets / materials[1][0]) as atlas:
        a = np.asarray(atlas.convert('RGB'))
        top, bottom = np.split(a, 2, axis=0)
        assert not np.array_equal(top, bottom), 'mirrored hull paint'

    pivot, groups = parts['Kidd structure Flight deck']
    top = groups[4]
    points = top[:, :, :3] + pivot
    uv = np.stack(((points[:, :, 0]+10)/20, (points[:, :, 2]+87)/174), axis=2)
    np.testing.assert_allclose(top[:, :, 6:8], uv, rtol=0, atol=1e-5)
    assert (top[:, 0, 4] > .99).all(), 'landing-deck paint must face up'


def compare_archive(archive, materials, parts, protected):
    with zipfile.ZipFile(archive) as source:
        old_materials, old = read_parts(io.BytesIO(source.read('assets/kidd.mesh.gz')))
    assert all(materials.get(k) == v for k, v in old_materials.items()), 'original material slots changed'
    assert not old.keys() - parts.keys(), 'removed nodes: ' + str(old.keys() - parts.keys())
    assert protected_nodes(old) == protected
    for section, names in protected.items():
        max_pivot = max_vertex = 0.
        for name in names:
            p, groups = parts[name]
            old_p, old_groups = old[name]
            max_pivot = max(max_pivot, float(np.abs(p - old_p).max()))
            for key, previous in old_groups.items():
                faces = groups[key]
                if name in ('Gun elevation 0', 'Gun elevation 1'):
                    # Check the only planned edit since 1.4.5 without
                    # excluding either animated mesh from the comparison.
                    sign = 1 if name.endswith('0') else -1
                    np.testing.assert_array_equal(faces[:, :, :2], previous[:, :, :2])
                    old_z = previous[:, :, 2] * sign
                    expected = np.where(old_z > 5., 54 * .127 - 6.414, 0.)
                    np.testing.assert_allclose(sign * faces[:, :, 2] - old_z, expected, atol=1e-5)
                    fixed = old_z.max(axis=1) < 5.
                    np.testing.assert_array_equal(faces[fixed], previous[fixed])
                    continue
                d = (faces[:, :, :3]+p) - (previous[:, :, :3]+old_p)
                max_vertex = max(max_vertex, float(np.abs(d).max()))
                if name.startswith(('Gun mount ', 'Gun elevation ')):
                    np.testing.assert_array_equal(faces, previous, err_msg=name)
        assert max_pivot == max_vertex == 0., section
        print(f'{section}: max pivot delta {max_pivot:g} m, max unchanged vertex delta {max_vertex:g} m.')
    def visible(nodes):
        return sum(len(f) for _, groups in nodes.values() for k, f in groups.items() if k != 101)
    print(f'{len(old)} to {len(parts)} nodes, {visible(old):,} to {visible(parts):,} visible triangles.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline_zip', nargs='?', type=Path)
    args = parser.parse_args()
    assets = ROOT / 'assets'
    materials, parts = read_parts(assets / 'kidd.mesh.gz')
    protected = protected_nodes(parts)
    for section, names in protected.items():
        check_shape(parts, section, names)
    check_new_art(assets, materials, parts)
    if args.baseline_zip:
        compare_archive(args.baseline_zip, materials, parts, protected)
    print('PASS: DDG-993 visual revision, hull paint, deck UVs and preserved moving fittings.')


if __name__ == '__main__':
    main()
