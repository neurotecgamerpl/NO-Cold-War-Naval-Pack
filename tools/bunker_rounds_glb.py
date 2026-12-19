"""Generate three self-contained GLBs from the CG-52 TC01 props.
Usage: blender -b -t 2 -P tools/bunker_rounds_glb.py -- destination
"""
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tico_glb as io


def export(directory):
    directory.mkdir(exist_ok=True, parents=True)
    for source, output in [('tomahawk-b', 'RGM-109B'), ('tomahawk-c', 'RGM-109C'),
                           ('standard-vls', 'RIM-66H_VLS')]:
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)
        parts, masks = io.read_ship(io.assets / (source + '.mesh.gz'))
        io.output = directory / (output + '.glb')
        io.export_ship(parts, masks)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    export(Path(args[0]).resolve() if args else Path.cwd())
