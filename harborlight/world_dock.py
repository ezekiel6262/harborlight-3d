"""The night dock set: wet cobblestones, brick warehouse wall, gas lamps, pier, fog, far skyline.
All textures, HDRI and props are Poly Haven CC0 (downloaded by setup/setup.py into assets/)."""
import bpy, math, random, os
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'assets')
sc = None

# ---------------------------------------------------------------- helpers
def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']

def simple(name, color, rough=0.6, metal=0.0, sss=0.0, emit=None, strength=0.0):
    m, N, L, P = node_mat(name)
    P.inputs['Base Color'].default_value = (*color, 1)
    P.inputs['Roughness'].default_value = rough
    P.inputs['Metallic'].default_value = metal
    if sss:
        P.inputs['Subsurface Weight'].default_value = sss
        P.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
        P.inputs['Subsurface Scale'].default_value = 0.01
    if emit:
        P.inputs['Emission Color'].default_value = (*emit, 1)
        P.inputs['Emission Strength'].default_value = strength
    return m

def fabric(name, color, rough=0.9, bump_scale=60.0, bump=0.25):
    m, N, L, P = node_mat(name)
    P.inputs['Base Color'].default_value = (*color, 1)
    P.inputs['Roughness'].default_value = rough
    P.inputs['Sheen Weight'].default_value = 0.4
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump_scale; n.inputs['Detail'].default_value = 8
    b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = 0.002
    L.new(n.outputs['Fac'], b.inputs['Height']); L.new(b.outputs['Normal'], P.inputs['Normal'])
    return m

