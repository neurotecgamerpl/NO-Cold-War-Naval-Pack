"""Blender 4.3. Render the exported game meshes in temporary scenes.
blender -b --factory-startup --python-exit-code 1 --python tools/preview956.py -- path/to/output [bow|stern|moskit|ak130|9m38]
Environment variables SIZE (percent) and SAMPLES control render quality.
"""
from pathlib import Path
import sys
import os
import math
import bpy
import numpy as np
from mathutils import Vector


def obj(name, data, pos=(0, 0, 0)):
    o = bpy.data.objects.new(name, data)
    sc.collection.objects.link(o)
    o.location = pos
    return o


def new_scene(filename, resolution, rgb, energy):
    global sc
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(directory / filename))
    sc.render.engine = 'CYCLES'
    sc.cycles.use_denoising = False
    sc.cycles.samples = int(os.getenv('SAMPLES', 128 if filename.startswith('P-270') else 40))
    sc.cycles.max_bounces = 3
    sc.cycles.sample_clamp_indirect = 1.15
    sc.cycles.adaptive_threshold = .025
    sc.render.resolution_x, sc.render.resolution_y = resolution
    sc.render.resolution_percentage = int(os.getenv('SIZE',100))
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.world = bpy.data.worlds.new("Atmosphere")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*rgb,1.)
    bg.inputs["Strength"].default_value = energy
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    return [o for o in sc.objects if o.type == 'MESH']


def camera(place, look_at, lens):
    o = obj('View', bpy.data.cameras.new("View"), place)
    o.rotation_euler = (Vector(look_at) - o.location).to_track_quat('-Z','Y').to_euler()
    sc.camera = o
    o.data.lens = lens
    o.data.clip_end = 2000.
    return o


def render(title):
    sc.render.filepath = str(directory/(title+'.png'))
    bpy.ops.render.render(write_still=True)


def waterline(ships, loc):
    # Determine the waterline in the preview from vertices of the actual
    # exterior plates. This stays independent of the original authoring files.
    points = []
    for o in ships:
        if not o.name.startswith("Hull "): continue
        coords = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", coords)
        coords = coords.reshape((-1,3)) + np.array(o.matrix_world.translation)
        points.append(coords[np.abs(coords[:,2]) < .17])
    p = np.concatenate(points)
    p = p[np.argsort(p[:,1])]
    z = np.round(p[:,1],1)
    unique = np.unique(z)
    beam = np.array([np.max(abs(p[z==v,0])) for v in unique])
    return np.interp(loc, unique, beam), unique.min(), unique.max()


