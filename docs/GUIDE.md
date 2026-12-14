# Technical guide

## Requirements

- ffmpeg + ffprobe (set `FFMPEG=/path/to/ffmpeg` if not at `/opt/homebrew/bin/ffmpeg`)
- Python 3.10+: `pip install numpy opencv-python-headless pillow scipy scikit-image mediapipe`
- A Chromium-based browser the agent can drive (Canvas 2D, DOM, WebGL)
- three.js for 3D rebuilds (`npm pack three`, use `build/three.module.js` with an import map)

## The workflow

1. **Source.** Fetch the exact file. On Instagram, match the stream by duration, because pages preload other reels and ads.
2. **Structure.** `python3 scripts/analyze.py ref.mp4 analysis/` gives `timeline.md`, contact sheets per scene, rest frames and an energy plot.
3. **Identify on rest frames only.** Motion frames mislead.
4. **Measure.**
   - Fonts: `python3 scripts/fontmatch.py crop.png "TEXT" fonts/`
   - 2D motion: `python3 scripts/track.py ref.mp4 --t 11.2 --box 744,257,462,573`
   - 3D camera: `python3 scripts/posesolve.py --size 720x1280 --fov 30 --world="x,y,z;..." --image="u,v;..."`, or a silhouette fit for grazing views (pick between mirror solutions by texture)
5. **Build** a pure `renderAt(t)` and capture from the canvas at the target fps (render at 120 fps and blend for motion blur).
6. **Compare.** Side-by-side at keyframes, then `python3 scripts/compare.py ref.mp4 mine.mp4 out/`.
7. **Manual.** Write `recipe.json` (see `references/`), then run `python3 scripts/guide.py recipe.json guide/ --keys stills/` to get `MANUAL.md` and `MANUAL.html`.

## Score guide

| Video type | Typical score |
|---|---|
| Flat 2D motion graphics | about 80 |
| Dark 3D product | about 60 |
| Footage edit on substitute footage | judge layout (edge IoU), not pixels |

## Footage edits

Choose plates by framing. Text behind the subject needs a medium shot with headroom. Edit the `SEG` list in `scripts/matte_plates.py`, then run it. It writes frames plus RGBA mattes (alpha = person).
