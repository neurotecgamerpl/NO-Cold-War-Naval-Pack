"""Render three registered profiles from the OBJ archive and two TC01 releases.

blender -b --factory-startup --python-exit-code 1 --python tools/twin_comparison.py \
    -- Sarych.zip ../1.4.2/assets assets AK130_porownanie.png [font.ttf]

The reference ZIP stays external to the pack. SIZE (percentage) and SAMPLES
override the render settings. Only the single PNG is written.
"""
from pathlib import Path
import io
import os
import sys
import tempfile
import zipfile

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tico_glb as art


scene = bpy.context.scene
step = 5.34
centering = 1.64


def place(name, data, location):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    return obj


def archive_model(path, folder):
    """Load the original three OBJ objects, preserving the atlas UV seams."""
    wanted = ('_ak130_45', '_ak130_guns_46', '_ak130_barrels_47')
    coords, uv, faces = [None], [None], []
    active = False
    texture = folder / 'modular_parts.jpg'
    with zipfile.ZipFile(path) as archive:
        texture.write_bytes(archive.read('textures/' + texture.name))
        for line in io.TextIOWrapper(archive.open('Sarych.obj'), encoding='utf8'):
            if line.startswith('o '):
                active = line.rstrip().endswith(wanted)
            elif line.startswith('v '):
                x, y, z = map(float, line.split()[1:4])
                coords.append((-69*x, 69*(z-.71355), 69*(y-.142)))
            elif line.startswith('vt '):
                uv.append(tuple(map(float, line.split()[1:3])))
            elif active and line.startswith('f '):
                faces.append([tuple(map(int, key.split('/')[:2])) for key in line.split()[1:]])
    indices = sorted({v for face in faces for v, _ in face})
    remap = {v: i for i,v in enumerate(indices)}
    mesh = bpy.data.meshes.new('Reference')
    mesh.from_pydata([coords[v] for v in indices], [], [[remap[v] for v,_ in f] for f in faces])
    mesh.update()
    texcoords = np.array([uv[t] for f in faces for _,t in f], dtype='f')
    mesh.uv_layers.new().data.foreach_set('uv', texcoords.ravel())
    mesh.materials.append(art.panel(texture, False))
    place('OBJ', mesh, (-13, 0, step-centering))


def release(assets, row):
    """Use the game pieces at their authored rest pose, without the hull."""
    art.assets = assets
    parts, _ = art.read_ship(assets / 'sarych.mesh.gz')
    pivot = parts['Gun mount 0'].location.copy()
    offset = Vector((-13*row, 0, row*step-centering)) - pivot
    for name, obj in parts.items():
        if name in ('Gun mount 0', 'Gun elevation 0'):
            obj.location += offset
        else:
            bpy.data.objects.remove(obj, do_unlink=True)


def ink(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    node = tree.nodes.new('ShaderNodeEmission')
    node.inputs['Color'].default_value = (*color, 1)
    tree.links.new(node.outputs[0], tree.nodes.get('Material Output').inputs[0])
    return mat


def graphic(obj, mat):
    obj.data.materials.append(mat)
    obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False
    obj.visible_transmission = obj.visible_volume_scatter = False


def rect(left, right, center, height, mat, depth=-23):
    mesh = bpy.data.meshes.new('Panel')
    a, b = center-height*.5, center+height*.5
    mesh.from_pydata([(0,left,a),(0,right,a),(0,right,b),(0,left,b)], [], [(0,1,2,3)])
    graphic(place('Panel', mesh, (depth, 0, 0)), mat)


def layout(font):
    camera = place('Profile', bpy.data.cameras.new('Profile'), (48,.37,0))
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 17.8
    camera.rotation_euler = Vector((-1,0,0)).to_track_quat('-Z','Y').to_euler()
    scene.camera = camera

    background = ink('Navy', (.011,.023,.042))
    line = ink('Divider', (.073,.116,.159))
    accent = ink('Highlight', (.088,.641,.78))
    white = ink('Paper', (.85,.91,1.))
    slate = ink('Slate', (.18,.274,.368))
    # A gentle studio gradient behind all three profiles, with no cast shadows.
    tree = background.node_tree
    coord = tree.nodes.new('ShaderNodeTexCoord')
    fade = tree.nodes.new('ShaderNodeVectorMath')
    fade.operation = 'DISTANCE'
    tree.links.new(coord.outputs['Generated'], fade.inputs[0])
    fade.inputs[1].default_value = (.5,.61,.58)
    gradient = tree.nodes.new('ShaderNodeValToRGB')
    gradient.color_ramp.elements[0].color = (.022,.043,.071,1)
    gradient.color_ramp.elements[1].color = (.004,.009,.017,1)
    gradient.color_ramp.elements[1].position = .77
    tree.links.new(fade.outputs['Value'], gradient.inputs['Fac'])
    tree.links.new(gradient.outputs[0], tree.nodes.get('Emission').inputs['Color'])
    rect(-10, 10, 0, 20, background, depth=-26)
    for row in (-.5,.5):
        rect(-7.74, 8.48, row*step, .015, line)
    for row, title in ((1,'Model z pliku OBJ'),(0,'CWNP 1.4.2'),(-1,'CWNP 1.4.3')):
        z = row*step
        data = bpy.data.curves.new(title, 'FONT')
        data.body = title
        data.align_y = 'CENTER'
        data.size = .562
        if font:
            data.font = font
        label = place(title, data, (22,-7.76,z))
        label.rotation_euler = camera.rotation_euler
        graphic(label, accent if row == -1 else white)
        rect(-7.74,-6.96,z+.515,.051,accent if row == -1 else slate)


def studio():
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = int(os.getenv('SAMPLES', '48'))
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.render.resolution_x = 2160
    scene.render.resolution_y = 1944
    scene.render.resolution_percentage = int(os.getenv('SIZE', '100'))
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'
    scene.world.use_nodes = True
    world = scene.world.node_tree.nodes.get('Background')
    world.inputs['Color'].default_value = (.58,.76,1,1)
    world.inputs['Strength'].default_value = .54
    for name, angle, energy, color in (
            ('Key', (-1,.78,-1.02), 3.78, (1,.945,.872)),
            ('Edge', (.54,-.74,-1), 3.12, (.66,.85,1.))):
        source = place(name, bpy.data.lights.new(name, 'SUN'), (5,0,6))
        source.data.energy = energy
        source.data.color = color
        source.data.angle = .19
        source.rotation_euler = Vector(angle).to_track_quat('-Z','Y').to_euler()


if __name__ == '__main__':
    source, old, new, target, *font = (Path(arg).resolve() for arg in sys.argv[sys.argv.index('--')+1:])
    with tempfile.TemporaryDirectory() as working:
        archive_model(source, Path(working))
        release(old, 0)
        release(new, -1)
        layout(bpy.data.fonts.load(str(font[0])) if font else None)
        studio()
        target.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)
