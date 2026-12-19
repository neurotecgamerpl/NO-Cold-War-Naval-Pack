"""Check the actual TC01 data installed by the DDG-993 factory (metres, +Z bow)."""
from pathlib import Path
import sys
import re

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from kidd import read_parts
from tico_mesh import check_hull


def main():
    assets = ROOT / 'assets'
    materials, nodes = read_parts(assets / 'kidd.mesh.gz')
    for key, (name, alpha) in materials.items():
        if key == 101:
            assert not name
            continue
        with Image.open(assets / name) as image:
            assert image.format == 'PNG'
            if alpha:
                assert image.convert('RGBA').getchannel('A').getextrema() == (0, 255)
    for name, (pivot, groups) in nodes.items():
        assert np.isfinite(pivot).all() and groups, name
        assert not re.search(r'\b(?:crew|sailors?|flags?)\b', name, re.I), name
        for key, triangles in groups.items():
            assert key in materials and len(triangles) and np.isfinite(triangles).all(), (name, key)
            np.testing.assert_allclose(np.linalg.norm(triangles[:, :, 3:6], axis=2), 1., atol=2e-5, err_msg=name)
    check_hull(nodes)
    skin = np.vstack([part[1][:, :, :3].reshape(-1, 3) + pivot
                      for name, (pivot, part) in nodes.items() if name.startswith('Hull ')])
    span = np.ptp(skin, axis=0)
    np.testing.assert_allclose(span[[2, 0]], [171.6024, 16.764], rtol=0, atol=.001)
    for name in ('Air search', 'Navigation low', 'Screw port', 'Screw starboard'):
        assert name in nodes, name
    for side in ('port', 'starboard'):
        for loc in ('Bow', 'Quarter'):
            assert 20 in nodes[f'{loc} 993 {side}'][1]
    _, tico = read_parts(assets / 'tico.mesh.gz')
    for i in range(4):
        for part in ('Gun mount', 'Gun elevation'):
            name = f'{part} {i}'
            # Kidd should have Tico's paint, geometry and visual barrel direction.
            np.testing.assert_allclose(nodes[name][1][7], tico[name][1][7], atol=2e-5)
    for i, sign in ((0, 1), (1, -1)):
        faces = nodes[f'Gun elevation {i}'][1][7]
        np.testing.assert_allclose((faces[:, :, 2] * sign).max(), 54 * .127, atol=1e-5)
        ped = nodes[f'Rail pedestal {i}'][0]
        np.testing.assert_allclose(ped, nodes[f'Rail pair {i}'][0], atol=.001)
        assert np.sign(ped[2]) == sign
        assert nodes[f'Dish base {i}'][0][1] > 15 and f'Dish {i}' in nodes
        for j in (0, 1):
            seat = nodes[f'Standard display {i} {j}'][0]
            door = nodes[f'Rail door {i} {j}'][0]
            np.testing.assert_allclose(seat[[0, 2]], door[[0, 2]], atol=.01)
            assert door[1] < seat[1]
    tubes = [nodes[f'Canister {i}'] for i in range(8)]
    assert len({tuple(p) for p, _ in tubes}) == 8
    for i, (pivot, groups) in enumerate(tubes):
        d = np.array([.819 if i < 4 else -.819, .574, 0])
        verts = np.vstack([t[:, :, :3].reshape(-1, 3) for t in groups.values()])
        # A deck launch socket belongs at the open end of its own canister.
        depths = verts @ (d / np.linalg.norm(d))
        assert abs(depths.max()) < .02 and depths.min() < -4, i
    count = sum(len(t) for _, groups in nodes.values() for k, t in groups.items() if k != 101)
    print(f'PASS: DDG-993 mesh {span[2]:.4f} × {span[0]:.4f} m, {count:,} visible triangles. '
          '24 matched hull/collider panels, materials, articulation, eight oriented deck sockets and four hull numbers.')


if __name__ == '__main__':
    main()
