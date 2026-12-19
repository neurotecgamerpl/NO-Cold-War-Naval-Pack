"""Export the standalone textured CG-52. Run with Blender 4.3 from the output directory."""
from pathlib import Path
import sys
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import tico_glb as io

io.output=Path.cwd()/'USS_Bunker_Hill_CG-52.glb'
parts,cutouts=io.read_ship(io.assets/'bunker.mesh.gz')
io.hierarchy(parts)
root=parts['Air search'].parent
root.name='USS Bunker Hill CG-52'
for i in range(122):
    lid=parts[f'VLS lid {i}']
    bank=parts[f'VLS bank {i//61}']
    lid.parent=bank
    lid.location-=bank.location
bpy.context.view_layer.update()
io.export_ship(parts,cutouts)
