<div align="center">

# VeRsE

### Video Reverse Engineer

**Show it any motion video. Get it back rebuilt and explained.**

An AI agent skill that studies a reel frame by frame, rebuilds it with free tools,<br>
and writes you the manual to make it yourself.

Reels · YouTube · product films · 3D · edits on real footage

</div>

---

## See it work

Each demo is the **original on the left** and the **rebuild on the right**. Nothing was traced or screen-recorded. Every frame was rebuilt from scratch by the agent, then checked against the original.

### 1. Story-driven brand film → rebuilt in code

<img src="assets/demos/blue-line-film.webp" width="100%" alt="Blue line film: original left, rebuild right">

> A 44-second film built on one idea: a single **blue line** that keeps changing meaning. It's a heartbeat, a leaf vein, a thread tying a story together, an ECG, and a meridian on a body. Every scene is rebuilt: dotted (stipple) portraits, an editorial grid, ASCII and pixel-dissolve looks, and type timed to the voiceover word by word.

### 2. Kinetic type reel → rebuilt in code

<img src="assets/demos/kinetic-2d.webp" width="100%" alt="Kinetic type reel: original left, rebuild right">

> 7 scenes, 20 seconds, every cut on the same frame as the original. The puffy jelly "2D" letters, the colour-cycling 3D "make", the pixel dissolves and the typing search bar are all generated in code.

### 3. 3D product film → rebuilt in real 3D

<img src="assets/demos/product-3d.webp" width="60%" alt="3D metal card film: original left, rebuild right">

> A metal card with brushed spun-metal, raised lettering, studio light sweeps, depth of field and motion blur. The camera angles weren't guessed: they were **solved from the original frames**.

### 4. Edit on real footage → rebuilt on free stock

<img src="assets/demos/footage-edit.webp" width="60%" alt="Before/after talking-head edit: original left, rebuild right">

> A viral before/after realtor edit: **text behind the person**, one-word captions, 12 colour-coded keywords, blur transitions, a glass UI card and a clickable call to action. The creator's raw clip isn't public, so free footage stands in, and the person is cut out on every frame automatically.

---

## What you get back

| | |
|---|---|
| **The rebuild** | A clean, silent copy of the video at 1080p, ready to restyle with your own brand. |
| **Side by side** | Original and rebuild playing together, so you can judge it yourself. |
| **The manual** | Scene by scene, how to build it by hand in **After Effects, DaVinci Resolve, CapCut or Blender**, with real settings. |

---

## How it works

1. **Watch.** It downloads the exact video and splits it into scenes and cuts.
2. **Measure.** Positions, sizes, colours, fonts, motion curves and even 3D camera angles are measured from the pixels, never guessed.
3. **Rebuild.** It recreates every shot with free tools: 2D in code, 3D in a WebGL engine, footage edits with automatic person cut-outs.
4. **Compare and fix.** It lays the copy over the original, finds the biggest difference, fixes it and repeats.
5. **Explain.** It writes the manual so a human can do the same in their own software.

---

<div align="center">

<img src="assets/verse-x-aside.png" width="88%" alt="VeRsE x Aside">

## VeRsE × Aside

**VeRsE works with any AI agent that can run code and use a browser.<br>It works best in [Aside](https://aside.com), the AI browser.**

</div>

<table>
<tr>
<td width="33%" valign="top">
<b>Your own logged-in accounts</b><br><br>
Aside works in your browser session, so the agent can fetch the exact original video from an Instagram reel or a YouTube link. No downloads, no re-uploads.
</td>
<td width="33%" valign="top">
<b>Real rendering</b><br><br>
2D and 3D rebuilds render in a real browser with GPU acceleration, frame by frame, exactly as they will look.
</td>
<td width="33%" valign="top">
<b>Hands-off runs</b><br><br>
A full study and rebuild takes an hour or more of look, fix and repeat. Aside keeps the agent working in the background and reports back when it's done.
</td>
</tr>
</table>

<div align="center">

**Paste a link. Ask once. Come back to the rebuild and the manual.**

</div>

---

## What it handles today

| Video type | Status |
|---|---|
| Motion graphics, kinetic type, UI animations | Strong |
| 3D product shots (metal, glass, cards, devices) | Works, with solved cameras |
| Edits on talking-head or live footage | Works with your own or free footage |
| AI-generated footage (Sora, Veo, Kling...) | Partial: identifies it and writes a recreation prompt per shot |
| Music and sound effects | Not included. Rebuilds are silent |

---

## Quick start

**In Aside:** copy the `skill/` folder into your Aside skills as `verse`, then ask:

```text
Reverse engineer this reel and rebuild it same to same: <link>
```

**Anywhere else:** read [`docs/GUIDE.md`](docs/GUIDE.md) for setup and the full workflow.

Everything runs on free, open tools: ffmpeg, Python (OpenCV, MediaPipe), and a browser.

---

## What's inside

```text
skill/
├── SKILL.md            the agent workflow (8 steps)
├── scripts/
│   ├── analyze.py      scenes, cuts, colours, motion
│   ├── track.py        motion → keyframes with easing
│   ├── fontmatch.py    "which font is this?"
│   ├── posesolve.py    3D camera from a frame
│   ├── matte_plates.py person cut-outs for footage
│   ├── compare.py      frame-by-frame comparison
│   ├── guide.py        writes the hand-build manual
│   └── techniques.json the technique library
└── references/         example recipes (2D, 3D, footage)
docs/GUIDE.md           technical guide
```

---

<div align="center">

Built by **Siddharth Chudasama**, with an AI agent in Aside.

<sub>Demos are study rebuilds of public reels. Each original belongs to its creator, and brand marks belong to their owners. Stock footage from Pexels (Pexels License). Fonts are open-source (SIL OFL).</sub>

</div>
