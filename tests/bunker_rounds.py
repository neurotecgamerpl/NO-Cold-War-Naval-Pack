"""Check the packed CG-52 TC01 game props. Requires Python and NumPy."""
from collections import Counter
import numpy as np
from tico_mesh import load, ASSETS


def shape(data):
    xyz = data[:,:,:3]
    face = np.cross(xyz[:,1]-xyz[:,0], xyz[:,2]-xyz[:,0])
    assert np.all(np.linalg.norm(face,axis=1)>1.e-9)
    assert np.all((face[:,None,:] * data[:,:,3:6]).sum(-1)>0)
    return xyz


def check():
    shared = {}
    counts = {}
    for letter, key in [('b',1),('c',2)]:
        nodes, textures = load('tomahawk-' + letter, prefix='tomahawk')
        assert set(nodes) == {'Tomahawk','Wing port','Wing starboard'} and textures == {key:False}
        assert np.all(nodes['Tomahawk'][0]==0)
        for name,(pivot,groups) in nodes.items():
            assert set(groups)=={key}
            art = groups[key]
            counts[name]=len(art)
            xyz = shape(art)
            assert np.all((art[:,:,6:8]>=0) & (art[:,:,6:8]<=1))
            edges = Counter((tuple(f[i-1]), tuple(f[i])) for f in xyz for i in range(3))
            assert all(n==1 and edges[(b,a)]==1 for (a,b),n in edges.items())
            volume = np.einsum('ij,ij->',xyz[:,0],np.cross(xyz[:,1],xyz[:,2]))
            assert volume>0
            if name not in shared:
                shared[name]=(pivot,art)
            else:
                np.testing.assert_array_equal(pivot,shared[name][0])
                np.testing.assert_array_equal(art,shared[name][1])
            if name.startswith('Wing'):
                sign=1 if name=='Wing starboard' else -1
                assert pivot[0]*sign>0
                pts=xyz.reshape(-1,3)
                assert np.max((pts[:,0]+pivot[0])*sign)>1
                angle=np.deg2rad(86*sign)
                folded=pts[:,0]*np.cos(angle)+pts[:,2]*np.sin(angle)+pivot[0]
                assert np.abs(folded).max()<.267
    assert (ASSETS/'tomahawk-1.png').read_bytes() != (ASSETS/'tomahawk-2.png').read_bytes()
    print('CG-52 B/C original art: %d triangles each, 3 individually closed meshes, in-bounds UVs, matched pivots and folded silhouette.'%sum(counts.values()))
    nodes, textures = load('standard-vls')
    assert set(nodes) == {'Standard','Booster'} and textures == {46:False}
    assert all(np.all(pivot==0) for pivot,_ in nodes.values())
    original = load('standard')[0]['Standard'][1][46]
    np.testing.assert_array_equal(nodes['Standard'][1][46],original)
    extension = shape(nodes['Booster'][1][46])
    assert abs(extension[:,:,2].max()-original[:,:,2].min())<.005
    print('CG-52 props passed. Closed mesh, normals, two paint maps, matching CG-47 art and independent Booster.')


if __name__ == '__main__':
    check()
