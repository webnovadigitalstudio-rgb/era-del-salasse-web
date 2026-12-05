"""Pizza Salasse que es munta sola (seqüència per a l'scroll de la web).

Ingredients de la carta: butifarres negra i blanca, confitat de ceba, gírgoles,
xampinyons, formatge de cabra i grana padano sobre massa fina.

Ús (Blender 5.3, sense interfície):
  blender -b -P blender/pizza.py -- --out <carpeta> [--test] [--size 1000] [--samples 64]
--test renderitza només 5 fotogrames petits per revisar.
"""
import bpy, bmesh, math, random, sys
from mathutils import Vector, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(nom, defecte):
    return argv[argv.index(nom) + 1] if nom in argv else defecte
OUT = arg('--out', '//render')
TEST = '--test' in argv
SIZE = int(arg('--size', 600 if TEST else 1000))
SAMPLES = int(arg('--samples', 20 if TEST else 64))
FRAMES = 150
random.seed(2008)

# ---------------------------------------------------------------- escena
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, FRAMES
sc.render.engine = 'CYCLES'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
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
try:
    sc.cycles.denoiser = 'OPTIX' if prefs.compute_device_type == 'OPTIX' else 'OPENIMAGEDENOISE'
except Exception:
    pass

world = bpy.data.worlds.new('Mon')
sc.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.03, 0.022, 0.016, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.4

# coccio: 0 = crua, 1 = feta (la llegeixen tots els materials)
sc['bake'] = 0.0
sc.keyframe_insert('["bake"]', frame=112)
sc['bake'] = 1.0
sc.keyframe_insert('["bake"]', frame=146)


def coll_link(ob):
    sc.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- materials
def nou_mat(nom):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return m, nt, bsdf


def node(nt, tipus, **kw):
    n = nt.nodes.new(tipus)
    for k, v in kw.items():
        if k.startswith('in_'):
            n.inputs[k[3:].replace('_', ' ')].default_value = v
        else:
            setattr(n, k, v)
    return n


def bake_attr(nt):
    a = node(nt, 'ShaderNodeAttribute', attribute_type='VIEW_LAYER', attribute_name='bake')
    return a.outputs['Fac']