def pbr(name, tex, scale=0.5, wet=False, rough_mul=1.0, bump=0.6):
    """Poly Haven texture set, mapped in object-space metres."""
    m, N, L, P = node_mat(name)
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(k, color=True):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{A}/tex/{tex}/{k}.jpg')
        t.projection = 'BOX'; t.projection_blend = 0.2
        if not color: t.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    d, r, nm, ds = img('diff'), img('rough', False), img('nor', False), img('disp', False)
    nmap = N.new('ShaderNodeNormalMap'); L.new(nm.outputs['Color'], nmap.inputs['Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.02
    L.new(ds.outputs['Color'], bp.inputs['Height']); L.new(nmap.outputs['Normal'], bp.inputs['Normal'])
    rm = N.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.inputs[1].default_value = rough_mul
    L.new(r.outputs['Color'], rm.inputs[0])
    if not wet:
        L.new(d.outputs['Color'], P.inputs['Base Color']); L.new(rm.outputs[0], P.inputs['Roughness'])
        L.new(bp.outputs['Normal'], P.inputs['Normal']); return m
    # puddles: low-frequency noise -> mask; puddles are dark, mirror-like and flat
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 3
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.6; cr.color_ramp.elements[1].position = 0.64
    L.new(nz.outputs['Fac'], cr.inputs['Fac'])
    # also let the displacement map fill the gaps between stones with water
    gap = N.new('ShaderNodeMath'); gap.operation = 'LESS_THAN'; gap.inputs[1].default_value = 0.12
    L.new(ds.outputs['Color'], gap.inputs[0])
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(cr.outputs['Color'], mx.inputs[0]); L.new(gap.outputs[0], mx.inputs[1])
    dark = N.new('ShaderNodeMix'); dark.data_type = 'RGBA'
    L.new(mx.outputs[0], dark.inputs['Factor']); L.new(d.outputs['Color'], dark.inputs[6])
    dm = N.new('ShaderNodeMix'); dm.data_type = 'RGBA'; dm.blend_type = 'MULTIPLY'; dm.inputs['Factor'].default_value = 1
    L.new(d.outputs['Color'], dm.inputs[6]); dm.inputs[7].default_value = (0.25, 0.25, 0.27, 1)
    L.new(dm.outputs[2], dark.inputs[7]); L.new(dark.outputs[2], P.inputs['Base Color'])
    rr = N.new('ShaderNodeMix'); rr.data_type = 'FLOAT'
    L.new(mx.outputs[0], rr.inputs['Factor']); L.new(rm.outputs[0], rr.inputs[2]); rr.inputs[3].default_value = 0.02
    L.new(rr.outputs[0], P.inputs['Roughness'])
    bs = N.new('ShaderNodeMath'); bs.operation = 'SUBTRACT'; bs.inputs[0].default_value = 1.0
    L.new(mx.outputs[0], bs.inputs[1]); L.new(bs.outputs[0], bp.inputs['Strength'])
    P.inputs['Coat Weight'].default_value = 0.35; P.inputs['Coat Roughness'].default_value = 0.05
    L.new(bp.outputs['Normal'], P.inputs['Normal'])
    return m

def add(obj, mat=None, smooth=True):
    bpy.context.collection.objects.link(obj) if obj.name not in bpy.context.collection.objects else None
    if mat: obj.data.materials.append(mat)
    if smooth and obj.type == 'MESH':
        for p in obj.data.polygons: p.use_smooth = True
    return obj

def prim(kind, mat=None, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), subsurf=0, **kw):
    getattr(bpy.ops.mesh, f'primitive_{kind}_add')(location=loc, rotation=rot, **kw)
    o = bpy.context.active_object; o.scale = scale
    if mat: o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    if subsurf:
        m = o.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = subsurf
    return o

def bake(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o

def import_gltf(name, loc, rot_z=0.0, scale=1.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{A}/models/{name}/{name}.gltf')
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name + '_root', None); bpy.context.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.location = loc; root.rotation_euler.z = rot_z; root.scale = (scale,) * 3
    return root, new



def build_world(scene):
    """Build the dock set into `scene`."""
    global sc
    sc = scene
    random.seed(7)
    # ---------------------------------------------------------------- world: dock street at night
    ground = bake(prim('plane', pbr('wet_cobble', 'cobblestone_01', 0.55, wet=True), loc=(0, 14, 0), scale=(3.2, 24, 1)))
    wall = bake(prim('plane', pbr('brick', 'brick_wall_02', 0.9, rough_mul=0.9), loc=(-3.2, 14, 4), rot=(math.pi / 2, 0, math.pi / 2), scale=(24, 4, 1)))
    # wet streaks low on the wall: a dark, glossy skirt
    skirt = prim('plane', simple('wall_wet', (0.03, 0.03, 0.035), 0.12), loc=(-3.19, 14, 0.25), rot=(math.pi / 2, 0, math.pi / 2), scale=(24, 0.25, 1))
    # pier planks on the right, then black water
    pier = bake(prim('plane', pbr('planks', 'brown_planks_05', 0.6, rough_mul=0.6), loc=(3.6, 14, 0.01), scale=(0.8, 24, 1)))
    water_m, N, L, P = node_mat('water')
    P.inputs['Base Color'].default_value = (0.005, 0.012, 0.015, 1); P.inputs['Roughness'].default_value = 0.04
    wn = N.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 3.0; wn.inputs['Detail'].default_value = 4
    wb = N.new('ShaderNodeBump'); wb.inputs['Strength'].default_value = 0.25
    L.new(wn.outputs['Fac'], wb.inputs['Height']); L.new(wb.outputs['Normal'], P.inputs['Normal'])
    prim('plane', water_m, loc=(30, 14, -0.7), scale=(26, 60, 1))
    # pier face + iron bollards
    prim('cube', simple('pier_face', (0.04, 0.03, 0.025), 0.8), loc=(4.4, 14, -0.35), scale=(0.02, 24, 0.37))
    iron = simple('iron', (0.02, 0.02, 0.022), 0.35, metal=0.9)
    for y in [3.5, 9.5, 15.5, 21.5]:
        prim('cylinder', iron, loc=(4.1, y, 0.25), scale=(0.13, 0.13, 0.25), vertices=24)
        prim('uv_sphere', iron, loc=(4.1, y, 0.5), scale=(0.15, 0.15, 0.07))

    # lit windows in the warehouse wall (warm, some dim)
    for i, y in enumerate([2.5, 6.0, 9.5, 13.0, 16.5, 20.0, 23.5]):
        on = i % 3 != 1
        em = simple(f'win{i}', (0.05, 0.04, 0.03), 0.3, emit=(1.0, 0.55, 0.22), strength=(6 if on else 0.4))
        prim('plane', em, loc=(-3.15, y, 3.6), rot=(math.pi / 2, 0, math.pi / 2), scale=(0.55, 0.75, 1))
        prim('cube', simple('frame', (0.02, 0.015, 0.012), 0.7), loc=(-3.19, y, 3.6), scale=(0.02, 0.63, 0.83))

    # props (Poly Haven CC0)
    import_gltf('wooden_barrels_01', (-2.0, 6.0, 0), rot_z=1.4, scale=0.75)
    import_gltf('wooden_crate_01', (-2.6, 11.0, 0), rot_z=0.2)
    import_gltf('wooden_crate_01', (-2.55, 11.1, 0.35), rot_z=-0.15)
    import_gltf('old_military_crate', (-2.5, 12.6, 0), rot_z=1.57)
    import_gltf('barrel_03', (3.4, 4.2, 0.01), rot_z=0.5)
    import_gltf('barrel_03', (3.5, 17.0, 0.01), rot_z=1.2)

    # street lamps: emissive bulb + warm point light + downward spot
    bulb_m = None
    for i, y in enumerate([1.0, 7.5, 14.0, 20.5]):
        root, objs = import_gltf('street_lamp_01', (-2.5, y, 0), rot_z=0)
        for o in objs:
            for slot in getattr(o, 'material_slots', []):
                if slot.material and 'bulb' in slot.material.name:
                    P = slot.material.node_tree.nodes.get('Principled BSDF')
                    P.inputs['Emission Color'].default_value = (1.0, 0.6, 0.28, 1); P.inputs['Emission Strength'].default_value = 40
        pl = bpy.data.lights.new(f'lamp{i}', 'POINT'); pl.energy = 220; pl.color = (1.0, 0.62, 0.32); pl.shadow_soft_size = 0.12
        po = bpy.data.objects.new(f'lamp{i}', pl); po.location = (-2.5, y, 3.55); bpy.context.collection.objects.link(po)
        sp = bpy.data.lights.new(f'spot{i}', 'SPOT'); sp.energy = 700; sp.color = (1.0, 0.6, 0.3); sp.spot_size = 1.5; sp.spot_blend = 0.8; sp.shadow_soft_size = 0.15
        so = bpy.data.objects.new(f'spot{i}', sp); so.location = (-2.4, y, 3.45); bpy.context.collection.objects.link(so)

    # cold teal moonlight from behind (rim) + distant harbour lights for bokeh
    moon = bpy.data.lights.new('moon', 'SUN'); moon.energy = 0.35; moon.color = (0.55, 0.85, 1.0); moon.angle = 0.05
    mo = bpy.data.objects.new('moon', moon); mo.rotation_euler = (math.radians(-60), math.radians(10), math.radians(15)); bpy.context.collection.objects.link(mo)
    rim = bpy.data.lights.new('rim', 'AREA'); rim.energy = 900; rim.color = (0.4, 0.85, 0.95); rim.size = 3
    ro = bpy.data.objects.new('rim', rim); ro.location = (1.5, 24, 3); ro.rotation_euler = (math.radians(-75), 0, math.radians(180)); bpy.context.collection.objects.link(ro)
    for i in range(22):
        c = random.choice([(1, 0.55, 0.2), (1, 0.7, 0.4), (0.4, 0.9, 1.0)])
        prim('uv_sphere', simple(f'far{i}', (0, 0, 0), emit=c, strength=random.uniform(15, 50)),
             loc=(random.uniform(14, 40), random.uniform(5, 45), random.uniform(0.5, 6)), scale=(0.08,) * 3, segments=12, ring_count=8)

    # far skyline across the water + end of the street: dark block warehouses with a few lit windows
    dark = simple('far_bldg', (0.012, 0.014, 0.016), 0.9)
    for i in range(9):
        x, y = random.uniform(13, 32), 6 + i * 4.5 + random.uniform(-1, 1)
        w_, d_, h_ = random.uniform(2, 5), random.uniform(2, 4), random.uniform(5, 13)
        prim('cube', dark, loc=(x, y, h_ / 2), scale=(d_ / 2, w_ / 2, h_ / 2))
        for k in range(random.randint(1, 4)):
            prim('plane', simple(f'fw{i}{k}', (0, 0, 0), emit=(1, 0.6, 0.3), strength=random.uniform(3, 8)),
                 loc=(x - d_ / 2 - 0.02, y + random.uniform(-w_ / 3, w_ / 3), random.uniform(1.5, h_ - 1)), rot=(math.pi / 2, 0, math.pi / 2), scale=(0.3, 0.4, 1))
    prim('cube', dark, loc=(-1.5, 38, 7), scale=(4, 1, 7))
    prim('cube', dark, loc=(3.0, 36, 4.5), scale=(1.5, 1, 4.5))
    # a crane silhouette on the far quay
    prim('cube', dark, loc=(18, 26, 9), scale=(0.25, 0.25, 9)); prim('cube', dark, loc=(14.5, 26, 17.6), scale=(6, 0.2, 0.25))

    # world: Poly Haven night HDRI, very dim
    w = bpy.data.worlds.new('night'); sc.world = w; w.use_nodes = True
    WN, WL = w.node_tree.nodes, w.node_tree.links
    env = WN.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{A}/hdri/street_night_2k.hdr')
    WN['Background'].inputs['Strength'].default_value = 0.12
    WL.new(env.outputs['Color'], WN['Background'].inputs['Color'])
    lp = WN.new('ShaderNodeLightPath'); haze = WN.new('ShaderNodeBackground')
    haze.inputs['Color'].default_value = (0.02, 0.045, 0.05, 1); haze.inputs['Strength'].default_value = 1.0
    mix = WN.new('ShaderNodeMixShader')
    WL.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac']); WL.new(WN['Background'].outputs[0], mix.inputs[1]); WL.new(haze.outputs[0], mix.inputs[2])
    WL.new(mix.outputs[0], WN['World Output'].inputs['Surface'])
    w.mist_settings.start = 3.0; w.mist_settings.depth = 34.0; w.mist_settings.falloff = 'QUADRATIC'


def setup_render(scene, test=False):
    """Cycles settings + painted-cinematic compositor (fog from mist pass, glow, grade, lens)."""
    sc = scene
    TEST = test

    r = sc.render
    r.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    r.resolution_x, r.resolution_y = (540, 960) if TEST else (720, 1280)
    sc.cycles.samples = 24 if TEST else 32
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 4
    sc.cycles.blur_glossy = 1.0; sc.cycles.sample_clamp_indirect = 6
    r.use_motion_blur = True; r.motion_blur_shutter = 0.5
    r.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_layers[0].use_pass_mist = True
    r.image_settings.file_format = 'PNG'

    sc.use_nodes = True
    T_ = sc.node_tree; TN, TL = T_.nodes, T_.links
    for n in list(TN): TN.remove(n)
    rl = TN.new('CompositorNodeRLayers'); out = TN.new('CompositorNodeComposite')
    glare = TN.new('CompositorNodeGlare'); glare.glare_type = 'FOG_GLOW'
    for k, v in (('threshold', 0.9), ('size', 8), ('quality', 'MEDIUM')):
        try: setattr(glare, k, v)
        except Exception: pass
    for k, v in (('Threshold', 0.9), ('Strength', 0.6), ('Size', 0.7)):
        if k in glare.inputs: glare.inputs[k].default_value = v
    ramp = TN.new('CompositorNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1)
    fog = TN.new('CompositorNodeMixRGB'); fog.inputs[2].default_value = (0.045, 0.09, 0.1, 1)
    grade = TN.new('CompositorNodeColorBalance'); grade.correction_method = 'LIFT_GAMMA_GAIN'
    grade.lift = (0.97, 1.0, 1.03); grade.gain = (1.06, 1.0, 0.92)
    lens = TN.new('CompositorNodeLensdist')
    for k, v in (('Dispersion', 0.012), ('Distortion', -0.01), ('Distort', -0.01)):
        if k in lens.inputs: lens.inputs[k].default_value = v
    TL.new(rl.outputs['Image'], glare.inputs['Image'])
    TL.new(rl.outputs['Mist'], ramp.inputs['Fac'])
    TL.new(ramp.outputs['Image'], fog.inputs['Fac']); TL.new(glare.outputs['Image'], fog.inputs[1])
    TL.new(fog.outputs['Image'], grade.inputs['Image']); TL.new(grade.outputs['Image'], lens.inputs['Image'])
    TL.new(lens.outputs['Image'], out.inputs['Image'])


    return r
