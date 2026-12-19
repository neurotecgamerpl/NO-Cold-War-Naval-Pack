"""Build the CG-47 entirely from procedural geometry. No external models or images."""
import gzip
import struct
import numpy as np
from tico_hull import split_hull, STERN, side_x
from tico_textures import ASSETS, CUTOUT, texture_set
from tico_draw import Draw


class Model:
    def __init__(self):
        self.items = {}

    def add(self, name, pivot, material, triangles):
        if not len(triangles):
            return
        assert triangles.shape[1:] == (3, 8) and np.isfinite(triangles).all()
        anchor, surfaces = self.items.setdefault(name, (np.array(pivot), {}))
        assert np.allclose(anchor, pivot)
        local = triangles.copy()
        local[:, :, :3] -= anchor
        surfaces.setdefault(material, []).append(local.astype('<f4'))

    def write(self, name, prefix="tico"):
        def number(value):
            stream.write(struct.pack('<i', value))

        def string(value):
            data = value.encode("utf-8")
            number(len(data))
            stream.write(data)

        materials = sorted({m for _, surfaces in self.items.values() for m in surfaces})
        with gzip.GzipFile(ASSETS/(name+'.mesh.gz'), 'wb', mtime=0) as stream:
            stream.write(b'TC01')
            number(len(materials))
            for key in materials:
                number(key)
                texture = {100: "fracture.png", 101: ""}.get(key, f"{prefix}-{key}.png")
                assert not texture or (ASSETS/texture).is_file()
                string(texture)
                stream.write(bytes([key in CUTOUT]))
            number(len(self.items))
            for label, (pivot, surfaces) in self.items.items():
                string(label)
                stream.write(pivot.astype('<f4').tobytes())
                number(len(surfaces))
                for material, batches in surfaces.items():
                    number(material)
                    number(sum(len(b) for b in batches))
                    for batch in batches:
                        stream.write(batch.tobytes())
        print(name, len(self.items), "nodes", len(materials), "materials")


def marks(add):
    # Project the markings over the flared shell, using strips for curvature.
    def patch(name,mat,p,normal,cols,rows,fn):
        faces=[]
        for i in range(cols):
            for j in range(rows):
                vertices=[]
                for du,dv in ((0,0),(1,0),(1,1),(0,1)):
                    u,v=(i+du)/cols,(j+dv)/rows
                    vertices.append([*fn(u,v),*normal,u,v])
                for a,b,c in ((0,1,2),(0,2,3)):
                    triplet=np.asarray([vertices[a],vertices[b],vertices[c]])
                    n=np.cross(triplet[1,:3]-triplet[0,:3],triplet[2,:3]-triplet[0,:3])
                    if np.dot(n,normal)<0:
                        triplet=triplet[[0,2,1]]
                        n=-n
                    triplet[:,3:6]=n/np.linalg.norm(n)
                    faces.append(triplet)
        add(name,p,mat,np.array(faces))
    for label,z,y,w,h in [('Bow',72.48,6.42,8.0,3.15),('Aft',-83.23,3.13,2.38,.98)]:
        for sign,side in [(-1,'port'),(1,'starboard')]:
            def pos(u,v):
                yy,zz=y+(v-.5)*h,z+sign*(u-.5)*w
                return sign*(side_x(zz,yy)+.037),yy,zz
            patch(label+' '+side+' 47',20,pos(.5,.5),(sign,0,0),16,5,pos)
    patch('Transom name',102,(0,3.43,STERN-.026),(0,0,-1),1,1,
          lambda u,v:((u-.5)*8.6,3.1+v*.78,STERN-.026))


def build():
    import tico_deck, tico_towers, tico_spars, tico_fittings, tico_props
    from tico_textures import palette_map
    g=Draw()
    ship=Model()
    split_hull(ship.add)
    marks(ship.add)
    for module in (tico_deck,tico_towers,tico_spars,tico_fittings,tico_props):
        module.build(g)
    g.flush(ship.add)
    texture_set(g.palette)
    for title,key in [('Standard',46),('Harpoon',47)]:
        prop=Model()
        shape=Draw()
        shape.group(title,(0,0,0))
        tico_props.display(shape,title)
        shape.flush(prop.add,key)
        palette_map(shape.palette,key)
        prop.write(title.lower())
    ship.write("tico")


if __name__ == '__main__':
    build()
