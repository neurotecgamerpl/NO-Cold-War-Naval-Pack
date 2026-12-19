"""Geometry checks on the actual Orlan TC01 archive, including fracture faces."""
from collections import Counter
import sys
from pathlib import Path
import numpy as np
from tico_mesh import load


def surface_check():
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
    import orlan_hull
    shell=orlan_hull._loft()
    edges=Counter()
    for part in shell.values():
        for tri in part[:,:,:3].round(6):
            for i in range(3):
                edges[tuple(tri[i-1]),tuple(tri[i])]+=1
    assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items())
    print('PASS: closed Orlan shell, %d pairs of oppositely wound edges.'%(len(edges)//2))


def hits(t,p,axis,minimum,maximum):
    # Orthogonal projection onto a plane through p, with +X as its first axis.
    # Return the indices of all triangles intersecting a short test ray.
    x=t[:,:,0]-p[0]
    y=(t[:,:,1]-p[1])*axis[2]-(t[:,:,2]-p[2])*axis[1]
    z=(t[:,:,1]-p[1])*axis[1]+(t[:,:,2]-p[2])*axis[2]
    k=np.nonzero((x.min(1)<=1e-6)&(x.max(1)>=-1e-6)&(y.min(1)<=1e-6)&(y.max(1)>=-1e-6))[0]
    x,y,z=x[k],y[k],z[k]
    det=np.roll(x,-1,1)*np.roll(y,-2,1)-np.roll(y,-1,1)*np.roll(x,-2,1)
    area=det.sum(1)
    inside=(abs(area)>1e-9)&((det.min(1)>=-1e-8)|(det.max(1)<=1e-8))
    depth=np.sum(det[inside]*z[inside],axis=1)/area[inside]
    return k[inside][(depth>minimum)&(depth<maximum)]


def check(ship):
    assert 'Foredeck shelter' not in ship
    p,batches=ship['Foredeck cylinders']
    cyl=np.concatenate(list(batches.values()))[:,:,:3].reshape(-1,3)+p
    for side in (-1,1):
        half=cyl[cyl[:,0]*side>0]
        u,v,w=(half-[side*1.026,12.485,0]).T
        radius=np.hypot(u,v)
        ring=half[np.isclose(radius,.878,atol=.00002)]
        assert len(np.unique(ring[:,:2].round(4),axis=0))>=32 and np.ptp(ring[:,2])>7.
    print('PASS: two long round bow meshes with 32-sided rims and no legacy box.')
    test=[]
    names=[]
    for name,(p,batches) in ship.items():
        if name.startswith('Load ') or name.startswith('Plate collider '):continue
        for mat,mesh in batches.items():
            tri=mesh[:,:,:3].astype(float)
            if name.startswith(('F hatch ','G hatch ')):
                i=int(name.split()[-1])
                a=np.deg2rad(102 if name[0]=='F' else 90 if i%4<2 else -90)
                c,s=np.cos(a),np.sin(a)
                tri=tri@np.array([[c,s,0],[-s,c,0],[0,0,1]])
            tri+=p
            t=tri[(tri[:,:,2].max(1)>20)&(tri[:,:,2].min(1)<65)&(tri[:,:,1].max(1)>0)&(tri[:,:,1].min(1)<13)]
            if not len(t):continue
            test.append(t)
            names.extend([name+'/'+str(mat)]*len(t))
    test=np.concatenate(test)
    lo,hi=test.min(1),test.max(1)
    names=np.array(names)
    for code,count in [('G',20),('F',12)]:
        for i in range(count):
            key=code+' hatch '+str(i)
            lid,meshes=ship[key]
            closed=np.concatenate(list(meshes.values()))[:,:,:3]+lid
            if code=='G':
                p=ship['Load '+str(i)][0]
                delta=p-ship['Granit cell '+str(i)][0]
                assert delta[1]>7.9 and abs(delta[1]-delta[2])<1e-5 and abs(delta[0])<1e-6
                axis=delta/np.linalg.norm(delta)
                bottom,top,r=-11.2,2.1,.78
            else:
                p=ship['Fort drum '+str(i)][0]
                axis=np.array([0.,1.,0.])
                bottom,top,r=-2.05,1.,.51
            ext=np.array([p+bottom*axis,p+top*axis])
            selected=(lo<ext.max(0)+r+.01).all(1)&(hi>ext.min(0)-r-.01).all(1)
            t=test[selected]
            labels=names[selected]
            assert len(hits(closed,p,axis,-.1,1.))>0,key+' must close at the centre'
            across=np.array([0.,axis[2],-axis[1]])
            for angle in [None,*np.arange(0,2*np.pi,np.pi/4)]:
                q=p if angle is None else p+r*(np.array([np.cos(angle),0.,0.])+across*np.sin(angle))
                ids=hits(t,q,axis,bottom,top)
                assert not len(ids),(key,angle,np.unique(labels[ids]))
        print('PASS: %d closed %s lids and %d unobstructed samples with covers raised.'%(count,code,9*count))


if __name__=='__main__':
    surface_check()
    check(load('orlan','orlan')[0])
