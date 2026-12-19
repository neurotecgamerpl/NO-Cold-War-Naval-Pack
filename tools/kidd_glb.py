"""Export the actual TC01 game model, with the original movable mesh pivots.

Run blender -b -P tools/kidd_glb.py from the source directory. Use
KIDD_PREVIEW to optionally render a PNG from the same materialized geometry.
"""
import os
import sys
from pathlib import Path
import math
import bpy
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
import tico_glb as io

root=Path(__file__).resolve().parents[1]
output=root/'models'/'USS_Kidd_DDG-993.glb'
output.parent.mkdir(exist_ok=True)
io.output=output
parts,masks=io.read_ship(root/'assets'/'kidd.mesh.gz')
# The game starts the forward pair in its surface role. Give the inspection
# model the same two rail props while retaining the TC01 rest positions.
payload,_=io.read_ship(root/'assets'/'harpoon.mesh.gz')
master=payload['Harpoon']
master.data.transform(Matrix.Rotation(math.pi/2,4,'X'))
for j in range(2):
    item=parts.pop(f'Standard display 0 {j}')
    item.data=master.data
    item.name=f'Harpoon display 0 {j}'
    parts[item.name]=item
bpy.data.objects.remove(master,do_unlink=True)
anchor=bpy.data.objects.new('USS Kidd DDG-993',None)
io.scene.collection.objects.link(anchor)
hierarchy={}
for i in range(4):hierarchy[f'Gun elevation {i}']=f'Gun mount {i}'
for i in range(2):
    hierarchy[f'Dish {i}']=f'Dish base {i}'
    hierarchy[f'Rail pair {i}']=f'Rail pedestal {i}'
    for j in range(2):hierarchy[f'{"Harpoon" if i==0 else "Standard"} display {i} {j}']=f'Rail pair {i}'
points={name:obj.location.copy() for name,obj in parts.items()}
for name,obj in parts.items():
    parent=hierarchy.get(name)
    obj.parent=parts[parent] if parent else anchor
    if parent:obj.location=points[name]-points[parent]
bpy.context.view_layer.update()
io.export_ship(parts,masks)
if os.environ.get('KIDD_PREVIEW'):
    scene=io.scene;scene.render.engine='CYCLES';scene.cycles.samples=96
    scene.cycles.use_denoising=False;scene.cycles.max_bounces=4
    scene.cycles.adaptive_threshold=.035
    scene.render.resolution_x=1440;scene.render.resolution_y=810
    scene.render.resolution_percentage=100
    scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.51,.64,.76,1)
    bg.inputs[1].default_value=1.1
    bpy.ops.object.light_add(type='SUN')
    sun=bpy.context.object;sun.rotation_euler=Vector((.4,-.7,-1)).to_track_quat('-Z','Y').to_euler()
    sun.data.energy=3.0;sun.data.angle=math.radians(16)
    bpy.ops.object.camera_add()
    cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO'
    cam.data.clip_end=1000
    target=Vector((0,-.8,11));eye=Vector((-185,115,73));cam.location=target+eye
    cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    # Frame the actual projected bounds rather than assuming a source axis.
    extents=[]
    for o in parts.values():
        for v in o.bound_box:
            extents.append(cam.matrix_world.inverted()@(o.matrix_world@Vector(v)))
    lo=np.min(np.array(extents),axis=0);hi=np.max(np.array(extents),axis=0)
    width=hi[0]-lo[0];height=hi[1]-lo[1]
    cam.location+=cam.matrix_world.to_quaternion()@Vector(((lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5,0))
    cam.data.ortho_scale=max(width,height*16/9)*1.07
    # Deep blue studio ground below the propellers keeps the complete hull visible.
    bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-10.0))
    ground=bpy.data.materials.new('Studio floor');ground.use_nodes=True
    bs=ground.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.055,.091,.119,1)
    bs.inputs['Roughness'].default_value=.88
    bpy.context.object.data.materials.append(ground)
    scene.render.filepath=os.environ['KIDD_PREVIEW'];bpy.ops.render.render(write_still=True)
