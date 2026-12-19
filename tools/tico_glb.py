"""Export the finished CG-47 TC01 game mesh with Blender 4.3."""
from pathlib import Path
import gzip
import json
import struct

import bpy
import numpy as np

base = Path(__file__).resolve().parent
assets = base.parent / 'assets'
output = Path.cwd() / 'USS_Ticonderoga_CG-47_1.1.4.glb'
scene = bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)


def channel(tree, kind, **settings):
    node = tree.nodes.new("ShaderNode"+kind)
    for key, value in settings.items():
        socket = node.inputs[key.replace("_", " ")]
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, socket)
        else:
            socket.default_value = value
    return node


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes.get('Principled BSDF')


def panel(path, alpha):
    m, tree, shader = material(path.stem)
    diff = channel(tree, 'TexImage')
    diff.image = bpy.data.images.load(str(path), check_existing=True)
    tree.links.new(diff.outputs['Color'], shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value = .64
    shader.inputs['Specular IOR Level'].default_value = .34
    m.use_backface_culling = not alpha
    if alpha:
        cut = channel(tree,'Math')
        cut.operation = 'GREATER_THAN'
        tree.links.new(diff.outputs['Alpha'],cut.inputs[0])
        cut.inputs[1].default_value = .32
        tree.links.new(cut.outputs[0], shader.inputs['Alpha'])
    return m


def add_part(name, pivot, batches):
    # Keep one transform and one mesh for every game piece, including hull
    # panels with separately painted plating, walking surface and tear caps.
    mesh = bpy.data.meshes.new(name)
    rows = np.concatenate([faces for _, faces in batches])[:, [0,2,1], :].reshape(-1,8)
    count = len(rows)
    mesh.vertices.add(count)
    mesh.vertices.foreach_set('co', rows[:, [0,2,1]].astype('f').ravel())
    mesh.loops.add(count)
    mesh.loops.foreach_set('vertex_index', np.arange(count, dtype=np.int32))
    mesh.polygons.add(count//3)
    mesh.polygons.foreach_set('loop_start', np.arange(0,count,3,dtype=np.int32))
    material_indices = np.empty(count//3, np.int32)
    cursor = 0
    for index, (paint, faces) in enumerate(batches):
        mesh.materials.append(paint)
        material_indices[cursor:cursor+len(faces)] = index
        cursor += len(faces)
    mesh.polygons.foreach_set('material_index', material_indices)
    mesh.update()
    mesh.uv_layers.new().data.foreach_set('uv', rows[:,6:8].astype('f').ravel())
    mesh.polygons.foreach_set('use_smooth', np.ones(count//3,bool))
    mesh.normals_split_custom_set_from_vertices(rows[:, [3,5,4]].tolist())
    obj = bpy.data.objects.new(name,mesh)
    obj.location = pivot[0],pivot[2],pivot[1]
    scene.collection.objects.link(obj)
    return obj


def read_ship(path):
    parts = {}
    cutouts = set()
    with gzip.open(path, 'rb') as f:
        def integer():
            return struct.unpack('<i', f.read(4))[0]

        def string():
            return f.read(integer()).decode('utf-8')

        assert f.read(4) == b'TC01'
        mats = {}
        for _ in range(integer()):
            key = integer()
            image_name = string()
            cutout = bool(f.read(1)[0])
            if key == 101:
                continue
            mats[key] = panel(assets/image_name, cutout)
            if cutout:
                cutouts.add(mats[key].name)
        for _ in range(integer()):
            name = string()
            pivot = struct.unpack('<fff', f.read(12))
            batches = []
            for _ in range(integer()):
                key = integer()
                count = integer()
                rows = np.frombuffer(f.read(count*96), '<f4').reshape(count,3,8)
                if key != 101 and count and not name.startswith('Plate collider '):
                    batches.append((mats[key],rows))
            if batches:
                parts[name] = add_part(name,pivot,batches)
        assert f.read(1) == b''
    return parts, cutouts


def hierarchy(parts):
    root = bpy.data.objects.new('USS Ticonderoga CG-47',None)
    scene.collection.objects.link(root)
    parents = {}
    for i in range(4):
        parents[f'Gun elevation {i}'] = f'Gun mount {i}'
        parents[f'Dish {i}'] = f'Dish base {i}'
    for i in range(2):
        parents[f'Rail pair {i}'] = f'Rail pedestal {i}'
        for j in range(2):
            parents[f'Standard display {i} {j}'] = f'Rail pair {i}'
    # TC01 pivot offsets are absolute, so save them before reparenting.
    locations = {obj:obj.location.copy() for obj in parts.values()}
    for key, obj in parts.items():
        parent = parts.get(parents.get(key),root)
        obj.parent = parent
        if parent != root:
            obj.location = locations[obj] - locations[parent]
    bpy.context.view_layer.update()


def export_ship(parts,cutouts):
    if output.suffix.lower() != '.glb':
        raise ValueError('Export needs a .glb TARGET')
    result = bpy.ops.export_scene.gltf(
        filepath=str(output), export_format='GLB', export_yup=True, export_animations=False,
        export_normals=True, export_texcoords=True, export_materials='EXPORT',
        export_lights=False, export_cameras=False, export_apply=False,
        export_image_format='AUTO', export_unused_images=False, export_unused_textures=False)
    assert 'FINISHED' in result
    # Verify a portable file, including the cutout letters, node pivots and
    # multiple material slots. Fail immediately if Blender dropped any pieces.
    with output.open('rb') as stream:
        magic,version,size,chunk_length,chunk_type = struct.unpack('<4sIII4s', stream.read(20))
        assert magic == b'glTF' and version == 2 and size == output.stat().st_size
        assert chunk_type == b'JSON'
        document = json.loads(stream.read(chunk_length))
    assert not document.get('cameras') and 'KHR_lights_punctual' not in document.get('extensions', {})
    assert all('bufferView' in img for img in document['images'])
    assert all('uri' not in buf for buf in document['buffers'])
    nodes = {n['name']:n for n in document['nodes'] if 'mesh' in n}
    assert set(nodes) == set(parts), (set(nodes)-set(parts),set(parts)-set(nodes))
    for name,obj in parts.items():
        node = nodes[name]
        x,y,z = obj.location
        assert np.allclose(node.get('translation',(0,0,0)),(x,z,-y),atol=.00002), name
        primitives = document['meshes'][node['mesh']]['primitives']
        assert len(primitives) == len(obj.data.materials), name
        assert all('TEXCOORD_0' in p['attributes'] and 'NORMAL' in p['attributes'] for p in primitives)
    masks = {m['name'] for m in document['materials'] if m.get('alphaMode') == 'MASK'}
    assert cutouts <= masks, (cutouts,masks)
    print(f"Verified standalone {output.name}: {len(nodes)} meshes, {len(masks)} cutout materials.")


if __name__ == '__main__':
    parts, cutouts = read_ship(assets/'tico.mesh.gz')
    hierarchy(parts)
    export_ship(parts,cutouts)
