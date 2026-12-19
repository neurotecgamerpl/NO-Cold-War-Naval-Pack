"""Blender 4.3. Pass -- GLB_folder preview.png [studio.blend].
The render uses the same three parts and embedded paint as the standalone GLBs.
"""
import bpy, sys, os, math
from mathutils import Matrix
from pathlib import Path
args = sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=int(os.getenv("SAMPLES",96))
sc.cycles.use_denoising=False
sc.cycles.adaptive_threshold=.012
sc.cycles.max_bounces=3
sc.cycles.sample_clamp_indirect=1.5
sc.render.resolution_x=2100
sc.render.resolution_y=1260
sc.render.resolution_percentage=int(os.getenv("SIZE",100))
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new("Sky")
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.24,.32,.50,1)
bg.inputs[1].default_value=.38
width=7.30
def group(name):
    col=bpy.data.collections.new(name)
    sc.collection.children.link(col)
    return col
studio=group('Studio')
types=group('Legends')
def add(name,data,place,col=studio):
    o=bpy.data.objects.new(name,data)
    col.objects.link(o)
    o.location=place
    return o
def emissive(name,color,strength):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    t=m.node_tree
    t.nodes.clear()
    sh=t.nodes.new("ShaderNodeEmission")
    sh.inputs[0].default_value=(*color,1)
    sh.inputs[1].default_value=strength
    t.links.new(sh.outputs[0],t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m,sh
def plane(name,x,y,z,w,h,m):
    geo=bpy.data.meshes.new(name)
    geo.from_pydata([(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)],[],[(0,1,2,3)])
    o=add(name,geo,(x,y,z),types if y<0 else studio)
    o.data.materials.append(m)
    o.visible_diffuse=o.visible_glossy=o.visible_shadow=False
    return o
cam=add('Camera',bpy.data.cameras.new("Display"),(0,-14,0))
cam.rotation_euler=(math.pi/2,0,0)
cam.data.type='ORTHO'
cam.data.ortho_scale=width
sc.camera=cam
for variant,z,pitch,yaw,roll in [('B',.79,28,-104,11),('C',-1.05,34,-74,-4)]:
    tag='RGM-109'+variant
    container=group(tag)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.gltf(filepath=str(root/(tag+'.glb')))
    objects=list(bpy.context.selected_objects)
    assert len([o for o in objects if o.type=='MESH'])==3
    g=add(tag,None,(0,0,z),container)
    g.empty_display_size=.22
    for o in objects:
        if o.parent is None: o.parent=g
        for collection in list(o.users_collection): collection.objects.unlink(o)
        container.objects.link(o)
        o.name=tag+'  '+o.name.split('.')[0]
    def R(deg,axis):
        return Matrix.Rotation(math.radians(deg),3,axis)
    g.rotation_euler=(R(-roll,'Y') @ R(pitch,'X') @ R(yaw,'Z')).to_euler()
for name,loc,watts,size,rgb in [
        ('Softbox',(-1,-4,6),860,5.5,(1,.96,.93)),
        ('Outline',(-2,3,4),1250,4,(.68,.82,1)),
        ('Fill',(4,-4,-1.7),280,4,(.86,.94,1)),
        ('Tail',(-6,-1,-1.8),245,3,(.82,.88,1))]:
    lamp=add(name,bpy.data.lights.new(name,'AREA'),loc)
    lamp.data.energy=watts
    lamp.data.color=rgb
    lamp.data.size=size
    lamp.rotation_euler=(-lamp.location).to_track_quat('-Z','Y').to_euler()
back,shader=emissive('Slate',(.02,.04,.06),1)
plane('Backdrop',0,4,0,width+.1,4.7,back)
t=back.node_tree
tex=t.nodes.new('ShaderNodeTexCoord')
dist=t.nodes.new('ShaderNodeVectorMath')
dist.operation='DISTANCE'
dist.inputs[1].default_value=(.59,.5,.5)
t.links.new(tex.outputs['Generated'],dist.inputs[0])
shades=t.nodes.new('ShaderNodeValToRGB')
r=shades.color_ramp
r.elements[0].color=(.055,.099,.156,1)
r.elements[1].position=.72
r.elements[1].color=(.008,.015,.029,1)
t.links.new(dist.outputs['Value'],shades.inputs['Fac'])
t.links.new(shades.outputs['Color'],shader.inputs[0])
white=emissive("Chalk",(.82,.92,1),2.2)[0]
gray=emissive("Frost",(.35,.52,.70),1.25)[0]
rule=emissive("Steel",(.09,.16,.22),1)[0]
gold=emissive("Gold",(1,.52,.035),1.5)[0]
copper=emissive("Copper",(1,.19,.035),1.5)[0]
def face(preferred,backup):
    for p in (Path('/usr/share/fonts/truetype/artifacts')/preferred,Path('/usr/share/fonts/truetype/dejavu')/backup):
        if p.exists():return bpy.data.fonts.load(str(p))
    return bpy.data.fonts.get('Bfont')
mono=face('dm-mono/DMMono_400Regular.ttf','DejaVuSansMono.ttf')
bold=face('space-grotesk/SpaceGrotesk_700Bold.ttf','DejaVuSans-Bold.ttf')
def text(label,x,z,height,style,m,align='LEFT',spacing=1.0):
    t=bpy.data.curves.new(label,'FONT')
    if style: t.font=style
    t.body=label
    t.align_x=align
    t.align_y='CENTER'
    t.space_character=spacing
    t.resolution_u=10
    o=add(label,t,(x,-4,z),types)
    o.rotation_euler=(math.pi/2,0,0)
    t.materials.append(m)
    bpy.context.view_layer.update()
    t.size*=height/o.dimensions.y
    o.visible_diffuse=o.visible_glossy=o.visible_shadow=False
    return o
text('COLD WAR NAVAL PACK',-3.32,1.976,.081,mono,white,spacing=1.10)
text('CG-52   /   1.3.1',3.32,1.976,.081,mono,gray,'RIGHT',1.06)
plane('Header',0,-4,1.814,6.64,.005,rule)
for letter,z,swatch in [('B',1.506,gold),('C',-.36,copper)]:
    plane('Patch '+letter,-3.30,-4,z,.03,.175,swatch)
    text('RGM-109'+letter,-3.185,z,.168,bold,white)
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
if len(args)>2:
    for obj in types.objects:
        if obj.type=='FONT':
            obj.select_set(True)
            bpy.context.view_layer.objects.active=obj
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for pic in bpy.data.images:
        if pic.type=='IMAGE' and not pic.packed_file:pic.pack()
    sc.render.filepath="//CWNP_RGM109_1.3.1.png"
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='TEXTURE'
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[2]).resolve()),compress=True)
sc.render.filepath=str(Path(args[1]).resolve())
bpy.ops.render.render(write_still=True)
