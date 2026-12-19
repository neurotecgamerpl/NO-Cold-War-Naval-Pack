"""Compare the three shipped displays to a pair of profiles in the original OBJ.

Run python tests/twin_profiles.py [path/to/Sarych.obj] in the source root.
All offsets are mesh coordinates in CWNP. No game installation required.
"""
import sys

import numpy as np
from atlant_mesh import assets, load as read_cwn2
from tico_mesh import load


def original(path):
    names = ('ak130_45', 'ak130_barrels_47', 'ak130_51', 'ak130_barrels_53', 'parts_5')
    groups = {name: [] for name in names}
    group = None
    with open(path, encoding='utf8') as f:
        for line in f:
            if line.startswith('o '):
                group = groups.get(line.strip().split('_sovremenny_')[-1])
            elif line.startswith('v ') and group is not None:
                group.append([float(c) for c in line.split()[1:4]])
    profiles = []
    for side, index, level, middle in ((1, 45, .1429, .71), (-1, 51, .0976, .81)):
        base = np.array(groups['parts_5'])*[1,1,side]
        ring = base[(abs(base[:,0]) < .03) & (base[:,1] == level)
                    & (abs(base[:,2]-middle) < .04), 2]
        center = (ring.min()+ring.max())/2
        p = np.array(groups[f'ak130_{index}'])*[1,1,side]
        def extent(h):
            return p[(abs(p[:,0]) < .015) & np.isclose(p[:,1]-p[:,1].min(), h),2].max()
        end = (np.array(groups[f'ak130_barrels_{index+2}'])[:,2]*side).max()
        profiles.append((np.array([extent(.0236),extent(.0227),end])-center)*69)
    np.testing.assert_allclose(np.diff(profiles[0]), np.diff(profiles[1]), atol=1e-6)
    return np.mean(profiles, axis=0)


def profile(ship, i):
    sign = 1-2*i
    pivot, cover = ship[f'Gun mount {i}']
    axis, insert = ship[f'Gun elevation {i}']
    shell = cover[7][:,:,:3].reshape(-1,3)
    v = insert[7][:,:,:3].reshape(-1,3)
    shoulder = np.isclose(abs(v[:,0]), .793) & np.isclose(v[:,1], 0, atol=1e-5)
    cheek = np.isclose(abs(shell[:,0]), .919) & np.isclose(shell[:,1], 1.63)
    z = sign*(v[:,2].astype(float)+axis[2]-pivot[2])
    ends = [z[v[:,0]*s>0].max() for s in (-1,1)]
    np.testing.assert_allclose(ends[0],ends[1],atol=1e-5)
    return np.array([z[shoulder].max(), (sign*shell[cheek,2]).max(), ends[0]])


if __name__ == '__main__':
    expected = np.array([1.8906,2.6289,8.3490])
    if len(sys.argv)>1:
        expected = original(sys.argv[1])
        print('PASS: mean of two aligned OBJ profiles in game art units',expected.round(5))
    ship,_ = load('sarych','sarych')
    twin, paints = load('atlant-twin','sarych')
    base = read_cwn2(assets/'atlant.mesh.gz')
    assert set(twin) == {'Gun mount 0','Gun elevation 0','AK-130 foundation'} <= set(base)
    assert paints == {7:False}
    np.testing.assert_array_equal(twin['Gun mount 0'][0],base['Gun mount 0'][0])
    for key in ('Gun mount 0','Gun elevation 0'):
        np.testing.assert_array_equal(ship[key][1][7], twin[key][1][7])
    order = tuple(base)
    base.update(twin)
    assert tuple(base)==order and len(base)==190
    for label, model, number in [('956 fore',ship,0),('956 aft',ship,1),('1164',base,0)]:
        actual = profile(model,number)
        np.testing.assert_allclose(actual, expected, atol=1e-5)
        assert actual[0] < actual[1] < actual[2]
        print('PASS:',label,'recess %.4f, outer projection %.4f, face to tip %.4f' %
              (actual[1]-actual[0],actual[2]-actual[1],actual[2]-actual[0]))
    total = sum(len(v) for key,(_,groups) in base.items() if not key.startswith('Plate collider ') for v in groups.values())
    assert total==279244
    print('PASS: same moving geometry, split normals and UVs. Final Atlant has',total,'visible triangles.')
