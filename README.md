# Harborlight 3D

Realistic 3D dialogue scenes for vertical video (9:16), built entirely from code in **Blender**.
No AI image or video generation is involved: the people are MakeHuman models, the set is built from
Poly Haven CC0 assets, the mouths are driven by lip-sync analysis of the voice lines, and the camera
work, lighting and acting are scripted.

The first scene, **"Without the boat"** (19 s), has two original characters on a wet dock at night:

> **Wren:** You're late. The tide turned an hour ago.
> **Maro:** The harbor watch doubled their patrols. Someone talked.
> **Wren:** Then we move tonight. Without the boat.
> **Maro:** Without the boat… we don't come back.
> **Wren:** Then we don't come back.

---

## 1. What you need

| | Notes |
|---|---|
| **Blender 4.5 LTS** | free from <https://www.blender.org/download/lts/4-5/> |
| **Python 3.9+** | already on Mac/Linux; on Windows install from python.org (tick "Add to PATH") |
| **ffmpeg** | Windows: `winget install ffmpeg` · Mac: `brew install ffmpeg` · Linux: `sudo apt install ffmpeg` |
| **A graphics card** (recommended) | NVIDIA, AMD or Apple Silicon. It works without one, just much slower. |

Rough speed for this scene (19 s = 456 frames, 1080×1920):

| Computer | Cycles (realistic) | EEVEE (real-time look) |
|---|---|---|
| CPU only, 4 cores | ~6–8 h | not practical |
| RTX 3060 / 4060 class | ~20–40 min | ~3–5 min |
| RTX 4070 and up | ~10–20 min | ~2–3 min |
| Apple M1–M3 | ~40–80 min | ~5–10 min |

## 2. One-time setup

Open a terminal in this folder and run:

```bash
python setup/setup.py
# if Blender isn't found automatically:
python setup/setup.py --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"
python setup/setup.py --blender /Applications/Blender.app/Contents/MacOS/Blender
```

This installs the free MakeHuman add-on (MPFB) into Blender and downloads about 400 MB of free assets:
bodies, skins, clothes, hair, mouth shapes, textures and props. Re-running it is safe.

> On Windows, use `blender.exe` where these steps say `blender`, or add Blender's folder to PATH.

## 3. Make the video

```bash
# a) build the scene (characters, set, lip-sync, cameras) -> build/dock_dialogue.blend   (~1 min)
blender -b -P scenes/dock_dialogue.py

# b) check one frame first (frame 140 = Maro's close-up)
blender -b build/dock_dialogue.blend -P render.py -- --quality preview --still 140

# c) render every frame (uses your graphics card automatically)
blender -b build/dock_dialogue.blend -P render.py                    # realistic, 1080x1920
blender -b build/dock_dialogue.blend -P render.py -- --engine eevee  # much faster, slightly less realistic
blender -b build/dock_dialogue.blend -P render.py -- --quality preview   # 540x960 draft

# d) add the voices + harbour ambience and encode the MP4
python tools/make_video.py
```

The result is `renders/dock_dialogue/dock_dialogue.mp4`.

`render.py` options: `--engine cycles|eevee`, `--quality preview|final`, `--device auto|cpu`,
`--frames A B` to render or resume part of the scene, and `--still N` for a single test frame.
You can also open `build/dock_dialogue.blend` in Blender and press **F12** for a frame or
**Ctrl+F12** for the whole scene. Turn on your GPU first under
*Edit → Preferences → System → Cycles Render Devices*.

## 4. Change the dialogue

Everything about the conversation is in **`audio/lines/dialogue.json`**:

```json
{"clip": "2_maro", "speaker": "maro", "start": 4.35, "text": "The harbor watch doubled their patrols. Someone talked."}
```

- `lines`: one WAV per line in `audio/lines/`, who says it, when it starts (seconds), and the words.
- `cuts`: `[seconds, "wide" | "wren" | "maro"]`, which camera is live from that moment.
- `duration`: total length in seconds.

To use new lines:
1. Record or generate each line and save it as `audio/lines/<clip>.wav`.
2. Add the lines to `dialogue.json`.
3. Run `python tools/lipsync.py`. It writes the mouth timing (`<clip>.json`) for any new line.
4. Rebuild the scene (step 3a) and render.

## 5. What's in here

```
harborlight/
  world_dock.py   the night dock set + render/compositing look (fog, glow, grade, lens)
  chars.py        Maro and Wren: body shape, skin, eyes, hair, clothes, face controls
  mpfb.py         finds the MakeHuman add-on wherever Blender installed it
scenes/
  dock_dialogue.py  staging, idle acting, blinks, eye contact, lip-sync, lights, cameras, cuts
render.py         GPU/CPU + quality presets, stills, frame ranges
tools/
  lipsync.py      Rhubarb: voice line -> mouth timing
  make_video.py   dialogue mix + ambience -> final 1080x1920 MP4
setup/setup.py    installs the add-on and downloads all free assets
audio/lines/      the five voice lines, their texts and mouth timings
```

How the talking works: Rhubarb listens to each line and outputs a mouth shape (A–H, X) for every
moment. `scenes/dock_dialogue.py` maps those shapes onto MakeHuman's viseme shape keys, blending
over 60 ms and leading the sound by 40 ms. MPFB copies the shapes to the teeth, brows and lashes so
they move together. On top of that, the scene adds blinks at irregular intervals, breathing, weight
shifts, eye tracking onto the other character, and small head and brow movements while speaking.

See `CREDITS.md` for asset licences.
