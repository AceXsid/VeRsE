#!/usr/bin/env python3
"""mvr score: measure how close a rebuild is to the reference, frame by frame.
Usage: python3 score.py REF.mp4 MINE.mp4 OUTDIR [--fps 30] [--offset 0]
Reports per-frame SSIM (structure), colour error (mean dE-ish RGB), edge IoU (layout), and a timing-aware SSIM
(best of +-3 frames) so a 1-frame timing slip is separated from a wrong-looking frame.
Writes score.json, score.png (curves) and worst.jpg (6 worst frames ref|mine).
"""
import argparse, json, subprocess, os
import numpy as np, cv2
from skimage.metrics import structural_similarity as ssim
from PIL import Image, ImageDraw
FF = os.environ.get('FFMPEG', '/opt/homebrew/bin/ffmpeg')
def load(v, fps, W=320, H=180, off=0):
    raw = subprocess.run([FF, '-v', 'error', '-ss', str(max(0, off)), '-i', v, '-vf', f'fps={fps},scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('ref'); ap.add_argument('mine'); ap.add_argument('out'); ap.add_argument('--fps', type=float, default=30); ap.add_argument('--offset', type=float, default=0)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    R = load(a.ref, a.fps); M = load(a.mine, a.fps, off=a.offset); n = min(len(R), len(M)); R, M = R[:n], M[:n]
    Rg = R.mean(3).astype(np.uint8); Mg = M.mean(3).astype(np.uint8)
    S = np.array([ssim(Rg[i], Mg[i], data_range=255) for i in range(n)])
    S3 = np.array([max(ssim(Rg[i], Mg[j], data_range=255) for j in range(max(0, i - 3), min(n, i + 4))) for i in range(n)])
    C = np.abs(R.astype(np.float32) - M.astype(np.float32)).mean((1, 2, 3))
    def iou(a_, b_):
        ea, eb = cv2.dilate(cv2.Canny(a_, 50, 150), None, iterations=2) > 0, cv2.dilate(cv2.Canny(b_, 50, 150), None, iterations=2) > 0
        u = (ea | eb).sum(); return 1.0 if u == 0 else (ea & eb).sum() / u
    E = np.array([iou(Rg[i], Mg[i]) for i in range(n)])
    res = dict(frames=n, fps=a.fps, ssim_mean=round(float(S.mean()), 4), ssim_p10=round(float(np.percentile(S, 10)), 4), ssim_timing_tolerant=round(float(S3.mean()), 4),
               color_err_mean=round(float(C.mean()), 2), edge_iou_mean=round(float(E.mean()), 4),
               score_0_100=round(float(100 * (0.45 * S3.mean() + 0.3 * E.mean() + 0.25 * max(0, 1 - C.mean() / 60))), 1),
               worst=[dict(t=round(i / a.fps, 2), ssim=round(float(S[i]), 3)) for i in np.argsort(S3)[:6]])
    json.dump(dict(res, per_frame=[[round(i / a.fps, 3), round(float(S[i]), 3), round(float(S3[i]), 3), round(float(E[i]), 3), round(float(C[i]), 1)] for i in range(n)]), open(a.out + '/score.json', 'w'))
    Wp, Hp = 1600, 320; im = Image.new('RGB', (Wp, Hp), 'white'); d = ImageDraw.Draw(im)
    for arr, col in [(S, '#999'), (S3, '#2563d9'), (E, '#e08000')]:
        d.line([(i / n * Wp, Hp - 20 - arr[i] * (Hp - 40)) for i in range(n)], fill=col, width=2)
    for s in range(int(n / a.fps) + 1): d.text((s * a.fps / n * Wp + 2, Hp - 14), f'{s}s', fill='#444')
    d.text((8, 4), f"SSIM grey | timing-tolerant SSIM blue | edge IoU orange   score {res['score_0_100']}/100", fill='#000'); im.save(a.out + '/score.png')
    tiles = [np.concatenate([R[int(w['t'] * a.fps)], M[int(w['t'] * a.fps)]], 1) for w in res['worst']]
    Image.fromarray(np.concatenate(tiles, 0)).save(a.out + '/worst.jpg', quality=85)
    print(json.dumps(res, indent=1))
if __name__ == '__main__': main()
