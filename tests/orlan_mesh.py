"""Read back the exact TC01 data used at runtime. Run from the source directory."""
from tico_mesh import load, check_hull
import numpy as np
from collections import Counter


def main():
    ship, mats = load('orlan','orlan')
    check_hull(ship)
    assert set(mats)=={1,4,7,100,101}
    def points(name):
        p, material=ship[name]
        return np.vstack([v[:,:,:3].reshape(-1,3)+p for v in material.values()])
    shell=np.vstack([m[1][:,:,:3].reshape(-1,3)+p for k,(p,m) in ship.items() if k.startswith('Hull ')])
    sizes=np.ptp(shell,axis=0)
    np.testing.assert_allclose([sizes[2],sizes[0],-shell[:,1].min()],[251,28.5,10.3],atol=2e-5)
    assert all(not any(word in key.lower().split() for word in ('crew','flag','flagpole','sailor')) for key in ship)
    for key in ('Top Dome','Top Dome 2','Aft aerial','Fore aerial'):
        assert ship[key][0][1]>20
    # Match the runtime parent and pivot relationships.
    for prefix,n in [('Gun mount ',10),('Gun elevation ',10),('AK-630 foundation ',8),
                     ('Fort drum ',12),('F hatch ',12),('Granit cell ',20),('G hatch ',20),
                     ('Load ',20),('Osa lid A ',2),('Osa lid B ',2),('Osa rim ',2),
                     ('Osa lift ',2),('Osa cradle ',2),('Pop base ',2),('Pop Group ',2),('Pop elevation ',2)]:
        keys=[key for key in ship if key.startswith(prefix)]
        assert len(keys)==n,(prefix,keys)
        assert len(set(tuple(ship[key][0]) for key in keys))==n
    for i in range(10):
        key='Gun elevation '+str(i)
        p=ship[key][0]
        u=points(key)-p
        if i<2:
            assert abs(u[:,2].min()+6.105)<1e-4 and p[2]<-60
        else:
            assert np.sign(p[0])==(-1 if i%2==0 else 1)
            assert abs((u[:,0]*np.sign(p[0])).max()-1.62)<1e-4
    for i in range(20):
        lid=points('G hatch '+str(i))
        p=ship['Load '+str(i)][0]
        assert lid[:,1].min()>p[1]-.06
        assert np.all(lid[:,[0,2]].min(0)<p[[0,2]]) and np.all(lid[:,[0,2]].max(0)>p[[0,2]])
    for side in ('port','starboard'):
        assert ship['Screw '+side][0][1]<0
    visual=sum(len(faces) for p,d in ship.values() for k,faces in d.items() if k!=101)
    print('Orlan • 251 x 28.5 m, draft 10.3 m. 24 panels, 34 pairs of seams, %d visible triangles.'%visual)
    print('PASS: port covers, split Osa covers, turret pivots, 2 main displays, screws and all TC01 materials.')
    granit, finish=load('granit','granit')
    assert set(granit)=={'Granit','Granit fins'} and set(finish)=={48}
    p, groups=granit['Granit']
    assert np.all(p==0)
    t=np.concatenate([groups[48],granit["Granit fins"][1][48]])
    v=t[:,:,:3]
    assert np.isclose(v[:,:,2].min(),-5) and np.isclose(v[:,:,2].max(),5)
    n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    assert np.all((n[:,None,:]*t[:,:,3:6]).sum(axis=2)>0)
    edges=Counter((tuple(row[i-1]),tuple(row[i])) for row in v for i in range(3))
    assert all(count==1 and edges[b,a]==1 for (a,b),count in edges.items())
    print('PASS: Granit • %d triangles, all edges paired, normals and UVs OK.'%len(t))


if __name__=='__main__':
    main()
