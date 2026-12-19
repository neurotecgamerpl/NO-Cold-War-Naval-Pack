"""Generate Atlant's three TC01 art replacements from the Sarych bow display.

From the source root, run python tools/atlant_twin.py after rebuilding Sarych.
Geometry and paint are stored in the same game format as the donor meshes.
The original Atlant archive remains available to the 1.1.x hull tools.
"""
import argparse
import gzip
from pathlib import Path
import struct
import numpy as np

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
BASE = 'AK-130 foundation'
COVER = 'Gun mount 0'
DISPLAY = 'Gun elevation 0'
NODES = (BASE, COVER, DISPLAY)
TEXTURE = 'sarych-7.png'
OVERLAY = 'atlant-twin.mesh.gz'


def integer(f):
    return struct.unpack('<I', f.read(4))[0]


def string(f):
    return f.read(integer(f)).decode('utf-8')


def atlant_seat(path):
    """Read the actual deck attachment and the lowest point of its skirt."""
    anchors = {}
    foot = float('inf')
    with gzip.open(path, 'rb') as f:
        assert f.read(4) == b'CWN2'
        f.read(3*integer(f))
        for _ in range(integer(f)):
            name = string(f)
            pivot = np.frombuffer(f.read(12), '<f4').astype(float)
            if name in NODES:
                anchors[name] = pivot
            for _ in range(integer(f)):
                _, count, smooth = struct.unpack('<II?', f.read(9))
                stride = 6 if smooth else 4
                block = f.read(12*stride*count)
                if name == BASE:
                    xyz = np.frombuffer(block, '<f4').reshape(-1, stride, 3)[:, 1:4]
                    foot = min(foot, pivot[1]+xyz[:, :, 1].min())
        assert f.read(1) == b''
    assert set(anchors) == set(NODES) and np.isfinite(foot)
    assert np.array_equal(anchors[COVER][[0, 2]], anchors[BASE][[0, 2]])
    return anchors[COVER], foot


def read_art(path, donor=False):
    """Retain the source corner arrays, including split normals and UVs."""
    names = {BASE+' 0' if donor else BASE:BASE, COVER:COVER, DISPLAY:DISPLAY}
    selected = {}
    with gzip.open(path, 'rb') as f:
        assert f.read(4) == b'TC01'
        table = {}
        for _ in range(integer(f)):
            key = integer(f)
            table[key] = (string(f), f.read(1))
        assert table[7] == (TEXTURE, b'\x00')
        count = integer(f)
        if not donor:
            assert count == len(NODES) and len(table)==1
        for _ in range(count):
            name = string(f)
            pivot = np.frombuffer(f.read(12), '<f4').astype(float)
            layers = integer(f)
            for _ in range(layers):
                index, size = struct.unpack('<II', f.read(8))
                block = f.read(96*size)
                if name in names:
                    assert layers == 1 and index == 7 and size and names[name] not in selected
                    faces = np.frombuffer(block, '<f4').reshape(size,3,8)
                    assert np.isfinite(faces).all() and np.isfinite(pivot).all()
                    np.testing.assert_allclose(np.linalg.norm(faces[:,:,3:6],axis=2), 1, atol=1e-5)
                    assert np.all((faces[:,:,6:] >= 0) & (faces[:,:,6:] <= 1))
                    a,b,c = np.moveaxis(faces[:,:,:3],1,0)
                    assert np.all((np.cross(b-a,c-a)[:,None,:]*faces[:,:,3:6]).sum(-1)>0)
                    selected[names[name]] = (pivot,faces)
        assert f.read(1) == b''
    assert set(selected) == set(NODES)
    return selected


def fit_base(triangles, pivot, foot):
    """Fit the lower edge to the sloping deck and support the existing side trim."""
    result = triangles.copy()
    p = result[:,:,:3]
    bottom = p[:,:,1].min()
    low = p[:,:,1] == bottom
    # The next two height courses form the steel ledge under the original
    # 'Fore battery' trim. Its bottom vertices are just outside the donor rim.
    levels = np.unique(p[:,:,1])
    lip = np.isin(p[:,:,1], levels[1:3])
    radius = np.hypot(p[:,:,0],p[:,:,2])
    lip &= radius>3.55
    assert np.count_nonzero(low) and np.count_nonzero(lip)
    assert np.isclose(radius[lip].max(),3.63,atol=.001)
    for i in (0,2):
        p[:,:,i][lip] *= 1 + .22/radius[lip]
    p[:,:,1][low] = foot-pivot[1]
    # Only the lower side wall changed slope. Keep the two flat caps flat.
    side = np.any(low,axis=1) & ~np.all(low,axis=1)
    n = result[side,:,3:6]
    n[:,:,1] *= (levels[1]-bottom)/(levels[1]-(foot-pivot[1]))
    result[side,:,3:6] = n/np.linalg.norm(n,axis=2,keepdims=True)
    np.testing.assert_allclose(pivot[1]+p[:,:,1].min(),foot,atol=1.e-5)
    np.testing.assert_allclose(np.hypot(p[:,:,0],p[:,:,2]).max(),3.85,atol=1.e-5)
    return result


def write_art(path, parts):
    with path.open('wb') as stream, gzip.GzipFile(filename='',mode='wb',fileobj=stream,mtime=0) as f:
        def text(value):
            blob = value.encode('utf-8')
            f.write(struct.pack('<I',len(blob)))
            f.write(blob)
        f.write(struct.pack('<4sII',b'TC01',1,7))
        text(TEXTURE)
        f.write(struct.pack('<?I',False,len(NODES)))
        for key in NODES:
            pivot,faces = parts[key]
            text(key)
            f.write(pivot.astype('<f4').tobytes())
            f.write(struct.pack('<III',1,7,len(faces)))
            f.write(faces.astype('<f4',copy=False).tobytes())


def build(assets=ASSETS):
    assert (assets/TEXTURE).is_file()
    seat,foot = atlant_seat(assets/'atlant.mesh.gz')
    source = read_art(assets/'sarych.mesh.gz',donor=True)
    delta = seat-source[COVER][0]
    parts = {k:(p+delta,v) for k,(p,v) in source.items()}
    parts[BASE] = (parts[BASE][0],fit_base(parts[BASE][1],parts[BASE][0],foot))
    write_art(assets/OVERLAY,parts)
    shipped = read_art(assets/OVERLAY)
    for key in NODES:
        np.testing.assert_allclose(shipped[key][0],parts[key][0],atol=.00001)
        assert np.array_equal(parts[key][1],shipped[key][1])
    for key in (DISPLAY,COVER):
        assert shipped[key][1].tobytes()==source[key][1].tobytes()
    print('PASS: Atlant cosmetic overlay, three nodes, %d triangles, two identical Sarych mesh arrays, fitted fixed skirt and rim.'%
          sum(len(t) for _,t in shipped.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets',type=Path,default=ASSETS)
    build(parser.parse_args().assets)
