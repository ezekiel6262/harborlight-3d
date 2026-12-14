"""Make mouth cues for every line in audio/lines/dialogue.json (needs Rhubarb from setup.py).

    python tools/lipsync.py            # only lines without a .json yet
    python tools/lipsync.py --all      # redo every line

For a new line: put <clip>.wav (mono or stereo, any rate) in audio/lines/, add it to dialogue.json
with its speaker, start time and text, then run this. The text makes Rhubarb's timing more accurate.
"""
import glob, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINES = os.path.join(ROOT, 'audio', 'lines')
exe = (glob.glob(os.path.join(ROOT, 'tools', 'rhubarb', '*', 'rhubarb.exe')) +
       glob.glob(os.path.join(ROOT, 'tools', 'rhubarb', '*', 'rhubarb')))
if not exe:
    sys.exit('Rhubarb not found: run  python setup/setup.py  first')
dlg = json.load(open(os.path.join(LINES, 'dialogue.json')))
for l in dlg['lines']:
    wav, out, txt = (os.path.join(LINES, l['clip'] + e) for e in ('.wav', '.json', '.txt'))
    if os.path.exists(out) and '--all' not in sys.argv:
        continue
    with open(txt, 'w', encoding='utf-8') as f:
        f.write(l['text'] + '\n')
    print('lip-sync:', l['clip'])
    subprocess.run([exe[0], '-q', '-f', 'json', '-d', txt, '-o', out, wav], check=True)
print('done')
