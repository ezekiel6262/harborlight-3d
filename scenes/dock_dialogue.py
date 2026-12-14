# Dialogue scene: Wren and Maro (original characters) talk under a gas lamp on the night dock.
# Lip-sync: Rhubarb mouth cues (audio/lines/*.json) -> MakeHuman CC0 visemes. Voices: audio/lines/*.wav.
# Build:  blender -b -P scenes/dock_dialogue.py -- [--test]      -> build/dock_dialogue.blend
# Render: blender -b -P render.py -- --scene dock_dialogue ...   (see README)
import bpy, math, random, sys, json, os
from mathutils import Vector, Quaternion

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TEST = '--test' in argv
bpy.ops.wm.read_factory_settings(use_empty=True)
from harborlight import world_dock, chars
sc = bpy.context.scene
FPS = 24
sc.render.fps = FPS
world_dock.build_world(sc)

R = math.radians
X_, Y_, Z_ = (1, 0, 0), (0, 1, 0), (0, 0, 1)
AUD = os.path.join(ROOT, 'audio', 'lines')
DLG = json.load(open(os.path.join(AUD, 'dialogue.json')))   # edit this file to change lines, timing and cuts
LINES = [(l['clip'], l['speaker'], l['start']) for l in DLG['lines']]
TOTAL = DLG['duration']
sc.frame_start, sc.frame_end = 1, int(TOTAL * FPS)

# ---------------------------------------------------------------- characters
POS = {'wren': Vector((-0.7, 7.0, 0)), 'maro': Vector((0.55, 7.55, 0))}
cast = {}
for name, fn in (('wren', chars.make_wren), ('maro', chars.make_maro)):
    body, rig, objs = fn()
    other = POS['maro' if name == 'wren' else 'wren']
    d = (other - POS[name]).normalized()
    rig.location = POS[name]; rig.rotation_euler = (0, 0, math.atan2(d.x, -d.y))   # characters face -Y at rest
    cast[name] = dict(body=body, rig=rig, objs=objs)
bpy.context.view_layer.update()

def head_pos(name, up=0.09):
    rig = cast[name]['rig']
    return rig.matrix_world @ (rig.data.bones['head'].head_local + Vector((0, 0, up)))

# ---------------------------------------------------------------- face: viseme mapping for Rhubarb shapes
VIS = {'A': {'p_b_m_21': 1.0},
       'B': {'k_g_ng_20': 0.55, 's_z_15': 0.45},
       'C': {'ey_eh_uh_04': 0.9},
       'D': {'aa_02': 0.8},
       'E': {'ao_03': 0.55, 'er_05': 0.35},
       'F': {'w_uw_07': 0.85},
       'G': {'f_v_18': 1.0},
       'H': {'l_14': 0.9},
       'X': {}}
VIS_KEYS = sorted({k for v in VIS.values() for k in v})
BASE_EXPR = {'maro': {'browDownLeft': 0.3, 'browDownRight': 0.3, 'mouthPressLeft': 0.15, 'mouthPressRight': 0.15},
             'wren': {'browDownLeft': 0.12, 'browDownRight': 0.12, 'eyeSquintLeft': 0.15, 'eyeSquintRight': 0.15}}
LEAD = 0.04   # mouth shapes lead the sound slightly, as in real speech perception
BLEND = 0.06  # crossfade between mouth shapes

cues = {'wren': [], 'maro': []}
for clip, who, t0 in LINES:
    for c in json.load(open(f'{AUD}/{clip}.json'))['mouthCues']:
        cues[who].append((t0 + c['start'] - LEAD, t0 + c['end'] - LEAD, c['value']))

def mouth_at(who, t):
    """Weights of viseme keys at time t, crossfading from the previous cue."""
    cl = cues[who]
    for i, (a, b, v) in enumerate(cl):
        if a <= t < b:
            cur = VIS[v]
            prev = VIS[cl[i - 1][2]] if i > 0 and abs(cl[i - 1][1] - a) < 1e-3 else {}
            k = min(1.0, (t - a) / BLEND)
            return {n: k * cur.get(n, 0) + (1 - k) * prev.get(n, 0) for n in VIS_KEYS}, True
    return {n: 0.0 for n in VIS_KEYS}, False

def speaking(who, t, pad=0.15):
    return any(w == who and t0 - pad <= t <= t0 + json.load(open(f'{AUD}/{c}.json'))['metadata']['duration'] + pad
               for c, w, t0 in LINES)

