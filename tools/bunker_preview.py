import bpy, math, sys, os
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath='USS_Bunker_Hill_CG-52.glb')
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=int(os.getenv("SAMPLES",36))
sc.cycles.use_denoising=False
sc.cycles.max_bounces=4
sc.cycles.sample_clamp_indirect=1.5
sc.render.resolution_x=2200
sc.render.resolution_y=1180
sc.render.resolution_percentage=int(os.getenv("SIZE",100))
sc.world.use_nodes=True
sc.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.54,.70,.94,1.)
sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.79
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
bpy.ops.object.light_add(type='SUN',location=(0,0,45))
sun=bpy.context.object
sun.rotation_euler=Vector((.65,-.35,-.73)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=4
sun.data.color=(1,.904,.78)
sun.data.angle=.11
bpy.ops.mesh.primitive_plane_add(size=1700,location=(0,0,.85))
sea=bpy.context.object
m=bpy.data.materials.new('Ocean')
sea.data.materials.append(m)
m.use_nodes=True
n=m.node_tree.nodes;l=m.node_tree.links
shader=n.get('Principled BSDF')
shader.inputs['Base Color'].default_value=(.007,.042,.066,1)
shader.inputs['Roughness'].default_value=.162
shader.inputs['IOR'].default_value=1.333
pos=n.new("ShaderNodeTexCoord")
mapping=n.new("ShaderNodeMapping")
mapping.inputs['Scale'].default_value=(.54,1.,1.)
l.new(pos.outputs['Object'],mapping.inputs['Vector'])
noise=n.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value=.47
noise.inputs['Detail'].default_value=4.5
noise.inputs['Roughness'].default_value=.545
l.new(mapping.outputs[0],noise.inputs['Vector'])
bump=n.new('ShaderNodeBump')
bump.inputs['Distance'].default_value=.45
bump.inputs['Strength'].default_value=.74
l.new(noise.outputs[0],bump.inputs['Height'])
l.new(bump.outputs[0],shader.inputs['Normal'])
bpy.ops.object.camera_add()
cam=bpy.context.object
sc.camera=cam
cam.data.type='ORTHO'
cam.data.clip_end=1600
for i,(surf,focus,scale) in enumerate([((-.98,.85,.58),(0,0,10),156),((.98,-.84,.77),(0,0,5),170),((1,.52,.8),(0,44,9),47),((-.85,-.74,.65),(0,-58,7),60)]):
    if str(i) not in os.getenv('VIEWS','0123'):continue
    if i==1 or i==2:sun.rotation_euler=Vector((-.5,.2,-.8)).to_track_quat("-Z","Y").to_euler()
    else:sun.rotation_euler=Vector((.65,-.35,-.73)).to_track_quat("-Z","Y").to_euler()
    cam.location=Vector(focus)+Vector(surf)*190
    cam.rotation_euler=(Vector(focus)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=scale
    sc.render.filepath="//"+os.getenv('PREFIX','CG52_')+str(i)+".png"
    bpy.ops.render.render(write_still=True)
