---
name: "verse"
description: "Reverse-engineer any motion video (Instagram reel, YouTube, mp4): measure its cuts, timing, layout, fonts, colours, motion and 3D cameras, rebuild it as an exact silent copy with free tools (Canvas/DOM, three.js, OpenCV, MediaPipe, ffmpeg), score the match, and write a step-by-step manual for building it by hand in After Effects, DaVinci Resolve, CapCut or Blender. Use for 'recreate this video', 'same to same', 'how was this made', or 'make a tutorial for this edit'."
---

# VeRsE: Video Reverse Engineer

Free stack only: ffmpeg/ffprobe, Python (numpy, opencv-python-headless, pillow, scipy, scikit-image, mediapipe), a browser for rendering (Canvas 2D / DOM / three.js WebGL). Scripts live in `scripts/` next to this file. Set `FFMPEG` if ffmpeg is not at /opt/homebrew/bin/ffmpeg.

## Workflow (every video)

1. **Source.** Get the exact file. Instagram: open the reel, read `performance.getEntriesByType('resource')` for `.mp4`, decode the base64 `efg` param, match the stream by `duration_s` (the page preloads other reels and ads), strip `bytestart/byteend`, fetch. YouTube: download in the browser session. Silent rebuilds ignore audio.
2. **Structure.** `python3 scripts/analyze.py ref.mp4 analysis/`: cuts (correlation-based, works on dark footage), scenes, rest frames, palettes, motion energy, contact sheets. Read every sheet.
3. **Identify on rest frames only.** Mid-motion frames lie (a "2" mid-spin reads as "J"). Pull full-res stills, overlay a grid, write down boxes in pixels.
4. **Measure, don't guess.**
   - Fonts: `scripts/fontmatch.py crop.png "TEXT" fontdir/` against a pile of free Google Fonts.
   - 2D motion: `scripts/track.py ref.mp4 --t T --box x,y,w,h` gives keyframes with easing labels.
   - Cut timing: per-region ink on/off frames (±1 frame).
   - 3D camera: `scripts/posesolve.py` (PnP on readable corners of a known-size object; fix FOV ~30 when the view is near-frontal) or a silhouette fit (render the object's outline, maximise IoU with coordinate descent). Silhouettes are mirror-ambiguous: render the top solutions with texture and pick by eye.
5. **Build** a pure `renderAt(t)` (no randomness or clocks).
   - 2D: Canvas/DOM.
   - 3D: three.js with PMREM softbox lighting, metalnessMap 0 for print, mergeVertices + computeVertexNormals on bevels, motion blur by rendering at 120 fps then `tmix`.
   - Footage: free Pexels plates chosen for the same framing (medium shot with headroom for text-behind), with person mattes from `scripts/matte_plates.py` (MediaPipe, RGBA PNG alpha).
   - Capture straight from the canvas (`toDataURL`), not page screenshots (the viewport can snap to 1440x900).
6. **Compare loop.** Put the reference and the rebuild side by side at the keyframes, fix the biggest gap, repeat 3+ rounds. Then `scripts/compare.py ref.mp4 mine.mp4 out/` and report the score and the per-shot weak spots. Rough expectations: flat 2D about 80, dark 3D about 60, footage edits score layout (edge IoU) because the footage differs.
7. **Manual.** Write `recipe.json` (scenes, techniques, palette, fonts, assets; examples in `references/`), then `python3 scripts/guide.py recipe.json guide/ --keys stills/`. This gives MANUAL.md + a self-contained MANUAL.html with per-tool steps from `scripts/techniques.json`. Add new techniques to that file whenever you learn one.
8. **Be honest about limits.** Say plainly what cannot be copied exactly (private raw footage, AI-generated shots, brand marks, sound), and give the closest route (see `ai_generated_footage` in techniques.json).

## Hard-won rules

- On metal, base colour is reflectance: near-black albedo kills reflections. Print and panels are non-metal.
- Fast playful reels are mostly hard cuts and instant pops. Count frames; don't assume fades.
- Anchor overlay text to the subject (head-top row from the matte), never a fixed y.
- Glass UI = clipped blur(14px) of the clean plate + white 22% + 1.5 px white border.
- Calm premium films: measure motion per frame (median about 0.25 at 24 fps), ease in-out, no overshoot, 60 fps with motion blur.
