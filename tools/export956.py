"""Export the two original TC01 game models as textured GLBs.

blender -b --factory-startup --python-exit-code 1 --python tools/export956.py -- path/to/output [sarych|moskit]
For the two optional CWSP models, set CWSP_BUK_ASSET to the path of
buk-shapes.bin.gz from the CWSP 1.4.0 sources before exporting the ship.
"""
from pathlib import Path
import gzip
import math
import os
import struct
import sys
import tempfile
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tico_glb as io


def display_art(path):
    """Read only the CWSP LOD0 round and load the referenced paint maps."""
    with gzip.open(path, 'rb') as f, tempfile.TemporaryDirectory() as tmp:
        def read(fmt):
            st = struct.Struct('<' + fmt)
            return st.unpack(f.read(st.size))

        def label():
            return f.read(read('B')[0]).decode('ascii')

        if read('III') != (0x4D353753, 4, 6):
            raise ValueError('Expected the CWSP 1.4.0 Buk artwork')
        f.read(4*12)
        paint = []
        for _ in range(read('B')[0]):
            name = label()
            gloss, size = read('fi')
            paint.append((name, gloss, f.read(size)))
        for _ in range(6):
            key = label()
            pivot = read('3f')
            batches = []
            for _ in range(read('i')[0]):
                index, nv, ni = read('iii')
                if key != 'Buk_Round':
                    f.read(nv*32 + ni*4)
                    continue
                vertices = np.frombuffer(f.read(nv*32), '<f4').reshape(nv,8)
                indices = np.frombuffer(f.read(ni*4), '<i4').reshape(-1,3)
                name, gloss, content = paint[index]
                filename = Path(tmp)/('CWSP-%d'%index + ('.png' if content[:4]==b'\x89PNG' else '.jpg'))
                filename.write_bytes(content)
                material = io.panel(filename, False)
                material.name = 'CWSP ' + name
                material.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = 1.-gloss
                for node in material.node_tree.nodes:
                    if node.type == 'TEX_IMAGE': node.image.pack()
                batches.append((material, vertices[indices]))
            if batches:
                assert pivot == (0.,0.,0.)
                return io.add_part('9M38 display 0', pivot, batches)
    raise ValueError('No Buk_Round in '+str(path))


def attach_displays(parts, path):
    first = display_art(path)
    second = first.copy()
    bpy.context.scene.collection.objects.link(second)
    second.name = '9M38 display 1'
    for i, piece in enumerate((first, second)):
        piece.parent = parts[f'Uragan arm {i}']
        # Blender Y points to the bow, Z is vertical. Both displays hang
        # below their arm and face away from the ship centre.
        piece.location = (0., .35 if i==0 else -.35, -.77)
        piece.rotation_euler[2] = math.pi*i
        parts[piece.name] = piece
    bpy.context.view_layer.update()


def hierarchy(source):
    parents = {}
    if source == "sarych":
        for i in range(6):
            parents[f'Gun elevation {i}'] = f'Gun mount {i}'
            foundation = 'AK-130' if i < 2 else 'AK-630'
            parents[f'Gun mount {i}'] = f'{foundation} foundation {i}'
        for i in range(2):
            parents[f'Uragan arm {i}'] = f'Uragan mount {i}'
            parents[f'Uragan mount {i}'] = f'Uragan base {i}'
            for side in range(2):
                parents[f'Uragan door {i} {side}'] = f'Uragan mount {i}'
        for i in range(8):
            parents[f'M hatch {i}'] = f'Moskit tube {i}'
            parents[f'Moskit tube {i}'] = 'Sarych bank ' + ('port' if i < 4 else 'starboard')
        parents['Main array'] = 'Sarych structure Foremast'
        for i in range(3):
            parents[f'Navigation array {i}'] = 'Sarych structure Foremast'
        for i, support in enumerate(('Foremast', 'Gallery port', 'Hangar',
                                     'Foremast', 'Gallery starboard', 'Hangar')):
            parents[f'Sarych eye {i}'] = 'Sarych structure ' + support
    elif source == 'moskit':
        parents['Moskit fins'] = 'Moskit'
    return parents


def export(source, title, filename, destination):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    parts, cutouts = io.read_ship(io.assets/(source + '.mesh.gz'))
    root = bpy.data.objects.new(title, None)
    bpy.context.scene.collection.objects.link(root)
    parents = hierarchy(source)
    missing = (set(parents) | set(parents.values())) - set(parts)
    assert not missing, 'Missing game nodes: ' + str(missing)
    pivots = {obj:obj.location.copy() for obj in parts.values()}
    for key, obj in parts.items():
        parent = parts[parents[key]] if key in parents else root
        obj.parent = parent
        if parent != root:
            obj.location = pivots[obj] - pivots[parent]
    bpy.context.view_layer.update()
    for obj, loc in pivots.items():
        assert (obj.matrix_world.translation - loc).length < .00004
    if source=='sarych' and os.getenv('CWSP_BUK_ASSET'):
        attach_displays(parts, os.environ['CWSP_BUK_ASSET'])
    out = Path(destination).resolve()
    out.mkdir(exist_ok=True, parents=True)
    io.output = out/filename
    io.export_ship(parts, cutouts)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    destination = args[0] if args else '.'
    targets = args[1:] or ['moskit', 'sarych']
    names = {
        'moskit': ('P-270 Moskit', 'P-270_Moskit.glb'),
        'sarych': ('Prj. 956 Sarych', 'Prj_956_Sarych.glb'),
    }
    for source in targets:
        export(source, *names[source], destination)
