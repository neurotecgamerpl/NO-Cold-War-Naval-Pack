"""Render three views of the shipped inspection GLB into one PNG.

    blender -b --factory-startup --python-exit-code 1 -P tools/kidd_preview.py -- \
        models/USS_Kidd_DDG-993.glb USS_Kidd_DDG-993.png

Require Blender 4.3+, Pillow, and either DM Sans or DejaVu Sans. Set
KIDD_PREVIEW_SCALE=.4 and KIDD_PREVIEW_SAMPLES=12 for a small proof.
"""
import hashlib
import math
import os
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

args = sys.argv[sys.argv.index('--') + 1:]
model, poster = [Path(p).resolve() for p in args]
scale = float(os.environ.get('KIDD_PREVIEW_SCALE', '1'))

def px(value):
    return round(scale * value)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(model))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not meshes:
    raise ValueError('The GLB contains no visible meshes.')

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = int(os.environ.get('KIDD_PREVIEW_SAMPLES', '192'))
scene.cycles.use_denoising = False
scene.cycles.adaptive_threshold = .012
scene.cycles.max_bounces = 4
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.view_settings.view_transform = 'AgX'
world = bpy.data.worlds.new('Studio ambient')
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (.78, .87, 1, 1)
bg.inputs['Strength'].default_value = .46
scene.world = world
def sun(name, incoming, power, color, angle):
    bpy.ops.object.light_add(type='SUN')
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = Vector(incoming).to_track_quat('-Z', 'Y').to_euler()
    obj.data.energy = power
    obj.data.color = color
    obj.data.angle = math.radians(angle)

sun('Broad key', (.6, -.58, -.92), 3.2, (1, .95, .88), 19)
sun('Sky fill', (-.86, .27, -.72), 1.15, (.78, .88, 1), 32)

points = np.array([o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box])
floor_z = float(points[:,2].min()) - .12
bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, floor_z))
floor = bpy.context.object
mat = bpy.data.materials.new('Studio floor')
mat.use_nodes = True
shader = mat.node_tree.nodes.get('Principled BSDF')
shader.inputs['Base Color'].default_value = (.026, .044, .058, 1)
shader.inputs['Roughness'].default_value = .94
floor.data.materials.append(mat)

bpy.ops.object.camera_add()
cam = bpy.context.object
cam.data.type = 'ORTHO'
cam.data.clip_end = 2000.
scene.camera = cam

def render(path, size, target, eye, field=None):
    """Blender scene Y runs aft-to-bow; Z is height in metres."""
    target, eye = Vector(target), Vector(eye)
    cam.location = target + eye.normalized() * 400
    cam.rotation_euler = (-eye).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    w, h = size
    if field is None:
        # Project actual vertices; rotated object-local bounding boxes can
        # otherwise expand into unused space at the bow and propellers.
        basis = np.array(cam.matrix_world.to_quaternion().to_matrix())[:,:2]
        lo = np.full(2, np.inf)
        hi = np.full(2, -np.inf)
        for obj in meshes:
            vertices = np.empty(3 * len(obj.data.vertices), 'f')
            obj.data.vertices.foreach_get('co', vertices)
            world = np.array(obj.matrix_world)
            xy = (vertices.reshape(-1, 3) @ world[:3,:3].T + world[:3,3] - np.array(target)) @ basis
            lo, hi = np.minimum(lo, xy.min(axis=0)), np.maximum(hi, xy.max(axis=0))
        mid = (lo + hi) / 2
        cam.location += Vector(basis @ mid)
        field = max(hi[0] - lo[0], (hi[1] - lo[1]) * w/h) * 1.09
    cam.data.ortho_scale = field
    scene.render.resolution_x, scene.render.resolution_y = px(w), px(h)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)

def font(size, bold=False):
    fallbacks = [
        ('/usr/share/fonts/truetype/artifacts/dm-sans/DMSans_700Bold.ttf' if bold
         else '/usr/share/fonts/truetype/artifacts/dm-sans/DMSans_400Regular.ttf'),
        'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',
    ]
    for candidate in fallbacks:
        try:
            return ImageFont.truetype(candidate, px(size))
        except OSError:
            pass
    raise RuntimeError('Install DM Sans or DejaVu Sans, then run again.')

with tempfile.TemporaryDirectory() as scratch:
    scratch = Path(scratch)
    views = (
        ('overview', (0, 0, 14), (-2.05, 1.0, .74), (2456, 972), None),
        ('bridge', (0, 27, 16.9), (-1.10, 1.02, .54), (1216, 620), 46.5),
        ('flight', (0, -31, 12.8), (.96, -1.32, .91), (1216, 620), 55),
    )
    for name, target, eye, size, field in views:
        render(scratch/(name+'.png'), size, target, eye, field)

    paper = Image.new('RGB', (px(2560), px(1894)), '#f2f1eb')
    draw = ImageDraw.Draw(paper)
    ink, secondary = '#142830', '#485b61'
    title_font = font(70, True)
    draw.text((px(52), px(88)), 'USS Kidd', font=title_font, fill=ink, anchor='ls')
    code_x = px(52+26) + round(draw.textlength('USS Kidd', font=title_font))
    draw.text((code_x, px(87)), 'DDG-993', font=font(43), fill=secondary, anchor='ls')
    draw.text((px(2508), px(85)), 'Cold War Naval Pack', font=font(33), fill=ink, anchor='rs')
    for name, x, y in (('overview',52,124), ('bridge',52,1120), ('flight',1292,1120)):
        with Image.open(scratch/(name+'.png')) as frame:
            paper.paste(frame, (px(x), px(y)))
    for x, label in ((52, 'Pomost i nadbudówka dziobowa'), (1292, 'Hangar i pokład lotniczy')):
        draw.text((px(x), px(1799)), label, font=font(36, True), fill=ink, anchor='ls')
    draw.line((px(52),px(1833),px(2508),px(1833)), fill='#a4aaa8', width=max(1,px(2)))
    draw.text((px(52), px(1870)), 'Nuclear Option', font=font(25), fill=secondary, anchor='ls')
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text('Model', model.name)
    metadata.add_text('Model SHA256', hashlib.sha256(model.read_bytes()).hexdigest())
    paper.save(poster, pnginfo=metadata)
