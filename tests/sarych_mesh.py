"""Verify what the game reads from TC01, with optional standalone GLB checks."""
from collections import Counter
import json
from pathlib import Path
import struct
import sys
import numpy as np
from tico_mesh import load,check_hull


def glb_check(path,required):
    with open(path,'rb') as f:
        magic,version,size,length,kind=struct.unpack('<4sIII4s',f.read(20))
        assert magic==b'glTF' and version==2 and size==path.stat().st_size and kind==b'JSON'
        model=json.loads(f.read(length))
    assert all('bufferView' in img for img in model['images'])
    assert not any('uri' in b for b in model['buffers'])
    by_name={n['name']:n for n in model['nodes'] if 'mesh' in n}
    assert set(by_name).issuperset(required) and all(not n.startswith('Plate collider ') for n in by_name)
    if 'Sarych eye 0' in required:
        def attached(child,base):
            assert child in [model['nodes'][index]['name'] for index in by_name[base]['children']]
        for i,support in enumerate(('Foremast','Gallery port','Hangar','Foremast','Gallery starboard','Hangar')):
            attached('Sarych eye '+str(i),'Sarych structure '+support)
        for i in range(2):
            for leaf in range(2):
                attached(f'Uragan door {i} {leaf}',f'Uragan mount {i}')
    for name in ('9M38 display 0','9M38 display 1'):
        if name in by_name:
            parent=by_name['Uragan arm '+name[-1]]
            assert name in [model['nodes'][i]['name'] for i in parent['children']]
    print('PASS: %s has %s visible nodes, %s embedded images and no external files.'%(path.name,len(by_name),len(model['images'])))


def main():
    ship,mats=load('sarych','sarych')
    check_hull(ship)
    assert set(mats)=={1,4,7,100,101}
    def points(name):
        p,m=ship[name]
        return np.vstack([v[:,:,:3].reshape(-1,3)+p for v in m.values()])
    visible={name for name in ship if not name.startswith('Plate collider ')}
    hull=np.vstack([points(k) for k in visible if k.startswith('Hull ')])
    np.testing.assert_allclose(np.ptp(hull,axis=0),[17.18,17.30,155.74],atol=.00005)
    assert np.isclose(np.min(hull[:,1]),-7.60)
    for key in ('Main array','Navigation array 0','Navigation array 1','Navigation array 2'):
        assert ship[key][0][1]>20
    for side in ('port','starboard'):
        assert ship['Screw '+side][0][1]<0
    for prefix,start,n in [('Gun mount ',0,6),('Gun elevation ',0,6),('AK-130 foundation ',0,2),
                           ('AK-630 foundation ',2,4),('Uragan base ',0,2),('Uragan mount ',0,2),
                           ('Uragan arm ',0,2),('Moskit tube ',0,8),('M hatch ',0,8)]:
        keys=[key for key in ship if key.startswith(prefix)]
        assert set(keys)=={prefix+str(i) for i in range(start,start+n)},keys
        assert len(set(tuple(ship[key][0]) for key in keys))==n
    for i in range(6):
        name='Gun elevation '+str(i)
        u=points(name)-ship[name][0]
        if i<2:
            assert np.isclose((u[:,2]*(1-2*i)).max(),7.7984)
        else:
            assert np.isclose((u[:,0]*(-1 if i%2==0 else 1)).max(),1.62)
    # Check the artwork axes consumed by SarychVisuals against the actual caps.
    assert sum(n.startswith('Sarych eye ') for n in ship)==6
    assert sum(n.startswith('Uragan door ') for n in ship)==4
    for i in range(6):
        centre,submeshes=ship['Sarych eye '+str(i)]
        axis=np.array([-.6 if i<3 else .6,.22,-.765 if i%3==2 else .765])
        assert centre[0]*axis[0]>0 and centre[2]*axis[2]>0
        axis/=np.linalg.norm(axis)
        mesh=np.concatenate(list(submeshes.values()))
        depth=mesh[:,:,:3]@axis
        disc=mesh[(depth>depth.max()-.0001).all(axis=1)]
        assert len(disc)==12 and np.all(disc[:,:,3:6]@axis>.99999)
    for i in range(2):
        origin=ship[f'Uragan mount {i}'][0]
        np.testing.assert_allclose(ship[f'Uragan arm {i}'][0]-origin,[0,3.12,0],atol=2e-5)
        for j in range(2):
            key=f'Uragan door {i} {j}'
            centre=ship[key][0]-origin
            np.testing.assert_allclose(centre,[.251*(2*j-1),.384,.77*(1-2*i)],atol=2e-5)
            opened=(points(key)-origin)[:,0]+.51*(2*j-1)
            assert np.min(opened*(2*j-1))>.49
    print('PASS: 6 individual front disks with correct normals, 2 underarm pivots and 4 sliding doors.')
    for i in range(8):
        name='M hatch '+str(i)
        center=ship['Moskit tube '+str(i)][0]
        assert (center[0]<0)==(i<4)
        assert (ship[name][0][1]>center[1])==(i%4<2)
    tris=sum(len(v) for k in visible for v in ship[k][1].values())
    print('PASS: Prj. 956, %d visible triangles, 24 convex proxies, 34 matched seams, 6 gun pivots, 2 arms, 8 covers and 4 array pivots.'%tris)
    missile,coat=load('moskit','moskit')
    assert set(missile)=={'Moskit','Moskit fins'} and set(coat)=={49}
    assert all(np.all(p==0) for p,d in missile.values())
    a=np.concatenate([d[49] for p,d in missile.values()])
    pos=a[:,:,:3]
    assert np.isclose(pos[:,:,2].min(),-4.7) and np.isclose(pos[:,:,2].max(),4.7)
    normal=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0])
    assert np.all((normal[:,None,:]*a[:,:,3:6]).sum(axis=2)>0)
    edges=Counter((tuple(row[i-1]),tuple(row[i])) for row in pos for i in range(3))
    assert all(count==1 and edges[b,a]==1 for (a,b),count in edges.items())
    print('PASS: Moskit, %d triangles, all edges paired, normals and UVs valid.'%len(a))
    if len(sys.argv)>1:
        directory=Path(sys.argv[1])
        glb_check(directory/'Prj_956_Sarych.glb',visible)
        glb_check(directory/'P-270_Moskit.glb',set(missile))


if __name__=='__main__':
    main()
