"""Mix the dialogue with a quiet harbour ambience and turn rendered frames into the final MP4.
Needs ffmpeg on PATH (ffmpeg.org; on Windows `winget install ffmpeg`, on Mac `brew install ffmpeg`).

    python tools/make_video.py                         # scene dock_dialogue -> renders/dock_dialogue/dock_dialogue.mp4
    python tools/make_video.py --scene dock_dialogue --no-ambience
"""
import argparse, json, os, subprocess, sys, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--scene', default='dock_dialogue')
ap.add_argument('--no-ambience', action='store_true')
a = ap.parse_args()
if not shutil.which('ffmpeg'):
    sys.exit('ffmpeg not found on PATH')

LINES = os.path.join(ROOT, 'audio', 'lines')
dlg = json.load(open(os.path.join(LINES, 'dialogue.json')))
D, FPS = dlg['duration'], dlg.get('fps', 24)
out_dir = os.path.join(ROOT, 'renders', a.scene)
mix = os.path.join(out_dir, 'mix.wav')
os.makedirs(out_dir, exist_ok=True)

# 1) dialogue mix: each line placed at its start time, light slap-back off the warehouse wall
inputs, chains, labels = [], [], []
for i, l in enumerate(dlg['lines']):
    inputs += ['-i', os.path.join(LINES, l['clip'] + '.wav')]
    ms = int(round(l['start'] * 1000))
    chains.append(f'[{i}]aresample=48000,pan=mono|c0=c0,adelay={ms}[a{i}]'); labels.append(f'[a{i}]')
n = len(dlg['lines'])
fc = ';'.join(chains) + f';{"".join(labels)}amix=inputs={n}:normalize=0,aecho=0.8:0.5:40|75:0.12|0.07[dlg]'
if a.no_ambience:
    fc += f';[dlg]apad,atrim=0:{D},loudnorm=I=-16:TP=-1.5:LRA=11[out]'
else:
    # synthetic harbour bed: low wind (brown noise) + slow lapping water (band-passed pink noise)
    inputs += ['-f', 'lavfi', '-t', str(D), '-i', 'anoisesrc=color=brown:amplitude=0.5:seed=3',
               '-f', 'lavfi', '-t', str(D), '-i', 'anoisesrc=color=pink:amplitude=0.3:seed=9']
    fc += (f';[{n}]lowpass=f=320,volume=0.10[wind]'
           f";[{n + 1}]bandpass=f=700:width_type=o:w=1.5,volume='0.05+0.04*sin(2*PI*t/2.7)':eval=frame[lap]"
           f';[wind][lap]amix=inputs=2:normalize=0,afade=t=in:d=0.8,afade=t=out:st={D - 1.2}:d=1.2[amb]'
           f';[dlg][amb]amix=inputs=2:normalize=0,apad,atrim=0:{D},loudnorm=I=-16:TP=-1.5:LRA=11[out]')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inputs, '-filter_complex', fc,
                '-map', '[out]', '-ar', '48000', '-ac', '2', mix], check=True)
print('audio ->', mix)

# 2) frames + audio -> 1080x1920 H.264 (frames from preview renders are upscaled)
frames = os.path.join(out_dir, 'frames', 'f_%04d.png')
mp4 = os.path.join(out_dir, f'{a.scene}.mp4')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', frames, '-i', mix,
                '-vf', 'scale=1080:1920:flags=lanczos,unsharp=5:5:0.4', '-c:v', 'libx264', '-crf', '17',
                '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                '-movflags', '+faststart', mp4], check=True)
print('video ->', mp4)
