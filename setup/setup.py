"""One-time setup. Run from the repo folder with plain Python 3 (3.9+):

    python setup/setup.py                      # finds Blender on PATH or in the usual install folders
    python setup/setup.py --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"

What it does (all free; nothing here uses AI):
  1. Installs the MPFB (MakeHuman) add-on from Blender's official extensions site.
  2. Downloads the CC0 MakeHuman assets (skins, clothes, hair, eyes) + CC0 viseme and face-unit packs
     into MPFB's user-data folder.
  3. Downloads the CC0 Poly Haven textures, HDRI and props into ./assets.
  4. Downloads Rhubarb Lip Sync (MIT) for your OS into ./tools/rhubarb (only needed for new dialogue).
Re-running is safe: finished steps are skipped.
"""
import argparse, glob, json, os, platform, shutil, subprocess, sys, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, 'setup', 'downloads')
UA = {'User-Agent': 'harborlight-setup/1.0'}

MH_PACKS = [
    ('makehuman_system_assets', 'https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip'),
    ('visemes01', 'https://files.makehumancommunity.org/functional/visemes01.zip'),
    ('faceunits01', 'https://files.makehumancommunity.org/functional/faceunits01.zip'),
]
MH_MIRROR = ('files.makehumancommunity.org', 'files2.makehumancommunity.org')
RHUBARB = {
    'Windows': 'https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-Windows.zip',
    'Darwin': 'https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-macOS.zip',
    'Linux': 'https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-Linux.zip',
}
POLYHAVEN = {
    'hdri': [('cobblestone_street_night', 'hdri/street_night_2k.hdr')],
    'textures': ['cobblestone_01', 'brick_wall_02', 'brown_planks_05'],
    'models': ['street_lamp_01', 'wooden_barrels_01', 'wooden_crate_01', 'barrel_03', 'old_military_crate'],
}


def say(msg):
    print(f'[setup] {msg}', flush=True)


def fetch(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    say(f'downloading {url}')
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r, open(dest + '.part', 'wb') as f:
        shutil.copyfileobj(r, f)
    os.replace(dest + '.part', dest)
    return dest


def find_blender(explicit):
    if explicit:
        return explicit
    on_path = shutil.which('blender')
    if on_path:
        return on_path
    pats = {'Windows': [r'C:\Program Files\Blender Foundation\Blender 4.*\blender.exe'],
            'Darwin': ['/Applications/Blender.app/Contents/MacOS/Blender'],
            'Linux': ['/opt/blender*/blender', os.path.expanduser('~/blender*/blender')]}[platform.system()]
    for p in pats:
        hits = sorted(glob.glob(p))
        if hits:
            return hits[-1]
    sys.exit('Blender not found. Install Blender 4.5 LTS from blender.org, or pass --blender PATH')


def blender(bl, *args):
    cmd = [bl, '-b', *args]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        print(out.stdout[-3000:], out.stderr[-3000:])
        sys.exit(f'Blender command failed: {" ".join(cmd)}')
    return out.stdout


def step_mpfb(bl):
    say('1/4  installing the MPFB (MakeHuman) add-on from extensions.blender.org')
    blender(bl, '--online-mode', '-c', 'extension', 'install', '--sync', '--enable', 'mpfb')


def step_makehuman_assets(bl):
    say('2/4  MakeHuman CC0 assets + viseme/face-unit packs')
    probe = os.path.join(ROOT, 'setup', '_where.py')
    with open(probe, 'w') as f:
        f.write('import sys; sys.path.insert(0, %r)\n' % ROOT)
        f.write('from harborlight.mpfb import data_dir\nprint("MPFB_DATA=" + data_dir())\n')
    out = blender(bl, '-P', probe)
    os.remove(probe)
    data = next(l.split('=', 1)[1].strip() for l in out.splitlines() if l.startswith('MPFB_DATA='))
    say(f'     MPFB user data: {data}')
    for name, url in MH_PACKS:
        marker = os.path.join(data, f'.harborlight_{name}')
        if os.path.exists(marker):
            continue
        zp = os.path.join(CACHE, name + '.zip')
        try:
            fetch(url, zp)
        except Exception:
            fetch(url.replace(*MH_MIRROR), zp)
        with zipfile.ZipFile(zp) as z:
            z.extractall(data)
        open(marker, 'w').close()


def step_polyhaven():
    say('3/4  Poly Haven CC0 textures, HDRI and props')
    A = os.path.join(ROOT, 'assets')
    def files(asset):
        req = urllib.request.Request(f'https://api.polyhaven.com/files/{asset}', headers=UA)
        return json.load(urllib.request.urlopen(req))
    for asset, rel in POLYHAVEN['hdri']:
        if not os.path.exists(os.path.join(A, rel)):
            fetch(files(asset)['hdri']['2k']['hdr']['url'], os.path.join(A, rel))
    for t in POLYHAVEN['textures']:
        if os.path.exists(os.path.join(A, 'tex', t, 'disp.jpg')):
            continue
        f = files(t)
        for k, key in [('diff', 'Diffuse'), ('nor', 'nor_gl'), ('rough', 'Rough'), ('disp', 'Displacement')]:
            if key in f:
                fetch(f[key]['2k']['jpg']['url'], os.path.join(A, 'tex', t, f'{k}.jpg'))
    for m in POLYHAVEN['models']:
        if os.path.exists(os.path.join(A, 'models', m, f'{m}.gltf')):
            continue
        g = files(m)['gltf']['1k']['gltf']
        for rel, inc in g.get('include', {}).items():
            fetch(inc['url'], os.path.join(A, 'models', m, rel))
        fetch(g['url'], os.path.join(A, 'models', m, f'{m}.gltf'))


def step_rhubarb():
    say('4/4  Rhubarb Lip Sync')
    dest = os.path.join(ROOT, 'tools', 'rhubarb')
    if glob.glob(os.path.join(dest, '*', 'rhubarb*')):
        return
    url = RHUBARB[platform.system()]
    zp = fetch(url, os.path.join(CACHE, os.path.basename(url)))
    with zipfile.ZipFile(zp) as z:
        z.extractall(dest)
    for exe in glob.glob(os.path.join(dest, '*', 'rhubarb')):
        os.chmod(exe, 0o755)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--blender', help='path to the Blender 4.5 executable')
    ap.add_argument('--skip-rhubarb', action='store_true', help='skip the lip-sync tool (only needed for new lines)')
    a = ap.parse_args()
    bl = find_blender(a.blender)
    say(f'Blender: {bl}')
    step_mpfb(bl)
    step_makehuman_assets(bl)
    step_polyhaven()
    if not a.skip_rhubarb:
        step_rhubarb()
    say('done. Next:  blender -b -P scenes/dock_dialogue.py   (see README)')
