#!/usr/bin/env python3
"""mvr analyze: reverse-engineer the structure of any video, no guessing.
Usage: python3 analyze.py VIDEO OUTDIR [--fps-analysis 60]
Outputs in OUTDIR:
  analysis.json   cuts (hard cut / blank / dissolve), scenes, per-scene palette, motion energy, holds, bg colour
  timeline.md     human-readable scene table (time ranges, type of cut, palette, motion level)
  sheets/scene_NN.jpg  contact sheet per scene (12 frames) ; keys/scene_NN_{in,mid,rest,out}.png full-res stills
  energy.png      motion energy + cut markers over time
Rest frame = the frame in the scene with the least motion: inspect it to IDENTIFY every element (rule: never identify mid-motion).
"""
import sys, json, subprocess, os, argparse
import numpy as np
from PIL import Image, ImageDraw
FF = os.environ.get('FFMPEG', '/opt/homebrew/bin/ffmpeg')
FP = FF.replace('ffmpeg', 'ffprobe')

def probe(v):
    j = json.loads(subprocess.run([FP, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', v], capture_output=True, text=True).stdout)
    vs = [s for s in j['streams'] if s['codec_type'] == 'video'][0]
    n, d = map(int, vs['avg_frame_rate'].split('/'))
    return dict(w=int(vs['width']), h=int(vs['height']), fps=n / d, dur=float(j['format']['duration']), audio=any(s['codec_type'] == 'audio' for s in j['streams']))

def frames(v, fps, w=192, h=108, gray=False):
    fmt = 'gray' if gray else 'rgb24'; ch = 1 if gray else 3
    raw = subprocess.run([FF, '-v', 'error', '-i', v, '-vf', f'fps={fps},scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', fmt, '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8)
    return a.reshape(-1, h, w, ch) if ch == 3 else a.reshape(-1, h, w)

def palette(img, k=6):
    q = Image.fromarray(img).quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:k * 3]; cnt = sorted(q.getcolors(), reverse=True)
    return [dict(hex='#%02X%02X%02X' % tuple(pal[i * 3:i * 3 + 3]), share=round(c / (img.shape[0] * img.shape[1]), 3)) for c, i in cnt]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('out'); ap.add_argument('--fps-analysis', type=float, default=0)
    ap.add_argument('--cut', type=float, default=0.28, help='hist-distance threshold for a hard cut')
    a = ap.parse_args(); os.makedirs(a.out + '/sheets', exist_ok=True); os.makedirs(a.out + '/keys', exist_ok=True)
    info = probe(a.video); fps = a.fps_analysis or min(60, round(info['fps']))
    aw = 192; ah = max(36, int(round(aw * info['h'] / info['w'] / 2) * 2))
    F = frames(a.video, fps, aw, ah).astype(np.float32); n = len(F)
    G = F.mean(3)
    bg = np.median(np.concatenate([F[:, 0, :, :], F[:, -1, :, :], F[:, :, 0, :], F[:, :, -1, :]], 1).reshape(-1, 3), 0)
    # per-frame stats
    diff = np.r_[0, np.abs(np.diff(G, axis=0)).mean((1, 2))]           # motion energy (0-255 scale)
    ink = (np.abs(F - bg).max(3) > 40).mean((1, 2))                        # share of non-background pixels
    def hist(f):
        h = np.concatenate([np.histogram(f[..., c], 16, (0, 256))[0] for c in range(3)]).astype(np.float32); return h / h.sum()
    H = np.array([hist(f) for f in F]); hd = np.r_[0, 0.5 * np.abs(np.diff(H, axis=0)).sum(1) * 3]
    # cut detection: histogram jump + big pixel change in one frame, or entering/leaving a blank (bg-only) run
    blank = ink < 0.0004
    # structural correlation between consecutive frames (contrast-normalised: works on dark / low-key footage)
    Z = G.reshape(n, -1); Z = (Z - Z.mean(1, keepdims=True)) / (Z.std(1, keepdims=True) + 2.0)
    corr = np.r_[1, (Z[1:] * Z[:-1]).mean(1)]
    cuts = []
    for i in range(1, n):
        if blank[i] != blank[i - 1]:
            cuts.append(dict(t=round(i / fps, 3), f=i, kind='to-blank' if blank[i] else 'from-blank')); continue
        if blank[i]: continue
        loc = np.r_[corr[max(1, i - 5):i], corr[i + 1:i + 6]]
        drop = (np.median(loc) if len(loc) else 1) - corr[i]
        if (corr[i] < 0.55 and drop > 0.25) or (hd[i] > a.cut and diff[i] > 8 and diff[i] > 3 * np.median(diff[max(0, i - 6):i + 6] + 1e-3)):
            if cuts and i - cuts[-1]['f'] <= 1 and cuts[-1]['kind'] == 'hard-cut': continue
            cuts.append(dict(t=round(i / fps, 3), f=i, kind='hard-cut', corr=round(float(corr[i]), 2)))
    # dissolves: sustained moderate hist change with low per-frame diff
    # scenes = spans between cuts, excluding blank spans
    bounds = [0] + [c['f'] for c in cuts] + [n]; scenes = []
    for s, e in zip(bounds[:-1], bounds[1:]):
        if e - s < max(2, fps * 0.1) or blank[s:e].mean() > 0.8: continue
        seg = diff[s + 1:e] if e - s > 2 else diff[s:e]
        rest = s + int(np.argmin(diff[s:e] + (blank[s:e] * 999) + np.abs(np.arange(e - s) - (e - s) * 0.6) * 0.02))
        mid = (s + e) // 2
        scenes.append(dict(i=len(scenes) + 1, t0=round(s / fps, 3), t1=round(e / fps, 3), f0=s, f1=e, dur=round((e - s) / fps, 3), rest_t=round(rest / fps, 3),
                           motion_mean=round(float(seg.mean()), 2), motion_p95=round(float(np.percentile(seg, 95)), 2),
                           holds=[], palette=palette(F[rest].astype(np.uint8))))
        # holds: >=0.25s runs with near-zero motion
        run = 0
        for j in range(s, e):
            if diff[j] < 0.15: run += 1
            else:
                if run >= fps * 0.25: scenes[-1]['holds'].append([round((j - run) / fps, 2), round(j / fps, 2)])
                run = 0
    res = dict(source=os.path.abspath(a.video), info=info, analysis_fps=fps, bg='#%02X%02X%02X' % tuple(int(x) for x in bg), cuts=cuts, scenes=scenes,
               motion_median=round(float(np.median(diff)), 3), motion_p95=round(float(np.percentile(diff, 95)), 3))
    json.dump(res, open(a.out + '/analysis.json', 'w'), indent=1)
    # stills + sheets at full res
    for sc in scenes:
        for tag, t in [('in', sc['t0'] + 0.5 / fps), ('mid', (sc['t0'] + sc['t1']) / 2), ('rest', sc['rest_t']), ('out', sc['t1'] - 1.5 / fps)]:
            subprocess.run([FF, '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', a.video, '-frames:v', '1', f"{a.out}/keys/scene_{sc['i']:02d}_{tag}.png"])
        k = 12; ts = np.linspace(sc['t0'], sc['t1'] - 1 / fps, k)
        tw = 384; th = int(tw * info['h'] / info['w']); sheet = Image.new('RGB', (tw * 4, (th + 18) * 3), '#333'); d = ImageDraw.Draw(sheet)
        full = frames(a.video, fps, tw, th)  # cached would be nicer; ok for short clips
        for j, t in enumerate(ts):
            fi = min(len(full) - 1, int(round(t * fps))); x, y = (j % 4) * tw, (j // 4) * (th + 18)
            sheet.paste(Image.fromarray(full[fi]), (x, y + 18)); d.text((x + 4, y + 3), f'{t:.2f}s', fill='white')
        sheet.save(f"{a.out}/sheets/scene_{sc['i']:02d}.jpg", quality=85)
        del full
    # energy plot
    W, Hh = 1600, 300; im = Image.new('RGB', (W, Hh), 'white'); d = ImageDraw.Draw(im); mx = max(1, np.percentile(diff, 99))
    for i in range(1, n):
        d.line([((i - 1) / n * W, Hh - 20 - min(1, diff[i - 1] / mx) * (Hh - 40)), (i / n * W, Hh - 20 - min(1, diff[i] / mx) * (Hh - 40))], fill='#2563d9', width=2)
    for c in cuts: x = c['f'] / n * W; d.line([(x, 0), (x, Hh)], fill='#e00' if c['kind'] == 'hard-cut' else '#999', width=1)
    for s in range(int(info['dur']) + 1): d.text((s * fps / n * W + 2, Hh - 14), f'{s}s', fill='#444')
    im.save(a.out + '/energy.png')
    with open(a.out + '/timeline.md', 'w') as f:
        f.write(f"# Timeline: {os.path.basename(a.video)}\n\n{info['w']}x{info['h']} @ {info['fps']:.2f} fps, {info['dur']:.2f} s, audio: {info['audio']}. Background {res['bg']}. Motion median {res['motion_median']}, p95 {res['motion_p95']} (0-255 per frame at {fps} fps).\n\n")
        f.write("| # | start | end | dur | rest frame | motion mean/p95 | holds | palette |\n|---|---|---|---|---|---|---|---|\n")
        for sc in scenes:
            f.write(f"| {sc['i']} | {sc['t0']} | {sc['t1']} | {sc['dur']} | {sc['rest_t']} | {sc['motion_mean']}/{sc['motion_p95']} | {sc['holds'] or '-'} | {' '.join(p['hex'] for p in sc['palette'][:5])} |\n")
        f.write("\n## Cuts\n" + '\n'.join(f"- {c['t']}s (frame {c['f']}): {c['kind']}" for c in cuts) + '\n')
    print(json.dumps(dict(scenes=len(scenes), cuts=len(cuts), out=a.out)))

if __name__ == '__main__': main()
