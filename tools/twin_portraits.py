"""Deck-level art previews for the two 1.4.3 GLB exports in Blender 4.3.

blender -b --factory-startup --python-exit-code 1 --python tools/twin_portraits.py -- previews [sarych|atlant]

SIZE (percent) and SAMPLES control rendering quality. The camera, background,
light and static display poses belong only to the temporary Blender scene.
"""
from pathlib import Path
import math
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portrait956 as sky
import preview956 as studio


def compose(cam, objects, scene):
    """Fit the entire silhouette, including both tips, with extra sky above."""
    bpy.context.view_layer.update()
    screen = []
    camera_view = cam.matrix_world.inverted()
    for obj in objects:
        view = np.asarray(camera_view @ obj.matrix_world)
        vertices = np.empty(3 * len(obj.data.vertices), dtype='f')
        obj.data.vertices.foreach_get('co', vertices)
        points = vertices.reshape((-1, 3)) @ view[:3, :3].T + view[:3, 3]
        assert np.all(points[:, 2] < 0)
        screen.append(points[:, :2] / -points[:, 2, None])
    projected = np.concatenate(screen)
    lo, hi = projected.min(axis=0), projected.max(axis=0)
    width, height = hi - lo
    ratio = scene.render.resolution_y / scene.render.resolution_x
    size = min(.797 / width, .764 * ratio / height)
    cam.data.lens = cam.data.sensor_width * size
    cam.data.shift_x, cam.data.shift_y = (lo + hi) * .5 * size
    cam.data.shift_y += .041 * ratio


def environment(scene, ship, evening):
    sky.atmosphere(scene, evening)
    sky.coastline(evening)
    if evening:
        # Match the distant haze to the warm sun.
        for terrain in scene.objects:
            if terrain.name.startswith('Coast'):
                shade = terrain.active_material.node_tree.nodes['Emission'].inputs[0]
                r, g, b, _ = shade.default_value
                shade.default_value = (r * 1.35, g, b * .89, 1.)
    sun = studio.obj('Golden hour' if evening else 'Afternoon',
                     bpy.data.lights.new('Sunlight', 'SUN'), (0, 0, 350))
    sun.data.energy = 5.45 if evening else 4.6
    sun.data.color = (1., .616, .298) if evening else (1., .905, .82)
    sun.data.angle = .060
    direction = (.19, -1., -.47) if evening else (-.32, -1., -.88)
    sun.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
    studio.ocean(ship, 1.)


def reduce_grain(scene):
    """Preserve hard edges and textures on builds without OpenImageDenoise."""
    scene.use_nodes = True
    scene.view_layers[0].use_pass_normal = True
    tree = scene.node_tree
    layers = tree.nodes['Render Layers']
    smooth = tree.nodes.new('CompositorNodeBilateralblur')
    smooth.iterations = 1
    smooth.sigma_color = .12
    smooth.sigma_space = .28
    tree.links.new(layers.outputs['Image'], smooth.inputs['Image'])
    tree.links.new(layers.outputs['Normal'], smooth.inputs['Determinator'])
    blend = tree.nodes.new('CompositorNodeMixRGB')
    blend.inputs[0].default_value = .63
    tree.links.new(layers.outputs['Image'], blend.inputs[1])
    tree.links.new(smooth.outputs['Image'], blend.inputs[2])
    tree.links.new(blend.outputs[0], tree.nodes['Composite'].inputs['Image'])


def portrait(name):
    atlant = name == 'atlant'
    filename = 'Prj_1164_Atlant.glb' if atlant else 'Prj_956_Sarych.glb'
    ship = studio.new_scene(filename, (2000, 1125), (.57, .74, .96), .68 if atlant else .67)
    scene = studio.sc
    reduce_grain(scene)
    environment(scene, ship, atlant)
    mount = scene.objects['Gun mount 0']
    pitch = scene.objects['Gun elevation 0']
    base = scene.objects['AK-130 foundation' if atlant else 'AK-130 foundation 0']
    mount.rotation_mode = pitch.rotation_mode = 'XYZ'
    mount.rotation_euler.z = math.radians(-14. if atlant else 23.)
    pitch.rotation_euler.x = math.radians(9. if atlant else 11.)
    bpy.context.view_layer.update()
    center = mount.matrix_world.translation.copy()
    focus = center + Vector((0, .75, 1.03))
    offset = (-11.4, 22., 2.14) if atlant else (7.61, 21.02, 1.52)
    cam = studio.camera(focus + Vector(offset), focus, 49.)
    compose(cam, [mount, pitch, base], scene)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (cam.location - center).length - 1.6
    cam.data.dof.aperture_fstop = 1.56
    studio.render(('Atlant' if atlant else 'Sarych') + '_AK130_1.4.3')


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    studio.directory = Path(args[0] if args else '.').resolve()
    for name in args[1:] or ['sarych', 'atlant']:
        if name not in ('sarych', 'atlant'):
            raise ValueError(name)
        portrait(name)
