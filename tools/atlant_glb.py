"""Export the Atlant artwork and embedded textures with Blender 4.3.

Run in a new background scene. From the project root:
python tools/atlant_twin.py
blender -b --factory-startup --python-exit-code 1 --python tools/atlant_glb.py -- preview
"""
from pathlib import Path
import gzip
import json
import math
import struct
import sys
import argparse
import bpy
import numpy as np

base = Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import atlant_twin as twin
assets = twin.ASSETS
output = Path.cwd() / 'Prj_1164_Atlant.glb'
scene = bpy.context.scene


def clear_scene():
    if not bpy.app.background:
        raise RuntimeError('Run the exporter with blender --background --factory-startup')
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


def panel(key, rgb, hull=False):
    color = tuple(c/3294.6 if c<=10 else ((c/255+.055)/1.055)**2.4 for c in rgb)+(1.,)
    m, tree, shader = material(f"Atlant {'hull' if hull else 'coating'} {key:02d}")
    m.diffuse_color = color
    shader.inputs['Base Color'].default_value=color
    shader.inputs['Roughness'].default_value=.45 if key==8 else .71
    shader.inputs['Specular IOR Level'].default_value=.36
    m.use_backface_culling=True
    if hull:
        name='atlant-hull'
    elif key in (23,24):
        name='fracture'
    elif key==16:
        name='atlant-walk'
    elif key in (3,21):
        name='deck'
    elif key<=7 or key in (12,13,22):
        name='plating'
    else:
        name=None
    if name:
        image=channel(tree,'TexImage')
        image.image=bpy.data.images.load(str(assets/(name+'.png')),check_existing=True)
        tint=channel(tree,'Mix')
        tint.data_type='RGBA'
        tint.blend_type='MULTIPLY'
        tint.inputs[0].default_value=1.
        tint.inputs[6].default_value=color
        tree.links.new(image.outputs['Color'],tint.inputs[7])
        tree.links.new(tint.outputs[2],shader.inputs['Base Color'])
    return m