random.seed(11)
blinks = {}
for who in cast:
    t, bl = random.uniform(0.3, 1.5), []
    while t < TOTAL:
        bl.append(t); t += random.uniform(2.2, 4.8)
    blinks[who] = bl

def blink_at(who, t):
    for b in blinks[who]:
        if b - 0.05 <= t <= b + 0.16:
            x = (t - (b - 0.05)) / 0.21
            return math.sin(math.pi * min(1, x * 1.6)) if x < 0.31 else max(0.0, 1 - (x - 0.31) / 0.69)
    return 0.0

def key_face(who, f, vals):
    for o in cast[who]['objs']:
        if o.type != 'MESH' or not o.data.shape_keys:
            continue
        kb = o.data.shape_keys.key_blocks
        for n, v in vals.items():
            if n in kb:
                kb[n].value = v; kb[n].keyframe_insert('value', frame=f)

# ---------------------------------------------------------------- body: standing idle, eyes on the other person
def setup_pose(who):
    rig = cast[who]['rig']; pb = rig.pose.bones
    for b in pb: b.rotation_mode = 'QUATERNION'
    arm_down, fore_rest = {}, {}
    for s in 'LR':
        b = rig.data.bones[f'upperarm02.{s}']; d = (b.tail_local - b.head_local).normalized()
        arm_down[s] = math.atan2(abs(d.x), -d.z) - R(8)
        d = (rig.data.bones[f'lowerarm02.{s}'].tail_local - rig.data.bones[f'lowerarm01.{s}'].head_local).normalized()
        fore_rest[s] = math.atan2(-d.y, abs(d.x))
    # eyes track an empty at the other person's face
    tgt = bpy.data.objects.new(f'{who}_look', None); bpy.context.collection.objects.link(tgt)
    tgt.location = head_pos('maro' if who == 'wren' else 'wren', 0.07)
    for s in 'LR':
        bn = f'eye.{s}'
        if bn in pb:
            c = pb[bn].constraints.new('DAMPED_TRACK'); c.target = tgt; c.track_axis = 'TRACK_Y'
    return pb, arm_down, fore_rest

def set_rot(rig, bone, *rots):
    q = Quaternion()
    m = rig.data.bones[bone].matrix_local.to_3x3().inverted()
    for axis, ang in rots:
        q = Quaternion((m @ Vector(axis)).normalized(), ang) @ q
    rig.pose.bones[bone].rotation_quaternion = q

poses = {who: setup_pose(who) for who in cast}
PH = {'wren': 0.0, 'maro': 1.7}
for f in range(sc.frame_start, sc.frame_end + 1):
    t = (f - 1) / FPS
    for who, c in cast.items():
        rig = c['rig']; pb, arm_down, fore_rest = poses[who]; ph = PH[who]
        talk = speaking(who, t)
        br = math.sin(2 * math.pi * t / (3.6 if who == 'maro' else 3.0) + ph)          # breathing
        sway = math.sin(2 * math.pi * t / 7.0 + ph)                                        # slow weight shift
        n1 = math.sin(2 * math.pi * t * 0.37 + ph) + 0.5 * math.sin(2 * math.pi * t * 0.83 + 2 * ph)
        n2 = math.sin(2 * math.pi * t * 0.29 + 1.3 * ph) + 0.5 * math.sin(2 * math.pi * t * 0.71 + ph)
        amp = 1.0 if talk else 0.45
        set_rot(rig, 'root', (Z_, R(1.2) * sway), (Y_, R(1.0) * sway))
        set_rot(rig, 'spine05', (X_, -R(0.8) * br))
        set_rot(rig, 'spine03', (X_, -R(0.6) * br), (Z_, -R(0.8) * sway))
        set_rot(rig, 'spine01', (X_, -R(0.5) * br + (R(2.5) if who == 'maro' else R(-1))))   # Maro leans in a touch
        set_rot(rig, 'neck01', (X_, R(1.5) * amp * n1 + (R(2) if who == 'maro' else R(-3))), (Z_, R(1.8) * amp * n2))
        set_rot(rig, 'head', (X_, R(1.2) * amp * n2), (Y_, R(1.2) * amp * n1))
        for s, side in (('L', 1), ('R', -1)):
            set_rot(rig, f'upperleg01.{s}', (Y_, side * R(2.0)), (X_, R(0.8) * sway * side))
            set_rot(rig, f'foot.{s}', (Y_, -side * R(2.0)))
            gest = (R(6) * max(0.0, n1) if (talk and s == 'R') else 0.0)                  # small talking-hand lift
            set_rot(rig, f'upperarm01.{s}', (Y_, side * arm_down[s]), (X_, R(3) + R(0.6) * br + gest))
            set_rot(rig, f'lowerarm01.{s}', (Z_, side * (fore_rest[s] - R(16) - 2.2 * gest)))
            for fi in range(1, 6):
                for seg in (1, 2, 3):
                    bn = f'finger{fi}-{seg}.{s}'
                    if bn in pb: set_rot(rig, bn, (Y_, side * R(26 if fi > 1 else 8)))
        for b in pb: b.keyframe_insert('rotation_quaternion', frame=f)
        # face
        m, active = mouth_at(who, t)
        vals = dict(m)
        bk = blink_at(who, t)
        vals['eyeBlinkLeft'] = vals['eyeBlinkRight'] = bk
        for n, v in BASE_EXPR[who].items(): vals[n] = v
        if talk:   # brows lift a little with emphasis while speaking
            vals['browInnerUp'] = 0.18 * max(0.0, n1)
        else:
            vals['browInnerUp'] = 0.0
        key_face(who, f, vals)

