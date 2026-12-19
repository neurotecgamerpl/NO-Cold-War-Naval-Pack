"""Standalone, textured glTF exports from the actual embedded CWNP assets."""
from pathlib import Path
import sys
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import tico_glb as io


def export(name, title, filename):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    parts, cutouts = io.read_ship(io.assets/(name+'.mesh.gz'))
    root=bpy.data.objects.new(title,None)
    bpy.context.scene.collection.objects.link(root)
    parents = {f'Gun elevation {i}':f'Gun mount {i}' for i in range(10)}
    for side in ['port','starboard']:
        parents['Pop elevation '+side]='Pop Group '+side
        parents['Pop Group '+side]='Pop base '+side
    for i in range(2):
        for part in ('lid A','lid B','lift'):
            parents[f'Osa {part} {i}']=f'Osa rim {i}'
        parents[f'Osa cradle {i}']=f'Osa lift {i}'
    for i in range(20):
        parents[f'G hatch {i}']=parents[f'Load {i}']=f'Granit cell {i}'
    for i in range(12):
        parents[f'F hatch {i}']=f'Fort drum {i}'
    pivots={obj:obj.location.copy() for obj in parts.values()}
    for key,obj in parts.items():
        parent=parts[parents[key]] if key in parents else root
        obj.parent=parent
        if parent!=root:
            obj.location=pivots[obj]-pivots[parent]
    bpy.context.view_layer.update()
    io.output=Path.cwd()/filename
    io.export_ship(parts,cutouts)


if __name__=='__main__':
    export('granit','P-700 Granit','P-700_Granit_1.2.0.glb')
    export('orlan','Prj. 1144 Orlan','Prj_1144_Orlan_1.2.1.glb')
