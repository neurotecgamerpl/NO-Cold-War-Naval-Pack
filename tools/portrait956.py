"""Render three deck-level portraits from the textured game export in Blender 4.3.

blender -b --factory-startup --python-exit-code 1 --python tools/portrait956.py -- path/to/model/folder [ref|fore|aft]
The scene contains the exported ship, temporary display poses and a
procedural seascape. SIZE (percent) and SAMPLES control rendering quality.
"""
from pathlib import Path
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview956 as studio


def atmosphere(scene, aft):
    tree = scene.world.node_tree
    bg = tree.nodes['Background']
    link = tree.links.new
    def node(kind):
        return tree.nodes.new('ShaderNode'+kind)
    def ramp(source, colors):
        result = node('ValToRGB')
        link(source, result.inputs['Fac'])
        palette = result.color_ramp
        palette.interpolation = 'EASE'
        palette.elements.remove(palette.elements[1])
        for i, (loc, rgb) in enumerate(colors):
            stop = palette.elements.new(loc) if i else palette.elements[0]
            stop.position = loc
            stop.color = (*rgb,1.)
        return result.outputs[0]
    def scalar(mode, a, b):
        result = node('Math')
        result.operation = mode
        for i, value in enumerate((a,b)):
            if isinstance(value, bpy.types.NodeSocket): link(value,result.inputs[i])
            else: result.inputs[i].default_value = value
        return result.outputs[0]
    def mix(mask, below, above):
        result = node('MixRGB')
        link(mask, result.inputs[0])
        for i, value in enumerate((below, above), 1):
            if isinstance(value,bpy.types.NodeSocket): link(value,result.inputs[i])
            else: result.inputs[i].default_value = (*value,1)
        return result.outputs[0]
    coords = node('TexCoord').outputs['Normal']
    axis = node('SeparateXYZ')
    link(coords,axis.inputs[0])
    height = scalar('MULTIPLY', axis.outputs['Z'], -2.35)
    sky = ramp(height,[(0.,(2.5,1.83,1.19)),(.22,(1.02,1.16,1.42)),
                       (.50,(.26,.62,1.32)),(.97,(.066,.27,.68))] if aft else
                      [(0.,(1.60,1.86,2.24)),(.19,(.45,1.06,2.02)),
                       (.46,(.12,.52,1.21)),(.97,(.05,.17,.48))])
    # Thin, long wisps above the banks near the water.
    def clouds(sx,sy,sz,scale,distort):
        transform = node('Mapping')
        transform.inputs['Scale'].default_value = (sx,sy,sz)
        transform.inputs['Location'].default_value = (.31,.61,.092)
        link(coords,transform.inputs[0])
        noise = node('TexNoise')
        noise.inputs['Scale'].default_value = scale
        noise.inputs['Detail'].default_value = 7.
        noise.inputs['Roughness'].default_value = .59
        noise.inputs['Distortion'].default_value = distort
        link(transform.outputs[0],noise.inputs['Vector'])
        return noise.outputs[0]
    cloud = clouds(1.,1.,1.62,5.9,.45)
    wisp = clouds(.8,.7,3.8,5.65,.18)
    edge = scalar('MULTIPLY',scalar('SUBTRACT',cloud,.485),6.1)
    strength = scalar('MULTIPLY',scalar('SUBTRACT',wisp,.495),2.7)
    white = mix(strength,sky,(2.3,2.44,2.52))
    tint = ramp(wisp,[(.24,(1.16,1.08,1.3)),(.65,(3.7,2.87,2.16))] if aft else
                     [(.24,(1.13,1.47,1.85)),(.65,(3.4,3.45,3.43))])
    color = mix(edge,white,tint)
    rays = node('LightPath')
    reflection = scalar('MULTIPLY',rays.outputs['Is Glossy Ray'],.21)
    visible = scalar('MAXIMUM',rays.outputs['Is Camera Ray'],reflection)
    view = mix(visible,(.65,.84,1.12),color)
    link(view,bg.inputs['Color'])