def ocean(ships, scale):
    # Extend the fine water grid gradually as it runs beyond the frame.
    margins = np.geomspace(.3, 1040, 164)
    x = np.r_[-85.5-margins[::-1], np.linspace(-85.5,85.5,603),
              85.5+margins] * scale
    y = np.r_[-154.5-margins[::-1], np.linspace(-154.5,120.5,801),
              120.5+margins] * scale
    beam, stern, bow = waterline(ships, y)
    beam = beam[:,None] / scale
    w, h = len(x), len(y)
    X,Y = (v.astype(np.float32)/scale for v in np.meshgrid(x,y))
    rng = np.random.default_rng(956)
    ripples = np.zeros_like(X)
    for i, size in enumerate(np.geomspace(26,1.3,21)):
        angle = rng.normal(.16,.65)
        phase = rng.uniform(0.,2*math.pi)
        a,b = math.cos(angle),math.sin(angle)
        ripples += (.035*math.sqrt(size/11)) * np.sin((X*a+Y*b)*(2*math.pi/size)+phase)
    # The stage adds a displaced V-shaped wave and a variable-width foam mask.
    ax = abs(X)
    d = bow/scale - Y
    back = stern/scale - Y
    forward = np.clip((d+1.5)/4,0.,1.)
    past = np.clip((back+4)/9,0.,1.)
    crest = ax - .28*d - 1.1 + ripples*2.9
    bow_wake = np.exp(-(crest/(1.65+.02*np.maximum(d,0)))**2) * forward * np.exp(-np.maximum(d,0)/72)
    s = np.maximum(0.,back)
    stern_wake = np.exp(-((ax - .19*s - 6.1 + ripples*4)/(1.9+.034*s))**2) * past * np.exp(-s/85)
    trail = np.exp(-(ax/(7.1 + .13*s))**4) * past * np.exp(-s/120)
    white_line = np.exp(-((ax-beam-.32+ripples*2.)/1.53)**2) * forward * (1.-past)
    foam = .61*bow_wake + .76*stern_wake + .46*trail + .36*white_line
    Z = ripples + .31*bow_wake + .21*stern_wake + .08*white_line
    vertices = np.stack((X,Y,Z),axis=-1).reshape((-1,3)) * scale
    ll = np.arange(w*h,dtype=np.int32).reshape((h,w))[:-1,:-1].ravel()
    faces = np.stack((ll,ll+1,ll+w+1,ll+w),axis=-1)
    sea = bpy.data.meshes.new("Sea")
    sea.vertices.add(len(vertices))
    sea.vertices.foreach_set('co',vertices.astype('f').ravel())
    sea.loops.add(len(faces)*4)
    sea.loops.foreach_set('vertex_index',faces.ravel())
    sea.polygons.add(len(faces))
    sea.polygons.foreach_set('loop_start',np.arange(0,len(faces)*4,4,dtype=np.int32))
    sea.update()
    sea.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    mask = sea.attributes.new('Foam', 'FLOAT', 'POINT')
    mask.data.foreach_set('value', foam.astype('f').ravel())
    surface = obj('Sea', sea)

    mat = bpy.data.materials.new('North Atlantic')
    surface.data.materials.append(mat)
    mat.use_nodes = True
    tree = mat.node_tree
    def node(kind):
        return tree.nodes.new("ShaderNode"+kind)
    link = tree.links.new
    def factor(method,a,b):
        result = node('Math')
        result.operation = method
        for i,v in enumerate((a,b)):
            if isinstance(v,bpy.types.NodeSocket): link(v,result.inputs[i])
            else: result.inputs[i].default_value = v
        return result.outputs[0]
    shader = tree.nodes.get("Principled BSDF")
    shader.inputs['Roughness'].default_value = .225
    shader.inputs['IOR'].default_value = 1.333
    tex = node("TexCoord")
    mapping = node("Mapping")
    mapping.inputs['Scale'].default_value = (.86/scale, 1.5/scale, 1./scale)
    link(tex.outputs['Object'],mapping.inputs['Vector'])
    def wave_noise(size, detail, grain):
        noise = node('TexNoise')
        noise.inputs['Scale'].default_value = size
        noise.inputs['Detail'].default_value = detail
        noise.inputs['Roughness'].default_value = grain
        link(mapping.outputs[0], noise.inputs['Vector'])
        return noise.outputs[0]
    broad = wave_noise(.26, 4.5, .61)
    detail = wave_noise(1.34, 3.5, .53)
    white = node('Attribute')
    white.attribute_name = 'Foam'
    modulated = factor('MULTIPLY',white.outputs['Fac'],factor('MULTIPLY',broad,3.8))
    froth = factor('ADD', modulated, factor('SUBTRACT',detail,.60))
    tint = node('ValToRGB')
    link(froth,tint.inputs[0])
    ramp = tint.color_ramp
    ramp.elements[0].color = (.007,.038,.061,1)
    ramp.elements[1].color = (.78,.91,.94,1)
    for at,rgb in [(.21,(.012,.059,.084)),(.47,(.039,.176,.225)),(.72,(.28,.512,.59))]:
        ramp.elements.new(at).color = (*rgb,1.)
    link(tint.outputs[0],shader.inputs['Base Color'])
    bump = node('Bump')
    bump.inputs['Strength'].default_value = .68
    bump.inputs['Distance'].default_value = .32*scale
    link(factor("ADD",broad,factor("MULTIPLY",detail,.20)),bump.inputs['Height'])
    link(bump.outputs[0],shader.inputs['Normal'])


