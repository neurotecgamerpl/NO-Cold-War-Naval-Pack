"""Check the packed CG-52 art, panel seams, origin positions and lid animations."""
import numpy as np
from tico_mesh import load,check_hull


def main():
    ship,mats=load('bunker','bunker')
    assert set(mats)=={1,4,7,20,100,101,102} and {k for k in mats if mats[k]}=={20,102}
    check_hull(ship)
    shell=np.vstack([d[1][:,:,:3]+p for name,(p,d) in ship.items() if name.startswith('Hull ')]).reshape(-1,3)
    dims=np.ptp(shell,axis=0)
    np.testing.assert_allclose([dims[2],dims[0],.85-shell[:,1].min()],
                               np.array([567.,55.,33.])*.3048,atol=.00005)
    assert not any(n.startswith(('Rail ','Standard display','Canister ','Stern cradles','Tico structure Plinth')) for n in ship)
    assert 'Transom name' in ship and 'Air search' in ship
    for side in ('port','starboard'):
        for prefix in ('Bow','Aft'):
            assert 20 in ship[f'{prefix} {side} 52'][1]
        assert f'Screw {side}' in ship and f'Rudder {side}' in ship
    old,_=load('tico')
    for i in range(4):
        for prefix in ('Gun mount','Gun elevation','Dish base','Dish'):
            name=f'{prefix} {i}'
            p,g=ship[name]
            po,go=old[name]
            np.testing.assert_array_equal(p,po)
            # UV coordinates can change if atlas contents differ.
            if prefix == 'Gun elevation' and i < 2:
                # The longer CG-52 profile retains the same cross-sections
                # and moves only the end trim. The taper normals can differ.
                sign = 1 if i == 0 else -1
                a,b = g[7],go[7]
                np.testing.assert_array_equal(a[:,:,:2],b[:,:,:2])
                np.testing.assert_allclose((sign*a[:,:,2]).max(),62*.127,atol=1e-5)
                np.testing.assert_allclose((sign*b[:,:,2]).max(),54*.127,atol=1e-5)
                expected=np.where(sign*b[:,:,2] > 5., (62-54)*.127, 0.)
                np.testing.assert_allclose(sign*(a[:,:,2]-b[:,:,2]),expected,atol=1e-5)
                fixed=(sign*b[:,:,2]).max(axis=1)<5.
                np.testing.assert_array_equal(a[fixed,:,:6],b[fixed,:,:6])
            else:
                np.testing.assert_array_equal(g[7][:,:,:6],go[7][:,:,:6])
    assert {n for n in ship if n.startswith('VLS lid ')}=={f'VLS lid {i}' for i in range(122)}
    for b in range(2):
        p,grp=ship[f'VLS bank {b}']
        bank=grp[7][:,:,:3]+p
        np.testing.assert_allclose(p[2],(41.81,-61.08)[b],atol=.001)
        hinges=[]
        for i in range(61*b,61*b+61):
            q,g=ship[f'VLS lid {i}']
            points=g[7][:,:,:3].reshape(-1,3)
            assert q[1]>p[1] and np.max(np.abs(points[:,0]))<=.335
            assert np.abs(q[2]-p[2]+.4)<4.
            hinges.append(q)
            # The entire closed lid is inside its own bank, clear of the base.
            closed=points+q
            for ax in (0,2):
                assert bank[:,:,ax].min()<closed[:,ax].min()<closed[:,ax].max()<bank[:,:,ax].max()
            assert closed[:,1].min()>p[1]
            # Rotation about the common local X axis should reveal the black recess.
            a=np.deg2rad(88.)
            turned=points[:,2]*np.cos(a)-points[:,1]*np.sin(a)
            assert turned.max()<.1 and turned.min()>-.105
        hinges=np.asarray(hinges)
        for i,pt in enumerate(hinges):
            delta=abs(hinges-pt)
            assert np.sum((delta[:,0]<.675) & (delta[:,2]<.926))==1
    n=sum(len(f) for _,d in ship.values() for k,f in d.items() if k!=101)
    print(f'CG-52 OK: {n} visible triangles, {len(ship)-24} mesh nodes, 24 colliders, 34 paired seams, 122 independent covers.')
    print('Hull %.4f x %.4f m, maximum draught %.4f m.'%(dims[2],dims[0],.85-shell[:,1].min()))


if __name__=='__main__':
    main()