def mix(nt, fac, a, b):
    m = nt.nodes.new('ShaderNodeMix')
    m.data_type = 'RGBA'
    nt.links.new(fac, m.inputs['Factor']) if not isinstance(fac, float) else None
    if isinstance(fac, float):
        m.inputs['Factor'].default_value = fac
    for sock, val in ((m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(val, tuple):
            sock.default_value = (*val, 1)
        else:
            nt.links.new(val, sock)
    return m.outputs[2]


def math_n(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def ramp(nt, fac, stops):
    r = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(fac, r.inputs[0])
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = el.new(p)
        e.color = (*c, 1)
    return r.outputs[0]


def soroll(nt, escala, detall=4.0, rugositat=0.55, vec=None):
    n = node(nt, 'ShaderNodeTexNoise', in_Scale=escala, in_Detail=detall, in_Roughness=rugositat)
    if vec is not None:
        nt.links.new(vec, n.inputs['Vector'])
    return n


def radi(nt):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    x2 = math_n(nt, 'MULTIPLY', sep.outputs[0], sep.outputs[0])
    y2 = math_n(nt, 'MULTIPLY', sep.outputs[1], sep.outputs[1])
    return math_n(nt, 'SQRT', math_n(nt, 'ADD', x2, y2)), tc, sep


def bump(nt, bsdf, height, strength=0.3, distance=0.002):
    b = node(nt, 'ShaderNodeBump', in_Strength=strength, in_Distance=distance)
    nt.links.new(height, b.inputs['Height'])
    nt.links.new(b.outputs[0], bsdf.inputs['Normal'])


def mat_massa():
    m, nt, bsdf = nou_mat('Massa')
    bake = bake_attr(nt)
    r, tc, _ = radi(nt)
    vora = math_n(nt, 'SMOOTHSTEP' if False else 'MULTIPLY', math_n(nt, 'SUBTRACT', r, 0.128), 45.0)
    vora = math_n(nt, 'MINIMUM', math_n(nt, 'MAXIMUM', vora, 0.0), 1.0)
    crua = (0.80, 0.67, 0.47)
    daurada = (0.62, 0.34, 0.12)
    cuita = mix(nt, math_n(nt, 'MULTIPLY', bake, math_n(nt, 'ADD', 0.45, math_n(nt, 'MULTIPLY', vora, 0.55))), crua, daurada)
    # taques de lleopard (només a la vora i amb la cocció)
    tq = soroll(nt, 85.0, 4.0, 0.65, tc.outputs['Object'])
    taca = ramp(nt, tq.outputs['Fac'], [(0.555, (0, 0, 0)), (0.6, (1, 1, 1))])
    f_taca = math_n(nt, 'MULTIPLY', taca, math_n(nt, 'MULTIPLY', bake, math_n(nt, 'ADD', 0.25, math_n(nt, 'MULTIPLY', vora, 0.75))))
    col = mix(nt, f_taca, cuita, (0.09, 0.045, 0.02))
    # farina quan és crua
    fa = soroll(nt, 260.0, 2.0, 0.5, tc.outputs['Object'])
    farina = ramp(nt, fa.outputs['Fac'], [(0.5, (0, 0, 0)), (0.62, (1, 1, 1))])
    f_far = math_n(nt, 'MULTIPLY', farina, math_n(nt, 'MULTIPLY', math_n(nt, 'SUBTRACT', 1.0, bake), 0.45))
    col = mix(nt, f_far, col, (0.97, 0.95, 0.9))
    nt.links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.72
    bsdf.inputs['Subsurface Weight'].default_value = 0.08
    bsdf.inputs['Subsurface Radius'].default_value = (0.004, 0.003, 0.002)
    bump(nt, bsdf, soroll(nt, 90.0, 6.0, 0.6, tc.outputs['Object']).outputs['Fac'], 0.25)
    return m


def mat_simple(nom, base, rough=0.5, var=0.12, escala=180.0, torrat=(0.25, 0.13, 0.05), f_torrat=0.35,
               sss=0.0, bump_s=0.2, spec=0.5):
    m, nt, bsdf = nou_mat(nom)
    bake = bake_attr(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = soroll(nt, escala, 5.0, 0.6, tc.outputs['Object'])
    fosc = tuple(c * (1 - var * 2) for c in base)
    col = mix(nt, n.outputs['Fac'], fosc, base)
    tq = soroll(nt, escala * 0.35, 3.0, 0.6, tc.outputs['Object'])
    t = ramp(nt, tq.outputs['Fac'], [(0.36, (0, 0, 0)), (0.62, (1, 1, 1))])
    col = mix(nt, math_n(nt, 'MULTIPLY', t, math_n(nt, 'MULTIPLY', bake, f_torrat)), col, torrat)
    nt.links.new(col, bsdf.inputs['Base Color'])
    rr = math_n(nt, 'SUBTRACT', rough, math_n(nt, 'MULTIPLY', bake, rough * 0.45))
    nt.links.new(rr, bsdf.inputs['Roughness'])
    bsdf.inputs['Specular IOR Level'].default_value = spec
    if sss:
        bsdf.inputs['Subsurface Weight'].default_value = sss
        bsdf.inputs['Subsurface Radius'].default_value = (0.003, 0.002, 0.001)
    bump(nt, bsdf, n.outputs['Fac'], bump_s)
    return m


def mat_butifarra(nom, base, punt, pell):
    m, nt, bsdf = nou_mat(nom)
    bake = bake_attr(nt)
    r, tc, sep = radi(nt)
    vor = node(nt, 'ShaderNodeTexVoronoi', in_Scale=700.0)
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    punts = ramp(nt, vor.outputs['Distance'], [(0.0, (1, 1, 1)), (0.17, (0, 0, 0))])
    n = soroll(nt, 300.0, 4.0, 0.6, tc.outputs['Object'])
    col = mix(nt, n.outputs['Fac'], tuple(c * 0.75 for c in base), base)
    col = mix(nt, math_n(nt, 'MULTIPLY', punts, 0.85), col, punt)
    anell = math_n(nt, 'GREATER_THAN', r, 0.0152)
    col = mix(nt, anell, col, pell)
    col = mix(nt, math_n(nt, 'MULTIPLY', bake, 0.4), col, tuple(c * 0.5 for c in base))
    nt.links.new(col, bsdf.inputs['Base Color'])
    rough = mix(nt, anell, (0.55, 0.55, 0.55), (0.25, 0.25, 0.25))
    nt.links.new(rough, bsdf.inputs['Roughness'])
    bump(nt, bsdf, math_n(nt, 'ADD', punts, math_n(nt, 'MULTIPLY', n.outputs['Fac'], 0.6)), 0.35, 0.0012)
    return m


def mat_girgola():
    m, nt, bsdf = nou_mat('Girgola')
    bake = bake_attr(nt)
    grad = node(nt, 'ShaderNodeTexGradient', gradient_type='RADIAL')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Object'], grad.inputs['Vector'])
    linies = math_n(nt, 'SINE', math_n(nt, 'MULTIPLY', grad.outputs['Fac'], 520.0))
    l01 = math_n(nt, 'MULTIPLY', math_n(nt, 'ADD', linies, 1.0), 0.5)
    n = soroll(nt, 160.0, 4.0, 0.6, tc.outputs['Object'])
    col = mix(nt, n.outputs['Fac'], (0.40, 0.34, 0.28), (0.62, 0.55, 0.46))
    col = mix(nt, math_n(nt, 'MULTIPLY', l01, 0.25), col, (0.42, 0.37, 0.31))
    col = mix(nt, math_n(nt, 'MULTIPLY', bake, 0.55), col, (0.30, 0.18, 0.08))
    nt.links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.45
    bump(nt, bsdf, l01, 0.25, 0.0008)
    return m


def mat_ceba():
    m, nt, bsdf = nou_mat('Ceba')
    bake = bake_attr(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = soroll(nt, 140.0, 5.0, 0.6, tc.outputs['Object'])
    col = mix(nt, n.outputs['Fac'], (0.10, 0.03, 0.008), (0.34, 0.12, 0.03))
    col = mix(nt, math_n(nt, 'MULTIPLY', bake, 0.35), col, (0.08, 0.025, 0.006))
    nt.links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.16
    bsdf.inputs['Specular IOR Level'].default_value = 0.8
    bsdf.inputs['Subsurface Weight'].default_value = 0.35
    bsdf.inputs['Subsurface Radius'].default_value = (0.003, 0.0015, 0.0006)
    clapes = soroll(nt, 22.0, 3.0, 0.55, tc.outputs['Object'])
    alfa = ramp(nt, clapes.outputs['Fac'], [(0.40, (0, 0, 0)), (0.47, (1, 1, 1))])
    nt.links.new(alfa, bsdf.inputs['Alpha'])
    bump(nt, bsdf, n.outputs['Fac'], 0.4)
    return m


M = {
    'massa': mat_massa(),
    'ceba': mat_ceba(),
    'negra': mat_butifarra('Negra', (0.045, 0.02, 0.018), (0.60, 0.52, 0.45), (0.02, 0.01, 0.008)),
    'blanca': mat_butifarra('Blanca', (0.60, 0.42, 0.36), (0.90, 0.84, 0.78), (0.40, 0.26, 0.18)),
    'xamp': mat_simple('Xampinyo', (0.80, 0.72, 0.60), rough=0.5, var=0.08, escala=220.0, torrat=(0.42, 0.28, 0.16), f_torrat=0.7),
    'xamp_pell': mat_simple('XampinyoPell', (0.36, 0.24, 0.15), rough=0.5, var=0.1),
    'girgola': mat_girgola(),
    'cabra': mat_simple('Cabra', (0.97, 0.96, 0.92), rough=0.45, var=0.05, escala=90.0, torrat=(0.58, 0.33, 0.11), f_torrat=1.0, sss=0.3, bump_s=0.45),
    'cabra_pell': mat_simple('CabraPell', (0.85, 0.82, 0.74), rough=0.7, var=0.12, escala=260.0, bump_s=0.6),
    'grana': mat_simple('Grana', (0.93, 0.80, 0.50), rough=0.4, var=0.08, escala=200.0, torrat=(0.70, 0.45, 0.17), f_torrat=0.8, sss=0.35),
}


# ---------------------------------------------------------------- geometria
def mesh_ob(nom, bm, mat, smooth=True):
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = coll_link(bpy.data.objects.new(nom, me))
    if isinstance(mat, list):
        for mm in mat:
            ob.data.materials.append(mm)
    else:
        ob.data.materials.append(mat)
    return ob


def massa():
    perfil = [(0.0005, 0.0030), (0.06, 0.0033), (0.118, 0.0036), (0.128, 0.0050), (0.135, 0.0095),
              (0.141, 0.0150), (0.1475, 0.0172), (0.1525, 0.0150), (0.1558, 0.0095), (0.1565, 0.0040),
              (0.1538, 0.0003), (0.0005, 0.0)]
    bm = bmesh.new()
    seg = 192
    anells = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        anell = []
        for r, z in perfil:
            k = 1.0
            kz = 1.0
            if r > 0.11:
                p = Vector((math.cos(a) * 3.1, math.sin(a) * 3.1, 0.7))
                k = 1 + 0.026 * noise.noise(p) + 0.010 * noise.noise(p * 3.7)
                kz = 1 + 0.45 * noise.noise(p * 1.9 + Vector((4, 1, 2))) + 0.15 * noise.noise(p * 6.1)
            anell.append(bm.verts.new((math.cos(a) * r * k, math.sin(a) * r * k, z * kz)))
        anells.append(anell)
    for i in range(seg):
        a, b = anells[i], anells[(i + 1) % seg]
        for j in range(len(perfil) - 1):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_ob('Massa', bm, M['massa'])
    sub = ob.modifiers.new('Sub', 'SUBSURF')
    sub.levels, sub.render_levels = 1, 2
    return ob


def cilindre(nom, r, h, mat, seg=40, irreg=0.0, cup=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    if cup:
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6], cuts=2, use_grid_fill=True)
        for v in bm.verts:
            v.co.z += cup * ((v.co.x ** 2 + v.co.y ** 2) / (r * r))
    if irreg:
        s = random.random() * 100
        for v in bm.verts:
            a = math.atan2(v.co.y, v.co.x)
            k = 1 + irreg * noise.noise(Vector((math.cos(a) * 2 + s, math.sin(a) * 2, s)))
            v.co.x *= k
            v.co.y *= k
    ob = mesh_ob(nom, bm, mat)
    bv = ob.modifiers.new('Bv', 'BEVEL')
    bv.width, bv.segments = h * 0.3, 2
    ob.modifiers.new('Sub', 'SUBSURF').render_levels = 1
    return ob


def xampinyo(nom):
    pts = [(0.019 * math.cos(t), 0.006 + 0.0135 * math.sin(t)) for t in [math.pi * k / 20 for k in range(21)]]
    pts += [(-0.015, 0.0042), (-0.0057, 0.0038), (-0.005, -0.013), (-0.0018, -0.0148),
            (0.0018, -0.0148), (0.005, -0.013), (0.0057, 0.0038), (0.015, 0.0042)]
    obs = []
    for capa, (esc, z0, gruix, mat) in enumerate(((1.0, 0.0, 0.0024, M['xamp']), (1.06, -0.0004, 0.0018, M['xamp_pell']))):
        bm = bmesh.new()
        vs = [bm.verts.new((x * esc, y * esc - 0.001, z0)) for x, y in pts]
        f = bm.faces.new(vs)
        ext = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
            v.co.z += gruix
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = mesh_ob(nom + ('' if capa == 0 else '_pell'), bm, mat, smooth=False)
        bv = ob.modifiers.new('Bv', 'BEVEL')
        bv.width, bv.segments = 0.0007, 2
        obs.append(ob)
    obs[1].parent = obs[0]
    return obs[0]


def girgola(nom):
    bm = bmesh.new()
    files, cols = 10, 26
    obert = math.radians(random.uniform(110, 150))
    rmax = random.uniform(0.024, 0.030)
    seed = random.random() * 50
    grid = []
    for i in range(files + 1):
        r = 0.003 + (rmax - 0.003) * i / files
        fila = []
        for j in range(cols + 1):
            a = -obert / 2 + obert * j / cols
            rr = r * (1 + 0.12 * noise.noise(Vector((a * 2, seed, 0))) * (i / files))
            z = 0.0024 * (i / files) ** 1.4 * math.sin(a * 7 + seed) + 0.0012 * (i / files)
            fila.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, z)))
        grid.append(fila)
    for i in range(files):
        for j in range(cols):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    ob = mesh_ob(nom, bm, M['girgola'])
    so = ob.modifiers.new('So', 'SOLIDIFY')
    so.thickness = 0.0012
    ob.modifiers.new('Sub', 'SUBSURF').render_levels = 2
    return ob


def encenall(nom):
    bm = bmesh.new()
    llarg, ample = random.uniform(0.012, 0.021), random.uniform(0.005, 0.008)
    nx, ny = 8, 3
    corba = random.uniform(80, 160)
    grid = []
    for i in range(nx + 1):
        fila = []
        for j in range(ny + 1):
            x = -llarg / 2 + llarg * i / nx
            y = -ample / 2 + ample * j / ny
            z = (x * x) * corba + 0.0006 * math.sin(j)
            fila.append(bm.verts.new((x, y * (1 - 0.3 * abs(x) / llarg), z)))
        grid.append(fila)
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    ob = mesh_ob(nom, bm, M['grana'])
    so = ob.modifiers.new('So', 'SOLIDIFY')
    so.thickness = 0.0005
    return ob


def ceba_fil(nom):
    cu = bpy.data.curves.new(nom, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = random.uniform(0.0012, 0.0019)
    cu.bevel_resolution = 2
    sp = cu.splines.new('BEZIER')
    n = 4
    sp.bezier_points.add(n - 1)
    llarg = random.uniform(0.014, 0.034)
    curv = random.uniform(-2.4, 2.4)
    for k, bp in enumerate(sp.bezier_points):
        t = k / (n - 1)
        a = curv * t
        bp.co = (math.sin(a) * llarg * 0.6, (t - 0.5) * llarg, random.uniform(0, 0.0008))
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ob = coll_link(bpy.data.objects.new(nom, cu))
    ob.data.materials.append(M['ceba'])
    return ob


# ---------------------------------------------------------------- muntatge
pizza = coll_link(bpy.data.objects.new('Pizza', None))
base = massa()
base.parent = pizza

# confitat de ceba: capa i fils que s'escampen des del centre
ceba = coll_link(bpy.data.objects.new('Ceba', None))
ceba.parent = pizza
capa = cilindre('CebaCapa', 0.122, 0.0007, M['ceba'], seg=96, irreg=0.06)
capa.location = (0, 0, 0.0040)
capa.parent = ceba
tx = bpy.data.textures.new('CebaRelleu', 'CLOUDS')
tx.noise_scale = 0.012
sub = capa.modifiers.new('Sub2', 'SUBSURF'); sub.render_levels = 3; sub.subdivision_type = 'SIMPLE'
dp = capa.modifiers.new('Disp', 'DISPLACE'); dp.texture = tx; dp.strength = 0.0018; dp.mid_level = 0.3
for k in range(230):
    f = ceba_fil(f'CebaFil{k}')
    r = 0.118 * math.sqrt(random.random())
    a = random.random() * 2 * math.pi
    f.location = (math.cos(a) * r, math.sin(a) * r, 0.0047 + random.uniform(0, 0.0012))
    f.scale = (1, 1, 0.55)
    f.rotation_euler = (0, 0, random.random() * math.pi * 2)
    f.parent = ceba
ceba.scale = (0.001, 0.001, 0.001)
ceba.keyframe_insert('scale', frame=12)
ceba.scale = (1, 1, 1)
ceba.keyframe_insert('scale', frame=34)

posicions = []


def lloc(radi_obj, rmax=0.112, min_sep=1.0, intents=400):
    for _ in range(intents):
        r = rmax * math.sqrt(random.random())
        a = random.random() * 2 * math.pi
        p = Vector((math.cos(a) * r, math.sin(a) * r, 0))
        if all((p - q).length > (radi_obj + rq) * min_sep for q, rq in posicions):
            posicions.append((p, radi_obj))
            return p
    p = Vector((random.uniform(-0.08, 0.08), random.uniform(-0.08, 0.08), 0))
    return p


def caure(ob, pos, z, inici, durada=9, alcada=0.055):
    ob.parent = pizza
    rz = random.random() * math.pi * 2
    ob.scale = (0, 0, 0)
    ob.keyframe_insert('scale', frame=inici - 1)
    ob.scale = (1, 1, 1)
    ob.keyframe_insert('scale', frame=inici)
    ob.location = (pos.x, pos.y, z + alcada)
    ob.rotation_euler = (random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), rz - 0.6)
    ob.keyframe_insert('location', frame=inici)
    ob.keyframe_insert('rotation_euler', frame=inici)
    ob.location = (pos.x, pos.y, z)
    ob.rotation_euler = (random.uniform(-0.04, 0.04), random.uniform(-0.04, 0.04), rz)
    ob.keyframe_insert('location', frame=inici + durada)
    ob.keyframe_insert('rotation_euler', frame=inici + durada)
    if ob.animation_data and ob.animation_data.action:
        for fc in _fcurves(ob.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = 'CUBIC' if False else 'QUAD'
                kp.easing = 'EASE_OUT'


def _fcurves(action):
    try:
        return list(action.fcurves)
    except AttributeError:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
        return out


def esglaonat(n, a, b):
    return [int(a + (b - a) * k / max(1, n - 1)) for k in range(n)]


# butifarres negra i blanca (del perol de Cal Tomàs de Llania)
ord_b = list(range(17))
random.shuffle(ord_b)
temps_b = esglaonat(17, 36, 60)
for k in range(17):
    negra = k < 9
    r = random.uniform(0.0150, 0.0185)
    ob = cilindre(f'Butifarra{k}', r, 0.0045, M['negra' if negra else 'blanca'], irreg=0.04, cup=0.0026)
    p = lloc(r)
    caure(ob, p, 0.0046 + 0.0024, temps_b[ord_b[k]])

# gírgoles i xampinyons
ord_m = list(range(16))
random.shuffle(ord_m)
temps_m = esglaonat(16, 58, 82)
for k in range(16):
    if k < 7:
        ob = girgola(f'Girgola{k}')
        p = lloc(0.017, min_sep=0.85)
        z = 0.0062
    else:
        ob = xampinyo(f'Xampinyo{k}')
        p = lloc(0.014, min_sep=0.85)
        z = 0.0058
    caure(ob, p, z, temps_m[ord_m[k]])

# formatge de cabra
temps_c = esglaonat(7, 82, 98)
formatges = []
for k in range(7):
    ob = cilindre(f'Cabra{k}', 0.019, 0.0085, [M['cabra'], M['cabra_pell']], seg=48, irreg=0.025)
    # pell als costats: material 2 a les cares laterals
    for pol in ob.data.polygons:
        pol.material_index = 0 if abs(pol.normal.z) > 0.5 else 1
    p = lloc(0.019, min_sep=0.75)
    caure(ob, p, 0.0046 + 0.0062, temps_c[k])
    formatges.append(ob)

# grana padano per sobre
temps_g = esglaonat(40, 98, 112)
random.shuffle(temps_g)
for k in range(40):
    ob = encenall(f'Grana{k}')
    r = 0.11 * math.sqrt(random.random())
    a = random.random() * 2 * math.pi
    p = Vector((math.cos(a) * r, math.sin(a) * r, 0))
    caure(ob, p, 0.0125 + random.uniform(0, 0.003), temps_g[k], durada=7, alcada=0.04)

# al forn: el formatge es fon una mica i el grana s'abaixa
for ob in formatges:
    ob.scale = (1, 1, 1)
    ob.keyframe_insert('scale', frame=114)
    ob.scale = (1.24, 1.24, 0.42)
    ob.keyframe_insert('scale', frame=146)
for ob in [o for o in sc.objects if o.name.startswith('Grana')]:
    ob.keyframe_insert('scale', frame=114)
    ob.scale = (1.0, 1.0, 0.6)
    ob.keyframe_insert('scale', frame=146)

# gir suau de tota la pizza
pizza.rotation_euler = (0, 0, 0)
pizza.keyframe_insert('rotation_euler', frame=1)
pizza.rotation_euler = (0, 0, math.radians(-50))
pizza.keyframe_insert('rotation_euler', frame=FRAMES)
for fc in _fcurves(pizza.animation_data.action):
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'

# terra que només rep l'ombra
bpy.ops.mesh.primitive_plane_add(size=1.4, location=(0, 0, -0.0003))
terra = bpy.context.active_object
terra.is_shadow_catcher = True

# ---------------------------------------------------------------- càmera i llums
cam_d = bpy.data.cameras.new('Cam')
cam_d.lens = 70
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 4.0
cam = coll_link(bpy.data.objects.new('Cam', cam_d))
inc = math.radians(30)
D = 0.80
cam.location = (0, -D * math.sin(inc), D * math.cos(inc))
cam.rotation_euler = (inc, 0, 0)
sc.camera = cam
cam_d.dof.focus_distance = D


def llum(nom, loc, mida, energia, color):
    d = bpy.data.lights.new(nom, 'AREA')
    d.size = mida
    d.energy = energia
    d.color = color
    ob = coll_link(bpy.data.objects.new(nom, d))
    ob.location = loc
    direc = Vector((0, 0, 0.01)) - Vector(loc)
    ob.rotation_euler = direc.to_track_quat('-Z', 'Y').to_euler()
    return ob


llum('Clau', (-0.75, -0.25, 0.50), 0.45, 16, (1.0, 0.78, 0.55))
llum('Contra', (0.45, 0.70, 0.28), 0.30, 11, (1.0, 0.60, 0.30))
llum('Farciment', (0.7, -0.6, 0.7), 1.0, 2.5, (0.82, 0.86, 1.0))

# ---------------------------------------------------------------- render
if TEST:
    for f in (1, 30, 62, 100, 150):
        sc.frame_set(f)
        sc.render.filepath = f'{OUT}/test_{f:03d}.png'
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = f'{OUT}/f_'
    bpy.ops.render.render(animation=True)