def compose(cam, parts):
    """Keep enough ocean on every side of the silhouette including masts."""
    bpy.context.view_layer.update()
    view = np.asarray(cam.matrix_world.inverted())
    frame = []
    for part in parts:
        co = np.empty(3*len(part.data.vertices), 'f')
        part.data.vertices.foreach_get('co', co)
        p = co.reshape((-1,3))
        matrix = np.asarray(part.matrix_world)
        p = p @ matrix[:3,:3].T + matrix[:3,3]
        p = p[p[:,2] >= -.23]
        if not len(p): continue
        p = p @ view[:3,:3].T + view[:3,3]
        q = p[:,:2]/-p[:,2,None]
        frame.extend((q.min(axis=0), q.max(axis=0)))
    lo, hi = np.min(frame, axis=0), np.max(frame, axis=0)
    width, height = hi-lo
    aspect = sc.render.resolution_y / sc.render.resolution_x
    slope = min(.863/width, .795*aspect/height)
    cam.data.lens = cam.data.sensor_width * slope
    cam.data.shift_x, cam.data.shift_y = (lo+hi)*.5*slope


def vessel(reverse):
    ships = new_scene("Prj_956_Sarych.glb", (2160,1230), (.58,.76,.98), .75)
    lo, hi = span(ships)
    scale = (hi[1]-lo[1]) / 155.74
    ocean(ships,scale)
    sun = obj('Sun', bpy.data.lights.new('Sun','SUN'), (0,0,350))
    sun.data.energy = 3.7
    sun.data.color = (1.,.876,.72)
    sun.data.angle = .095
    sun.rotation_euler = Vector((-.48,.47,-.65) if reverse else (.46,-.72,-.83)).to_track_quat('-Z','Y').to_euler()
    view = Vector((1.,-.74,.60) if reverse else (-.94,.88,.53)).normalized()
    focus = Vector((0, -6 if reverse else 8, 8.5)) * scale
    cam = camera(focus + view * scale * 240, focus, 58.)
    compose(cam, ships)
    render("Sarych_stern" if reverse else "Sarych_753")


def horizon():
    """Soft light from the horizon behind the deck model."""
    tree = sc.world.node_tree
    bg = tree.nodes["Background"]
    def node(kind):
        return tree.nodes.new("ShaderNode"+kind)
    link = tree.links.new
    coords = node("TexCoord")
    xyz = node("SeparateXYZ")
    link(coords.outputs['Normal'], xyz.inputs[0])
    elevation = node("Math")
    elevation.operation = 'MULTIPLY'
    link(xyz.outputs['Z'], elevation.inputs[0])
    elevation.inputs[1].default_value = -2.35
    sky = node("ValToRGB")
    link(elevation.outputs[0], sky.inputs[0])
    ramp = sky.color_ramp
    ramp.elements[0].color = (1.66,1.92,2.1,1.)
    ramp.elements[1].color = (.16,.42,.86,1.)
    ramp.elements.new(.42).color = (.60,1.,1.62,1.)
    vapor = node('TexNoise')
    vapor.inputs['Scale'].default_value = 4.3
    vapor.inputs['Detail'].default_value = 5.5
    vapor.inputs['Roughness'].default_value = .51
    link(coords.outputs['Normal'],vapor.inputs[0])
    softness = node('ValToRGB')
    link(vapor.outputs[0],softness.inputs[0])
    softness.color_ramp.elements[0].position = .41
    softness.color_ramp.elements[1].position = .69
    haze = node("MixRGB")
    link(softness.outputs[0],haze.inputs[0])
    link(sky.outputs[0],haze.inputs[1])
    haze.inputs[2].default_value = (1.84,2.05,2.26,1.)
    blend = node("MixRGB")
    link(node("LightPath").outputs["Is Camera Ray"],blend.inputs[0])
    blend.inputs[1].default_value = (.58,.76,.98,1.)
    link(haze.outputs[0],blend.inputs[2])
    link(blend.outputs[0],bg.inputs['Color'])