# ---------------------------------------------------------------- practical light on the faces (motivated by the lamp)
def area(name, energy, color, loc, look_at, size):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.color = color; l.size = size
    o = bpy.data.objects.new(name, l); o.location = loc; bpy.context.collection.objects.link(o)
    o.rotation_euler = (Vector(look_at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
hw, hm = head_pos('wren', 0.06), head_pos('maro', 0.06)
u = (hm - hw); u.z = 0; u.normalize()          # Wren -> Maro
nrm = Vector((-u.y, u.x, 0))                    # perpendicular, toward the far end of the street
mid = (head_pos('wren') + head_pos('maro')) / 2
area('lamp_fill', 70, (1.0, 0.66, 0.38), (-1.9, 7.3, 2.6), mid, 1.0)
area('wren_key', 45, (1.0, 0.82, 0.66), hw + u * 1.1 - nrm * 0.9 + Vector((0, 0, 0.35)), hw, 0.8)
area('cold_rim', 160, (0.45, 0.85, 1.0), (1.8, 10.5, 2.6), mid, 1.5)

# ---------------------------------------------------------------- cameras + cuts
def camera(name, loc, look, lens, fstop, drop=0.0):
    cd = bpy.data.cameras.new(name); co = bpy.data.objects.new(name, cd); bpy.context.collection.objects.link(co)
    co.location = loc
    cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
    focus = bpy.data.objects.new(name + '_focus', None); bpy.context.collection.objects.link(focus); focus.location = look
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_object = focus
    aim = bpy.data.objects.new(name + '_aim', None); bpy.context.collection.objects.link(aim); aim.location = Vector(look) - Vector((0, 0, drop))
    tr = co.constraints.new('TRACK_TO'); tr.target = aim; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    return co, focus

cams = {
    'wide': camera('cam_wide', Vector((0.25, 3.7, 1.45)), (hw + hm) / 2 - Vector((0, 0, 0.25)), 32, 2.8),
    'wren': camera('cam_wren', hm + u * 0.55 - nrm * 0.62 + Vector((0, 0, -0.22)), hw, 75, 1.7, drop=0.1),
    'maro': camera('cam_maro', hw - u * 0.7 + nrm * 0.45 + Vector((0, 0, -0.12)), hm, 70, 1.8, drop=0.08),
}
# gentle handheld drift + slow push-in on each close-up
for key, (co, focus) in cams.items():
    base = co.location.copy()
    look = focus.location
    for f in range(sc.frame_start, sc.frame_end + 1, 2):
        t = (f - 1) / FPS
        push = (look - base).normalized() * (0.012 * t if key != 'wide' else 0.0)
        co.location = base + push + Vector((0.006 * math.sin(1.3 * t), 0.005 * math.sin(0.9 * t + 1), 0.004 * math.sin(1.7 * t + 2)))
        co.keyframe_insert('location', frame=f)
CUTS = [tuple(c) for c in DLG['cuts']]
sc.camera = cams['wide'][0]
for t, key in CUTS:
    mk = sc.timeline_markers.new(key, frame=int(round(t * FPS)) + 1); mk.camera = cams[key][0]

r = world_dock.setup_render(sc, TEST)
r.filepath = os.path.join(ROOT, 'renders', 'dock_dialogue', 'frames', 'f_')
if TEST:
    r.resolution_x, r.resolution_y = 540, 960
os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'build', 'dock_dialogue.blend'))
print('SCENE OK', sc.frame_end)
