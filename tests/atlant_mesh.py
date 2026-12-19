"""Check actual shipped CWN2 surfaces, pivots, and viewport textures."""
from pathlib import Path
import struct
import gzip

import numpy as np

assets=Path(__file__).resolve().parents[1]/'assets'


def load(path):
    result={}
    with gzip.open(path, 'rb') as f:
        def count():
            return struct.unpack('<I', f.read(4))[0]
        assert f.read(4)==b'CWN2'
        n=count()
        assert n==25
        f.read(n*3)
        for _ in range(count()):
            name=f.read(count()).decode()
            assert name not in result, name
            pivot=np.frombuffer(f.read(12),'<f4').astype(float)
            assert np.isfinite(pivot).all()
            groups={}
            for _ in range(count()):
                swatch=count()
                size=count()
                stride=6 if f.read(1)[0] else 4
                assert swatch<n and swatch not in groups and size
                a=np.frombuffer(f.read(12*stride*size),'<f4').reshape(-1,stride,3)
                assert np.isfinite(a).all(), name
                groups[swatch]=a[:,1:4].astype(float)
                normal=a[:,[0,4,5]] if stride==6 else a[:,:1]
                assert np.max(np.abs(np.linalg.norm(normal,axis=2)-1))<.001, name
                if name.startswith(('P-500','Bazalt tube ','Load ')):
                    v=groups[swatch]
                    cross=np.cross(v[:,1]-v[:,0], v[:,2]-v[:,0])
                    assert ((cross[:,None,:]*normal).sum(-1)>0).all(),name
            assert groups, name
            result[name]=(pivot,groups)
        assert not f.read(1)
    return result


def closed(name,piece):
    v=np.concatenate(list(piece[1].values()))
    _,keys=np.unique(v.reshape(-1,3),axis=0,return_inverse=True)
    faces=keys.reshape(-1,3)
    pairs=np.stack((faces,np.roll(faces,-1,axis=1)),axis=2).reshape(-1,2)
    assert np.unique(pairs,axis=0).shape[0]==len(pairs), name
    undirected,count=np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True)
    assert (count==2).all() and (undirected[:,0]!=undirected[:,1]).all(),name
    return v


def check():
    ship=load(assets/'atlant.mesh.gz')
    actor=load(assets/'bazalt.mesh.gz')
    assert set(actor)=={'P-500','P-500 display fins'}
    for name,piece in actor.items():
        assert not piece[0].any()
        closed(name,piece)
    assert len(ship)==190
    for side in ('port','starboard'):
        for i in range(12):
            key=f'{side} {i:02d}'
            assert np.array_equal(ship['Hull '+key][0],ship['Plate collider '+key][0])
    for i in range(16):
        for prefix in ('Bazalt tube ','Load '):
            closed(prefix+str(i),ship[prefix+str(i)])
        stem=ship['B hatch '+str(i)][0]-ship['B rear '+str(i)][0]
        np.testing.assert_allclose(stem,(0,3.93,12.02),atol=.00001)
        d=stem/np.linalg.norm(stem)
        center=ship['B hatch '+str(i)][0]-1.16*np.array([0,d[2],-d[1]])-6.07*d
        x=(-9.14,9.14,-6.55,6.55)[i%4]
        np.testing.assert_allclose(center,np.array([x,12.93,54.02-i//4*11.41])-6.07*d,atol=.00001)
        pivot,inks=ship['Load '+str(i)]
        points=np.concatenate(list(inks.values())).reshape(-1,3)+pivot-center
        assert np.linalg.norm(points-np.outer(points@d,d),axis=1).max()<1.035
    for name in ('atlant-hull','atlant-walk','plating','deck'):
        with (assets/(name+'.png')).open('rb') as f:
            assert f.read(8)==b'\x89PNG\r\n\x1a\n'
            f.read(8)
            assert struct.unpack('>II',f.read(8))==((4096,512) if name=='atlant-hull' else (1024,1024))
    total=sum(len(v) for key,(_,groups) in ship.items() if not key.startswith('Plate collider ') for v in groups.values())
    print('PASS: 34 closed display, body and tube meshes, aligned pivots, coatings. Atlant base archive triangles before overlay:',total)


if __name__=='__main__':
    check()
