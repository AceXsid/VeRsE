#!/usr/bin/env python3
"""mvr posesolve: recover the exact 3D camera from a reference frame, using an object of known size.
Give the object's corner positions in YOUR scene's world coordinates and where they appear in the frame.
Solves focal length (FOV) by scanning, then camera pose with OpenCV solvePnP (IPPE for planar objects).
Outputs camera position, look-at target, up vector and vertical FOV in three.js conventions (Y up, camera looks down -Z).
Usage: python3 posesolve.py --size 720x1280 --world "x,y,z;x,y,z;..." --image "u,v;u,v;..." [--fov 30]
Tip: off-frame corners can be found by intersecting visible edge lines (they still constrain the solve).
"""
import argparse, json, numpy as np, cv2
def parse(s, n): return np.array([[float(v) for v in p.split(',')] for p in s.split(';')], np.float64).reshape(-1, n)
def solve(W, I, size, fov):
    w, h = size; f = (h / 2) / np.tan(np.radians(fov) / 2); K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]])
    # OpenCV camera: x right, y down, z forward. Convert world (three.js, y up) -> solve directly; pose maps world->cam.
    flag = cv2.SOLVEPNP_IPPE if len(W) == 4 and np.ptp(W[:, 2]) < 1e-9 else cv2.SOLVEPNP_ITERATIVE
    ok, rv, tv = cv2.solvePnP(W, I, K, None, flags=flag)
    if not ok: return None
    rv, tv = cv2.solvePnPRefineLM(W, I, K, None, rv, tv)
    proj, _ = cv2.projectPoints(W, rv, tv, K, None); err = float(np.sqrt(((proj.reshape(-1, 2) - I) ** 2).sum(1)).mean())
    R, _ = cv2.Rodrigues(rv); C = (-R.T @ tv).ravel()            # camera centre in world
    fwd = R.T @ np.array([0, 0, 1.0]); upv = R.T @ np.array([0, -1.0, 0])   # cv y-down -> up = -y
    return dict(fov=fov, err_px=round(err, 2), pos=C.round(4).tolist(), target=(C + fwd * np.linalg.norm(C)).round(4).tolist(), up=upv.round(4).tolist(), dist=round(float(np.linalg.norm(C)), 4))
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--size', required=True); ap.add_argument('--world', required=True); ap.add_argument('--image', required=True); ap.add_argument('--fov', type=float)
    a = ap.parse_args(); size = tuple(int(v) for v in a.size.split('x')); W = parse(a.world, 3); I = parse(a.image, 2)
    if a.fov: print(json.dumps(solve(W, I, size, a.fov))); return
    res = [r for r in (solve(W, I, size, f) for f in np.arange(12, 75, 0.5)) if r]
    best = min(res, key=lambda r: r['err_px'])
    print(json.dumps(best)); print('# fov scan (err px):', ' '.join(f"{r['fov']}:{r['err_px']}" for r in res[::8]))
if __name__ == '__main__': main()
