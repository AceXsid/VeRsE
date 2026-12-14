#!/usr/bin/env python3
"""mvr track: turn an element's on-screen motion into keyframes (position, scale, rotation, opacity proxy).
Usage: python3 track.py VIDEO --t T --box x,y,w,h [--from T0 --to T1] [--out track.json]
  T + box: a frame time where the element is clearly visible and its bounding box in source pixels.
Method: rotation/scale-aware template search (multi-scale, multi-angle matchTemplate on edges) frame to frame,
re-anchoring the template every N frames to survive deformation. Then reduces the dense curve to keyframes
(Ramer-Douglas-Peucker) and labels each segment's easing by its velocity profile (linear / ease-in / ease-out / ease-in-out / overshoot).
"""
import argparse, json, subprocess, os, math
import numpy as np, cv2
FF = os.environ.get('FFMPEG', '/opt/homebrew/bin/ffmpeg')

def read(v, t0, t1, fps, W):
    p = subprocess.run([FF, '-v', 'error', '-ss', str(t0), '-to', str(t1), '-i', v, '-vf', f'fps={fps},scale={W}:-2', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    H = len(p) // W // max(1, round((t1 - t0) * fps)) if p else 0
    # derive height from probe instead
    return p

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('--t', type=float, required=True); ap.add_argument('--box', required=True)
    ap.add_argument('--from', dest='t0', type=float); ap.add_argument('--to', dest='t1', type=float); ap.add_argument('--fps', type=float, default=60)
    ap.add_argument('--work', type=int, default=960, help='analysis width'); ap.add_argument('--out', default='track.json'); a = ap.parse_args()
    pr = json.loads(subprocess.run([FF.replace('ffmpeg', 'ffprobe'), '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,duration', '-of', 'json', a.video], capture_output=True, text=True).stdout)['streams'][0]
    SW, SH = int(pr['width']), int(pr['height']); W = a.work; H = int(round(SH * W / SW / 2) * 2); k = W / SW
    t0 = a.t0 if a.t0 is not None else max(0, a.t - 1); t1 = a.t1 if a.t1 is not None else a.t + 1
    raw = subprocess.run([FF, '-v', 'error', '-ss', f'{t0:.4f}', '-to', f'{t1:.4f}', '-i', a.video, '-vf', f'fps={a.fps},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    Fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W); n = len(Fr)
    bx, by, bw, bh = [float(v) * k for v in a.box.split(',')]
    ai = int(round((a.t - t0) * a.fps)); ai = min(max(ai, 0), n - 1)
    edge = lambda im: cv2.GaussianBlur(cv2.Canny(cv2.GaussianBlur(im, (3, 3), 0), 40, 120), (5, 5), 0)
    tpl0 = Fr[ai, int(by):int(by + bh), int(bx):int(bx + bw)]
    def search(frame, tpl, cx, cy, s0, r0, rad):
        best = (-2, cx, cy, s0, r0); E = edge(frame); G = frame
        for ds in (0.9, 0.95, 1.0, 1.05, 1.1):
            for dr in (-6, -3, 0, 3, 6):
                s, r = s0 * ds, r0 + dr; th, tw = tpl.shape
                M = cv2.getRotationMatrix2D((tw / 2, th / 2), r, s); nw, nh = max(8, int(tw * s)), max(8, int(th * s))
                M[0, 2] += nw / 2 - tw / 2; M[1, 2] += nh / 2 - th / 2
                tt = cv2.warpAffine(tpl, M, (nw, nh), borderMode=cv2.BORDER_REPLICATE)
                x0, y0 = int(max(0, cx - rad - nw / 2)), int(max(0, cy - rad - nh / 2)); x1, y1 = int(min(W, cx + rad + nw / 2)), int(min(H, cy + rad + nh / 2))
                if x1 - x0 <= nw or y1 - y0 <= nh: continue
                res = cv2.matchTemplate(G[y0:y1, x0:x1], tt, cv2.TM_CCOEFF_NORMED); _, mv, _, ml = cv2.minMaxLoc(res)
                if mv > best[0]: best = (mv, x0 + ml[0] + nw / 2, y0 + ml[1] + nh / 2, s, r)
        return best
    track = [None] * n; track[ai] = (1.0, bx + bw / 2, by + bh / 2, 1.0, 0.0)
    for direction in (1, -1):
        cx, cy, s, r = bx + bw / 2, by + bh / 2, 1.0, 0.0; tpl = tpl0; vx = vy = 0
        i = ai + direction
        while 0 <= i < n:
            sc, nx, ny, s, r = search(Fr[i], tpl, cx + vx, cy + vy, s, r, rad=max(24, 0.12 * W))
            if sc < 0.35: break   # lost (exit, cut, or fully occluded)
            vx, vy = nx - cx, ny - cy; cx, cy = nx, ny; track[i] = (sc, cx, cy, s, r); i += direction
    pts = [(i, *tr) for i, tr in enumerate(track) if tr]
    T = np.array([t0 + p[0] / a.fps for p in pts]); X = np.array([p[2] / k for p in pts]); Y = np.array([p[3] / k for p in pts]); S = np.array([p[4] for p in pts]); R = np.array([p[5] for p in pts]); C = np.array([p[1] for p in pts])
    # keyframe reduction (RDP on normalized x,y,scale*100,rot)
    P = np.c_[T * 200, X / SW * 1000, Y / SH * 1000, S * 100, R]
    def rdp(lo, hi, eps, keep):
        if hi <= lo + 1: return
        a_, b_ = P[lo], P[hi]; seg = b_ - a_; L = np.linalg.norm(seg) or 1
        v_ = P[lo + 1:hi] - a_; d = np.linalg.norm(v_ - np.outer((v_ @ seg) / L ** 2, seg), axis=1)
        j = int(np.argmax(d)); 
        if d[j] > eps: m = lo + 1 + j; keep.add(m); rdp(lo, m, eps, keep); rdp(m, hi, eps, keep)
    keep = {0, len(P) - 1}; rdp(0, len(P) - 1, 6.0, keep); K = sorted(keep)
    def ease(i0, i1):
        if i1 - i0 < 4: return 'step/cut'
        d = np.hypot(np.diff(X[i0:i1 + 1]), np.diff(Y[i0:i1 + 1])) + np.abs(np.diff(S[i0:i1 + 1])) * 400 + np.abs(np.diff(R[i0:i1 + 1])) * 4
        if d.sum() < 1.5: return 'hold'
        q = len(d) // 3 or 1; a_, b_, c_ = d[:q].mean(), d[q:-q].mean() if len(d) > 2 * q else d.mean(), d[-q:].mean()
        disp = np.r_[X[i0:i1 + 1] - X[i0]]; tot = X[i1] - X[i0]
        over = tot != 0 and (np.max(disp / tot) > 1.04)
        if over: return 'overshoot (back/spring)'
        if a_ > 1.6 * c_: return 'ease-out (fast start)'
        if c_ > 1.6 * a_: return 'ease-in (slow start)'
        if b_ > 1.3 * max(a_, c_): return 'ease-in-out'
        return 'linear'
    keys = [dict(t=round(float(T[i]), 3), x=round(float(X[i]), 1), y=round(float(Y[i]), 1), scale=round(float(S[i]), 3), rot=round(float(R[i]), 1), conf=round(float(C[i]), 2)) for i in K]
    for j in range(len(K) - 1): keys[j]['ease_to_next'] = ease(K[j], K[j + 1])
    out = dict(video=a.video, anchor_t=a.t, box=a.box, tracked=[round(float(T[0]), 3), round(float(T[-1]), 3)], frames=len(pts), keyframes=keys,
               dense=[[round(float(t), 3), round(float(x), 1), round(float(y), 1), round(float(s), 3), round(float(r), 1)] for t, x, y, s, r in zip(T, X, Y, S, R)])
    json.dump(out, open(a.out, 'w'), indent=1)
    print(f"tracked {len(pts)} frames {out['tracked']} -> {len(keys)} keyframes"); [print(kf) for kf in keys]
if __name__ == '__main__': main()
