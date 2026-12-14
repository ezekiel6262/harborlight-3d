# Render a built scene on this computer, using the GPU when there is one.
#
#   blender -b build/dock_dialogue.blend -P render.py -- [options]
#
# Options:
#   --engine cycles|eevee     cycles = most realistic (default); eevee = real-time look, ~10-50x faster on a GPU
#   --quality preview|final   preview = 540x960, fewer samples;  final = 1080x1920 (default)
#   --device auto|cpu         auto = use the GPU if Blender finds one (default)
#   --frames A B              only render frames A..B (e.g. to resume or to test)
#   --still N                 render a single frame N to renders/<scene>/still_N.png
import bpy, os, sys, time

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def opt(name, default, n=1):
    if name in argv:
        i = argv.index(name)
        return argv[i + 1] if n == 1 else argv[i + 1:i + 1 + n]
    return default

engine = opt('--engine', 'cycles')
quality = opt('--quality', 'final')
device = opt('--device', 'auto')
frames = opt('--frames', None, 2)
still = opt('--still', None)

ROOT = os.path.dirname(os.path.abspath(__file__))
sc = bpy.context.scene
r = sc.render
scene_name = os.path.splitext(os.path.basename(bpy.data.filepath))[0] or 'scene'
out_dir = os.path.join(ROOT, 'renders', scene_name)
os.makedirs(os.path.join(out_dir, 'frames'), exist_ok=True)

# ---- resolution / samples
if quality == 'preview':
    r.resolution_x, r.resolution_y = 540, 960
    sc.cycles.samples = 16
else:
    r.resolution_x, r.resolution_y = 1080, 1920
    sc.cycles.samples = 48
r.resolution_percentage = 100

# ---- engine + device
used = 'CPU'
if engine == 'eevee':
    r.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
    ee = sc.eevee
    for k, v in (('taa_render_samples', 32 if quality == 'preview' else 96), ('use_shadows', True),
                 ('use_raytracing', True), ('use_volumetric_shadows', True)):
        if hasattr(ee, k):
            setattr(ee, k, v)
    used = 'GPU (EEVEE always uses the graphics card)'
else:
    r.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    if device == 'auto':
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for backend in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
            try:
                prefs.compute_device_type = backend
                prefs.get_devices()
            except Exception:
                continue
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == backend
                sc.cycles.device = 'GPU'
                used = f'GPU via {backend}: ' + ', '.join(d.name for d in gpus)
                break
    r.use_persistent_data = True

print(f'[render] engine={r.engine} device={used} res={r.resolution_x}x{r.resolution_y} quality={quality}')

# ---- render
r.image_settings.file_format = 'PNG'
if still is not None:
    sc.frame_set(int(still))
    r.filepath = os.path.join(out_dir, f'still_{int(still):04d}.png')
    t = time.time(); bpy.ops.render.render(write_still=True)
    print(f'[render] still frame {still} took {time.time() - t:.1f}s -> {r.filepath}')
else:
    if frames:
        sc.frame_start, sc.frame_end = int(frames[0]), int(frames[1])
    r.filepath = os.path.join(out_dir, 'frames', 'f_')
    t = time.time(); bpy.ops.render.render(animation=True)
    n = sc.frame_end - sc.frame_start + 1
    print(f'[render] {n} frames in {time.time() - t:.0f}s ({(time.time() - t) / n:.1f}s/frame) -> {out_dir}/frames')
