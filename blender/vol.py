"""Vol de càmera per sobre d'una taula amb tres pizzes escanejades (hero de la web).

Models 3D (CC BY 4.0, Sketchfab, baixats del mirall d'Objaverse a Hugging Face):
  - "Margherita Pizza" de Zios          4c6f580df80c421a8fda20cdfffa715c
  - "Pizza" de Rigsters                  40d50989fec1460f8838b608d999ccd0
  - "Pizza" de ardyfaizal                35d8c71791944a6c9f2082a1ad82827d
Textura de la taula: "Wood Table Worn" de Poly Haven (CC0).

Ús (Blender 5.3):
  blender -b -P blender/vol.py -- --models <carpeta glb> --tex <carpeta textures> --out <carpeta>
         [--test] [--w 1280] [--h 720] [--samples 48]
"""
import bpy, math, random, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(nom, defecte):
    return argv[argv.index(nom) + 1] if nom in argv else defecte
MODELS = arg('--models', '')
TEX = arg('--tex', '')
OUT = arg('--out', '//render')
TEST = '--test' in argv
W = int(arg('--w', 640 if TEST else 1280))
H = int(arg('--h', 360 if TEST else 720))
SAMPLES = int(arg('--samples', 16 if TEST else 48))
FRAMES = 150
random.seed(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, FRAMES
sc.render.engine = 'CYCLES'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 5
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass

prefs = bpy.context.preferences.addons['cycles'].preferences
for tipus in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = tipus
        prefs.get_devices()
        if any(d.type == tipus for d in prefs.devices):
            break
    except Exception:
        continue
for d in prefs.devices:
    d.use = d.type != 'CPU'
sc.cycles.device = 'GPU'

world = bpy.data.worlds.new('Nit')
sc.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.006, 0.004, 0.003, 1)


def link(ob):
    sc.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- taula
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1.0, 0))
taula = bpy.context.active_object
taula.scale = (9.0, 4.8, 1)
m = bpy.data.materials.new('Fusta')
m.use_nodes = True
nt = m.node_tree
bsdf = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexCoord')
mp = nt.nodes.new('ShaderNodeMapping')
mp.inputs['Scale'].default_value = (1 / 1.3, 1 / 1.3, 1)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
def img(nom, color=True):
    n = nt.nodes.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(os.path.join(TEX, nom))
    if not color:
        n.image.colorspace_settings.name = 'Non-Color'
    nt.links.new(mp.outputs[0], n.inputs['Vector'])
    return n
dif = img('wood_table_worn_diff.jpg')
# una mica més fosca i càlida, com les taules de la pizzeria
hsv = nt.nodes.new('ShaderNodeHueSaturation')
hsv.inputs['Value'].default_value = 0.42
hsv.inputs['Saturation'].default_value = 1.1
nt.links.new(dif.outputs[0], hsv.inputs['Color'])
nt.links.new(hsv.outputs[0], bsdf.inputs['Base Color'])
rg = img('wood_table_worn_rough.jpg', False)
nt.links.new(rg.outputs[0], bsdf.inputs['Roughness'])
nm = img('wood_table_worn_nor_gl.jpg', False)
nmap = nt.nodes.new('ShaderNodeNormalMap')
nt.links.new(nm.outputs[0], nmap.inputs['Color'])
nt.links.new(nmap.outputs[0], bsdf.inputs['Normal'])
taula.data.materials.append(m)

# paret de pedra seca al fons, com la de la terrassa
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3.4, 1.2), rotation=(math.radians(90), 0, 0))
paret = bpy.context.active_object
paret.scale = (9.0, 2.6, 1)
mw = bpy.data.materials.new('Pedra')
mw.use_nodes = True
nw = mw.node_tree
bw = nw.nodes['Principled BSDF']
tcw = nw.nodes.new('ShaderNodeTexCoord')
mpw = nw.nodes.new('ShaderNodeMapping')
mpw.inputs['Scale'].default_value = (1 / 1.6, 1 / 1.6, 1)
nw.links.new(tcw.outputs['Object'], mpw.inputs['Vector'])
def imgw(nom, color=True):
    n = nw.nodes.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(os.path.join(TEX, nom))
    if not color:
        n.image.colorspace_settings.name = 'Non-Color'
    nw.links.new(mpw.outputs[0], n.inputs['Vector'])
    return n
pdif = imgw('rustic_stone_wall_02_diff.jpg')
nw.links.new(pdif.outputs[0], bw.inputs['Base Color'])
prg = imgw('rustic_stone_wall_02_rough.jpg', False)
nw.links.new(prg.outputs[0], bw.inputs['Roughness'])
pnm = imgw('rustic_stone_wall_02_nor_gl.jpg', False)
pnmap = nw.nodes.new('ShaderNodeNormalMap')
nw.links.new(pnm.outputs[0], pnmap.inputs['Color'])
nw.links.new(pnmap.outputs[0], bw.inputs['Normal'])
paret.data.materials.append(mw)