def detail(arm):
    """Render a deck detail from the GLB with only the display pose changed."""
    ships = new_scene("Prj_956_Sarych.glb", (1600, 1000), (.58,.76,.98), .68)
    if arm and '9M38 display 0' not in sc.objects:
        raise ValueError('Export the ship with CWSP_BUK_ASSET before requesting the loaded arm view.')
    ocean(ships, 1.)
    sun = obj('Sun', bpy.data.lights.new('Sun', 'SUN'), (0,0,350))
    sun.data.energy = 3.95
    sun.data.color = (1.,.89,.76)
    sun.data.angle = .095
    sun.rotation_euler = Vector((-.615,-.49,-.875) if arm else (.54,-.58,-.91)).to_track_quat('-Z','Y').to_euler()
    if arm:
        horizon()
        hinge = sc.objects['Uragan arm 0']
        hinge.rotation_mode = 'XYZ'
        hinge.rotation_euler.x = math.radians(14)
        focus = hinge.matrix_world.translation + Vector((0,.39,-1.09))
        cam = camera(focus + Vector((10.2,6.0,-.55)), focus, 53.)
    else:
        focus = sc.objects['Gun mount 0'].matrix_world.translation + Vector((0,2.22,1.13))
        cam = camera(focus + Vector((-12.25,14.4,4.98)), focus, 52.)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (cam.location-focus).length
    cam.data.dof.aperture_fstop = 2.
    render('9M38' if arm else 'AK130')


def span(items):
    xyz = np.asarray([o.matrix_world @ Vector(p) for o in items for p in o.bound_box])
    return xyz.min(axis=0), xyz.max(axis=0)


def studio():
    meshes = new_scene("P-270_Moskit.glb", (2000,980), (.26,.37,.53), .32)
    lo, hi = span(meshes)
    scale = (hi[1]-lo[1])/9.4
    camera((-12.15*scale,8.4*scale,6.6*scale), (0,.5*scale,.19*scale), 58.)
    for label, place, watts, radius, rgb in [
        ('Leading edge',(-2.,3.,5.2),425,4.5,(1.,.925,.84)),
        ('Outline',(4.,-3.,3.8),680,4.3,(.63,.78,1.)),
        ('Fill',(-4.,-1.,.24),70,4,(.66,.82,1.)),
        ('Tip',(-1.,7.,.5),155,3,(.95,.94,1.))]:
        lamp = obj(label, bpy.data.lights.new(label,'AREA'), Vector(place)*scale)
        lamp.data.energy = watts*scale**2
        lamp.data.color = rgb
        lamp.data.size = radius*scale
        lamp.data.shape = "DISK"
        lamp.rotation_euler = (Vector((0.,0.,(-6. if label in ("Fill","Tip") else -1.6)*scale))-lamp.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=170*scale,location=(0,0,lo[2]-.07*scale))
    floor = bpy.context.object
    mat = bpy.data.materials.new("Graphite cyclorama")
    mat.use_nodes = True
    floor.data.materials.append(mat)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (.020,.040,.065,1.)
    bsdf.inputs["Roughness"].default_value = .66
    bsdf.inputs["Specular IOR Level"].default_value = .055
    render("Moskit")


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    directory = Path(args[0] if args else '.').resolve()
    for name in args[1:] or ['bow','ak130','9m38']:
        if name == 'moskit': studio()
        elif name in ['bow','stern']: vessel(name=='stern')
        elif name in ['ak130','9m38']: detail(name=='9m38')
        else: raise ValueError(name)