def coastline(aft):
    # A distant island chain, kept separate from the exported ship geometry.
    for i, (distance, level, color) in enumerate((
        (850.,.046,(.7,.91,1.09)),(606.,.031,(.48,.68,.86)),
        (428.,.022,(.32,.52,.65)))):
        rng = np.random.default_rng(744+i)
        t = np.linspace(0.,2*math.pi,1640,endpoint=False)
        def noise(k):
            return np.sin(k*t + rng.uniform(0.,math.pi*2))
        m = 1.+.69*noise(4)+.44*noise(9)+.25*noise(15)
        m += sum(noise(k)*(.164*(28/k)**.73) for k in (28,45,68,88,123,185,305))
        height = np.maximum(0.,m*distance*level)
        vertices, quads = [], []
        for j, (a,h) in enumerate(zip(t,height)):
            x,y = math.cos(a)*distance, math.sin(a)*distance
            vertices.extend(((x,y,-1.),(x,y,h)))
            k = 2*((j+1)%len(t))
            quads.append((2*j,k,k+1,2*j+1))
        mesh = bpy.data.meshes.new('Distant coast')
        mesh.from_pydata(vertices,[],quads)
        mesh.update()
        island = studio.obj('Coast',mesh)
        island.visible_shadow = False
        island.visible_diffuse = False
        mat = bpy.data.materials.new('Aerial perspective')
        mat.use_nodes = True
        tree = mat.node_tree
        light = tree.nodes.new('ShaderNodeEmission')
        light.inputs[0].default_value = (*color,1.)
        tree.links.new(light.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
        mesh.materials.append(mat)


def daylight(aft,front):
    sun = studio.obj('Afternoon',bpy.data.lights.new('Afternoon','SUN'),(0,0,350))
    sun.data.energy = 4.9
    sun.data.color = (1.,.73,.46) if aft else (1.,.91,.81)
    sun.data.angle = .073
    direction = (-.22,-.90,-.48) if aft else (-.76,-.28,-.85)
    if front:
        sun.data.color = (1.,.79,.58)
        direction = (.71,-1.,-.47)
    sun.rotation_euler = Vector(direction).to_track_quat('-Z','Y').to_euler()


def portrait(view):
    aft = view=='aft'
    front = view=='ref'
    ship = studio.new_scene('Prj_956_Sarych.glb',(1800,1080),(.57,.74,.96),.62)
    scene = studio.sc
    atmosphere(scene,aft)
    coastline(aft)
    daylight(aft,front)
    studio.ocean(ship,1.)
    i = 1 if aft else 0
    mount = scene.objects[f'Gun mount {i}']
    pitch = scene.objects[f'Gun elevation {i}']
    mount.rotation_mode = pitch.rotation_mode = 'XYZ'
    mount.rotation_euler.z = math.radians(-9 if aft else 33 if front else -12)
    pitch.rotation_euler.x = math.radians(-7 if aft else 4 if front else 14)
    bpy.context.view_layer.update()
    center = mount.matrix_world.translation
    if front:
        focus = center+Vector((-.65,.83,1.57))
        cam = studio.camera(focus+Vector((-14.55,18.96,-.79)),focus,89.)
    elif aft:
        focus = center+Vector((-.35,-1.86,.87))
        cam = studio.camera(focus+Vector((14.85,7.1,2.42)),focus,46.)
    else:
        focus = center+Vector((.7,2.93,1.47))
        cam = studio.camera(focus+Vector((13.2,9.3,1.28)),focus,46.)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (cam.location-focus).length
    cam.data.dof.aperture_fstop = 1.65
    studio.render('AK130_'+view)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    studio.directory = Path(args[0] if args else '.').resolve()
    for name in args[1:] or ['ref','fore','aft']:
        if name not in ('ref','fore','aft'): raise ValueError(name)
        portrait(name)