# ---------------------------------------------------------------- pizzes
def importa(uid, x, y, diam, rot):
    abans = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, uid + '.glb'))
    nous = [o for o in sc.objects if o not in abans]
    malles = [o for o in nous if o.type == 'MESH']
    arrel = link(bpy.data.objects.new('P_' + uid[:6], None))
    for o in nous:
        if o.parent is None:
            o.parent = arrel
    bpy.context.view_layer.update()
    mn = Vector((1e9,) * 3)
    mx = Vector((-1e9,) * 3)
    for o in malles:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w))
            mx = Vector(map(max, mx, w))
    mida = max(mx.x - mn.x, mx.y - mn.y)
    k = diam / mida
    ctr = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    for o in nous:
        if o.parent == arrel:
            o.location = o.location - ctr
    arrel.scale = (k, k, k)
    arrel.location = (x, y, 0.0005)
    arrel.rotation_euler = (0, 0, math.radians(rot))
    for o in malles:
        for mat in o.data.materials:
            if not mat or not mat.use_nodes:
                continue
            b = mat.node_tree.nodes.get('Principled BSDF')
            if b and not b.inputs['Roughness'].is_linked:
                b.inputs['Roughness'].default_value = 0.55
            if b and not b.inputs['Metallic'].is_linked:
                b.inputs['Metallic'].default_value = 0.0
    return arrel


P1 = importa('40d50989fec1460f8838b608d999ccd0', -0.28, -0.04, 0.43, -20)
P2 = importa('4c6f580df80c421a8fda20cdfffa715c', 0.03, 0.44, 0.34, 15)
P3 = importa('35d8c71791944a6c9f2082a1ad82827d', 0.31, -0.02, 0.40, 40)

# ---------------------------------------------------------------- garlandes de llumetes
bombeta = bpy.data.materials.new('Bombeta')
bombeta.use_nodes = True
bn = bombeta.node_tree
for n in list(bn.nodes):
    bn.nodes.remove(n)
em = bn.nodes.new('ShaderNodeEmission')
em.inputs['Color'].default_value = (1.0, 0.62, 0.28, 1)
em.inputs['Strength'].default_value = 55
out = bn.nodes.new('ShaderNodeOutputMaterial')
bn.links.new(em.outputs[0], out.inputs[0])
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.02, segments=12, ring_count=8)
proto = bpy.context.active_object
proto.data.materials.append(bombeta)
proto.hide_render = True
proto.hide_viewport = True


def garlanda(y, z, caiguda, x0, x1, n):
    for i in range(n):
        t = i / (n - 1)
        x = x0 + (x1 - x0) * t
        zz = z - caiguda * 4 * t * (1 - t) + random.uniform(-0.01, 0.01)
        b = link(bpy.data.objects.new('B', proto.data))
        b.location = (x, y + random.uniform(-0.02, 0.02), zz)


garlanda(2.3, 0.72, 0.25, -2.6, 2.6, 34)
garlanda(2.9, 0.95, 0.30, -3.4, 3.4, 40)
garlanda(3.3, 1.25, 0.32, -4.2, 4.2, 46)

# ---------------------------------------------------------------- llums
def area(nom, loc, mida, energia, color, objectiu=(0, 0.05, 0)):
    d = bpy.data.lights.new(nom, 'AREA')
    d.size, d.energy, d.color = mida, energia, color
    ob = link(bpy.data.objects.new(nom, d))
    ob.location = loc
    ob.rotation_euler = (Vector(objectiu) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


sd = bpy.data.lights.new('Focus', 'SPOT')
sd.energy, sd.color = 260, (1.0, 0.72, 0.45)
sd.spot_size, sd.spot_blend, sd.shadow_soft_size = math.radians(70), 0.95, 0.25
focus = link(bpy.data.objects.new('Focus', sd))
focus.location = (-0.15, -0.15, 1.45)
focus.rotation_euler = (Vector((0.02, 0.15, 0)) - Vector(focus.location)).to_track_quat('-Z', 'Y').to_euler()
area('Contra', (0.1, 1.3, 0.45), 0.8, 22, (1.0, 0.56, 0.28))
area('Paret', (0, 2.6, 0.2), 4.0, 60, (1.0, 0.6, 0.3), objectiu=(0, 3.4, 1.0))
area('Farciment', (0.6, -1.4, 0.7), 1.2, 2.5, (0.85, 0.85, 1.0))

# ---------------------------------------------------------------- càmera
cd = bpy.data.cameras.new('Cam')
cd.lens = 35
cd.dof.use_dof = True
cd.dof.aperture_fstop = 1.4
cam = link(bpy.data.objects.new('Cam', cd))
sc.camera = cam
mira = link(bpy.data.objects.new('Mira', None))
cd.dof.focus_object = mira
tr = cam.constraints.new('TRACK_TO')
tr.target = mira
tr.track_axis = 'TRACK_NEGATIVE_Z'
tr.up_axis = 'UP_Y'

# (fotograma, posició càmera, punt on mira)
CAMI = [
    (1,   (-0.28, -0.12, 0.86), (-0.28, -0.05, 0.00)),
    (42,  (-0.12, -0.58, 0.56), (-0.06, 0.04, 0.02)),
    (92,  (0.34, -0.66, 0.27), (0.20, 0.12, 0.05)),
    (150, (0.00, -1.05, 0.30), (0.01, 0.24, 0.08)),
]
for f, c, t in CAMI:
    cam.location = c
    mira.location = t
    cam.keyframe_insert('location', frame=f)
    mira.keyframe_insert('location', frame=f)


def fcurves(ob):
    a = ob.animation_data.action
    try:
        return list(a.fcurves)
    except AttributeError:
        r = []
        for l in a.layers:
            for s in l.strips:
                for cb in s.channelbags:
                    r.extend(cb.fcurves)
        return r


for ob in (cam, mira):
    for fc in fcurves(ob):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'

# ---------------------------------------------------------------- render
if TEST:
    for f in (1, 30, 60, 95, 125, 150):
        sc.frame_set(f)
        sc.render.filepath = f'{OUT}/t_{f:03d}.png'
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = f'{OUT}/f_'
    bpy.ops.render.render(animation=True)
