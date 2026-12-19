"""Export only the three visible foredeck art nodes for convenient viewing.

Run in the source directory with Blender 4.3.
blender -b --factory-startup --python-exit-code 1 --python tools/portrait_glb.py -- preview
"""
from pathlib import Path
import sys
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import tico_glb as io

args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
folder=Path(args[0] if args else '.').resolve()
folder.mkdir(exist_ok=True,parents=True)
parts,_=io.read_ship(io.assets/'sarych.mesh.gz')
keys=('AK-130 foundation 0','Gun mount 0','Gun elevation 0')
for name in list(parts):
    if name not in keys:
        bpy.data.objects.remove(parts.pop(name),do_unlink=True)
platform,hood,display=(parts[k] for k in keys)
display.location-=hood.location
hood.location-=platform.location
platform.location=(0,0,0)
display.parent=hood
hood.parent=platform
bpy.context.view_layer.update()
assert np.isclose(display.location.z,1.63)
io.output=folder/'AK130_CWNP_1.4.3.glb'
io.export_ship(parts,set())
