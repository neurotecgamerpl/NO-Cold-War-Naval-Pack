"""Check both instances, the texture patches and optional 1.4.2 geometry baseline.

Usage from the source directory:
python tests/sarych_142.py [path/to/1.4.2/source]
"""
from pathlib import Path
import sys
import numpy as np
import tico_mesh as tc

def main():
    ship,_ = tc.load('sarych','sarych')
    parts = ['AK-130 foundation ','Gun mount ','Gun elevation ']
    changed={k+str(side) for side in range(2) for k in parts}
    counts = []
    for stem in parts:
        pair=[]
        for side in (0,1):
            name=stem+str(side)
            pivot,batches=ship[name]
            face=batches[7].astype('d')
            assert len(batches)==1 and len(face)<21845
            assert np.all((face[:,:,6:]>=0)&(face[:,:,6:]<=1))
            p=face[:,:,:3]
            v=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
            assert (np.sum(v[:,None,:]*face[:,:,3:6],axis=2)>1e-10).all(),name
            if stem=='Gun mount ':
                high=p.reshape(-1,3)
                assert np.all(high[high[:,1]>3.6,0]*(1-2*side)>1.),name
                assert len(high[high[:,1]>3.6])>100
                # Both cheek decals occupy one dedicated atlas square.
                labels=face[-32:,:,6:]
                assert len(set(map(tuple,np.floor(labels.reshape(-1,2)*8))))==1
                assert np.ptp(labels[:,:,0])>.11 and np.ptp(labels[:,:,1])>.11
            pair.append(len(face))
        assert pair[0]==pair[1]
        counts.append(pair[0])
    print(f'PASS: two matched AK-130 art sets, {sum(counts)} triangles each. Normals, atlas coordinates, labels, asymmetry and mesh limits verified.')
    if len(sys.argv)>1:
        tc.ASSETS=Path(sys.argv[1])/'assets'
        old,_=tc.load('sarych','sarych')
        assert set(old)==set(ship)
        for k,(pivot,batches) in ship.items():
            previous,groups=old[k]
            if k in ('Gun elevation 0','Gun elevation 1'):
                sign=1 if k.endswith('0') else -1
                np.testing.assert_allclose(pivot-previous,[0,0,-1.3194*sign], atol=1e-5)
            else:
                np.testing.assert_array_equal(previous,pivot)
            assert set(batches)==set(groups)
            if k not in changed:
                for mat,mesh in batches.items():
                    np.testing.assert_array_equal(mesh[:,:,:6],groups[mat][:,:,:6])
        print(f'PASS: compared with 1.4.2. Only the two expected local pivot offsets changed. All {len(ship)} material assignments unchanged. Positions and normals outside the six revised art nodes are identical.')
if __name__=='__main__':main()