def add_part(name, pivot, batches):
    # Keep one transform and one mesh for every game piece, including hull
    # panels with separately painted plating, walking surface and tear caps.
    mesh = bpy.data.meshes.new(name)
    rows = np.concatenate([faces for _, faces in batches])[:, [0,2,1], :].reshape(-1,8)
    count = len(rows)
    if name in twin.NODES:
        # Match the donor exporter exactly, retaining all split normal corners.
        unique, indices = rows, np.arange(count).reshape(-1,3)
    else:
        # Share only identical positions with the same UV and shading normal.
        # Adjacent damage sections, hard creases and UV seams remain independent.
        unique, indices = np.unique(rows, axis=0, return_inverse=True)
        indices = indices.reshape(-1,3)
        # Distinct overlapping faces must not be deleted by Blender's validator.
        faces = np.sort(indices,axis=1)
        _, first = np.unique(faces,axis=0,return_index=True)
        separate = np.ones(len(faces),bool)
        separate[first] = False
        separate |= np.any(np.diff(faces,axis=1) == 0,axis=1)
        if separate.any():
            extra = rows.reshape(-1,3,8)[separate].reshape(-1,8)
            indices[separate] = len(unique) + np.arange(len(extra)).reshape(-1,3)
            unique = np.vstack((unique,extra))
    mesh.vertices.add(len(unique))
    mesh.vertices.foreach_set('co', unique[:, [0,2,1]].astype('f').ravel())
    mesh.loops.add(count)
    mesh.loops.foreach_set('vertex_index', indices.astype(np.int32).ravel())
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
    assert not mesh.validate(), name
    assert len(mesh.polygons) == count//3, name
    mesh.uv_layers.new().data.foreach_set('uv', rows[:,6:8].astype('f').ravel())
    mesh.polygons.foreach_set('use_smooth', np.ones(count//3,bool))
    mesh.normals_split_custom_set_from_vertices(unique[:, [3,5,4]].tolist())
    obj = bpy.data.objects.new(name,mesh)
    obj.location = pivot[0],pivot[2],pivot[1]
    scene.collection.objects.link(obj)
    return obj


def map_uv(key, positions, normals, pivot, hull=False):
    if hull:
        u=(positions[:,:,2]+94)/188
        v=(positions[:,:,1]+10)/24
    elif key in (23,24):
        u=positions[:,:,(2 if key==24 else 0)]/7+pivot[2]*.071
        v=positions[:,:,1]/8+pivot[2]*.071*.63
    else:
        x,y,z = np.moveaxis(positions/9,2,0)
        nx,ny,nz = np.moveaxis(np.abs(normals[:,0]),1,0)[:,:,None]
        above=(ny>=nx)&(ny>=nz)
        u=np.where(above | (nx>=nz),z,x)
        v=np.where(above,x,y)
    return np.stack((u,v),axis=2)


def display_material():
    surface, tree, shader = material('Atlant twin paint')
    surface.diffuse_color = shader.inputs['Base Color'].default_value = (1.,1.,1.,1.)
    surface.use_backface_culling = True
    shader.inputs['Roughness'].default_value = .64
    shader.inputs['Specular IOR Level'].default_value = .34
    image = channel(tree,'TexImage')
    image.image = bpy.data.images.load(str(assets/twin.TEXTURE),check_existing=True)
    tree.links.new(image.outputs['Color'],shader.inputs['Base Color'])
    return surface


def read_ship(path):
    parts={}
    overlay = twin.read_art(path.with_name(twin.OVERLAY))
    paint = display_material()
    with gzip.open(path,'rb') as f:
        def integer():
            return struct.unpack('<i',f.read(4))[0]
        if f.read(4) != b'CWN2':
            raise ValueError(f'Unsupported mesh format in {path}')
        colors=[f.read(3) for _ in range(integer())]
        mats=[panel(i,rgb) for i,rgb in enumerate(colors)]
        skin={i:panel(i,colors[i],True) for i in (0,5,6)}
        for _ in range(integer()):
            name=f.read(integer()).decode('utf-8')
            pivot=np.frombuffer(f.read(12),'<f4')
            batches=[]
            for _ in range(integer()):
                key=integer()
                count=integer()
                stride=6 if f.read(1)[0] else 4
                data=np.frombuffer(f.read(12*count*stride),'<f4').reshape(count,stride,3)
                if name in overlay or name.startswith('Plate collider ') or not count:
                    continue
                vertices=data[:,1:4]
                normals=data[:,[0,4,5]] if stride==6 else data[:,[0,0,0]]
                hull=name.startswith('Hull ') and key in skin
                uvs=map_uv(key,vertices+pivot,normals,pivot,hull)
                faces=np.concatenate((vertices,normals,uvs),axis=2)
                batches.append((skin[key] if hull else mats[key],faces))
            if name in overlay:
                pivot, faces = overlay[name]
                batches = [(paint,faces)]
            if batches:
                parts[name]=add_part(name,pivot,batches)
        assert f.read(1)==b''
    assert len(parts)==166 and set(overlay)<=parts.keys()
    return parts


def hierarchy(parts):
    root=bpy.data.objects.new('Prj. 1164 Atlant',None)
    scene.collection.objects.link(root)
    parents={twin.COVER:twin.BASE}
    for i in range(7):
        parents[f'Gun elevation {i}']=f'Gun mount {i}'
    for i in range(16):
        for label in ('Load','B hatch','B rear'):
            parents[f'{label} {i}']=f'Bazalt tube {i}'
    for i in range(8):
        parents[f'F hatch {i}']=f'Fort drum {i}'
    for side in ('port','starboard'):
        parents[f'Pop elevation {side}']=f'Pop Group {side}'
        parents[f'Pop Group {side}']=f'Pop base {side}'
    for i in range(2):
        for label in ('Osa lid A','Osa lid B','Osa lift'):
            parents[f'{label} {i}']=f'Osa rim {i}'
        parents[f'Osa cradle {i}']=f'Osa lift {i}'
    # Record the absolute coordinates before assigning parents.
    locations = {obj:obj.location.copy() for obj in parts.values()}
    for key, obj in parts.items():
        parent = parts.get(parents.get(key),root)
        obj.parent = parent
        if parent != root:
            obj.location = locations[obj] - locations[parent]
    for i in range(3,7):
        parts[f'Gun mount {i}'].rotation_euler.z=math.radians(90 if i%2 else -90)
    bpy.context.view_layer.update()


def export_ship(parts):
    if output.suffix.lower() != '.glb':
        raise ValueError('Export needs a .glb TARGET')
    result = bpy.ops.export_scene.gltf(
        filepath=str(output), export_format='GLB', export_yup=True, export_animations=False,
        export_normals=True, export_texcoords=True, export_materials='EXPORT',
        export_lights=False, export_cameras=False, export_apply=False,
        export_image_format='AUTO', export_unused_images=False, export_unused_textures=False)
    assert 'FINISHED' in result
    # Verify a portable file, including the node pivots and
    # multiple material slots. Fail immediately if Blender dropped any pieces.
    with output.open('rb') as stream:
        magic,version,size,chunk_length,chunk_type = struct.unpack('<4sIII4s', stream.read(20))
        assert magic == b'glTF' and version == 2 and size == output.stat().st_size
        assert chunk_type == b'JSON'
        document = json.loads(stream.read(chunk_length))
        length,kind = struct.unpack('<I4s',stream.read(8))
        data = stream.read(length)
        assert kind==b'BIN\0' and len(data)==length and not stream.read(1)
    assert not document.get('cameras') and 'KHR_lights_punctual' not in document.get('extensions', {})
    assert all('bufferView' in img for img in document['images'])
    assert all('uri' not in buf for buf in document['buffers'])
    assert {img['name'] for img in document['images']} == {'plating','deck','fracture','atlant-hull','atlant-walk','sarych-7'}
    for exported in document['materials']:
        pbr = exported['pbrMetallicRoughness']
        expected = bpy.data.materials[exported['name']].diffuse_color
        assert np.allclose(pbr.get('baseColorFactor',(1,1,1,1)),expected,atol=.00002), exported
    nodes = {n['name']:n for n in document['nodes'] if 'mesh' in n}
    assert set(nodes) == set(parts), (set(nodes)-set(parts),set(parts)-set(nodes))
    for name,obj in parts.items():
        node = nodes[name]
        x,y,z = obj.location
        assert np.allclose(node.get('translation',(0,0,0)),(x,z,-y),atol=.00002), name
        primitives = document['meshes'][node['mesh']]['primitives']
        assert len(primitives) == len(obj.data.materials), name
        assert sum(document['accessors'][p['indices']]['count'] for p in primitives) == 3*len(obj.data.polygons), name
        assert all('TEXCOORD_0' in p['attributes'] and 'NORMAL' in p['attributes'] for p in primitives)
    verify_display(document,data,nodes)
    triangles=sum(len(o.data.polygons) for o in parts.values())
    print(f"Verified standalone {output.name} with {len(nodes)} meshes, {triangles} triangles and {len(document['images'])} embedded textures.")


def verify_display(doc, data, nodes):
    # The exporter may join identical corners into indexed vertices. Expand
    # their indices to verify the geometry back against the rendered TC01 data.
    def array(i,n):
        acc = doc['accessors'][i]
        buf = doc['bufferViews'][acc['bufferView']]
        t = {5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[acc['componentType']]
        size = np.dtype(t).itemsize
        return np.ndarray((acc['count'],n),dtype=t,buffer=data,
                          offset=buf.get('byteOffset',0)+acc.get('byteOffset',0),
                          strides=(buf.get('byteStride',size*n),size))
    overlay = twin.read_art(assets/twin.OVERLAY)
    for name,parent in [(twin.COVER,twin.BASE),(twin.DISPLAY,twin.COVER)]:
        assert name in [doc['nodes'][i]['name'] for i in nodes[parent]['children']]
    for name,(_,faces) in overlay.items():
        prim, = doc['meshes'][nodes[name]['mesh']]['primitives']
        mat = doc['materials'][prim['material']]
        assert mat['name']=='Atlant twin paint'
        pbr = mat['pbrMetallicRoughness']
        tex = doc['textures'][pbr['baseColorTexture']['index']]
        assert doc['images'][tex['source']]['name']=='sarych-7'
        assert np.isclose(pbr['roughnessFactor'],.64)
        ix = array(prim['indices'],1).ravel()
        attrs = prim['attributes']
        pos = array(attrs['POSITION'],3)[ix]
        norm = array(attrs['NORMAL'],3)[ix]
        uv = array(attrs['TEXCOORD_0'],2)[ix]
        ref = faces[:,[0,2,1],:].reshape(-1,8)
        np.testing.assert_allclose(pos,ref[:,:3]*[1,1,-1],atol=.00001)
        # Blender quantizes custom split normals on the narrow pedestal bevel.
        # Check unit length and angular agreement in three dimensions.
        np.testing.assert_allclose(np.linalg.norm(norm,axis=1),1.,atol=.00001)
        assert np.min(np.sum(norm*ref[:,3:6]*[1,1,-1],axis=1)) > .99990, name
        np.testing.assert_allclose(uv,ref[:,6:]*[1,-1]+[0,1],atol=.00001)
    print('PASS: GLB replacement positions, normals, UVs, PBR texture and hierarchy.')


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,nargs='?',default=Path.cwd())
    parser.add_argument('--assets',type=Path,default=assets)
    args = parser.parse_args(args)
    assets = args.assets.resolve()
    output = args.folder.resolve() / output.name
    output.parent.mkdir(exist_ok=True,parents=True)
    clear_scene()
    parts=read_ship(assets/'atlant.mesh.gz')
    hierarchy(parts)
    export_ship(parts)
