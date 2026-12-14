#!/usr/bin/env python3
"""mvr fontmatch: rank candidate fonts against a crop of on-screen text.
Usage: python3 fontmatch.py CROP.png "exact text in crop" FONT_DIR_OR_FILES... [--invert]
Renders the text in every font (variable fonts at several weights), fits each to the crop's ink box, and ranks by
chamfer distance between ink edges (robust to small offsets). Prints the top 10 with weight. Free fonts: Google Fonts (OFL).
"""
import sys, os, glob, argparse
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
def ink(img, invert):
    g = np.array(img.convert('L'), np.float32); g = 255 - g if not invert else g
    m = g > (g.max() * 0.45); ys, xs = np.where(m)
    if len(xs) == 0: return None
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
def render(fontpath, text, size=200, var=None):
    f = ImageFont.truetype(fontpath, size)
    if var is not None:
        try: f.set_variation_by_axes(var)
        except Exception: return None
    bb = f.getbbox(text); im = Image.new('L', (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), 255); ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), text, font=f, fill=0)
    return im
def score(a, b):
    H = 160; fa = cv2.resize(a.astype(np.uint8) * 255, (max(4, int(a.shape[1] * H / a.shape[0])), H)); fb = cv2.resize(b.astype(np.uint8) * 255, (fa.shape[1], H))
    aspect = abs(np.log((a.shape[1] / a.shape[0]) / (b.shape[1] / b.shape[0])))
    ea, eb = cv2.Canny(fa, 50, 150), cv2.Canny(fb, 50, 150)
    da, db = cv2.distanceTransform(255 - ea, cv2.DIST_L2, 3), cv2.distanceTransform(255 - eb, cv2.DIST_L2, 3)
    ch = (da[eb > 0].mean() if (eb > 0).any() else 99) + (db[ea > 0].mean() if (ea > 0).any() else 99)
    fill = abs(fa.mean() - fb.mean()) / 255 * 10
    return ch + fill + aspect * 20
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('crop'); ap.add_argument('text'); ap.add_argument('fonts', nargs='+'); ap.add_argument('--invert', action='store_true'); a = ap.parse_args()
    target = ink(Image.open(a.crop), a.invert); files = []
    for p in a.fonts: files += [p] if os.path.isfile(p) else glob.glob(p + '/**/*.[ot]tf', recursive=True) + glob.glob(p + '/**/*.woff2', recursive=True)
    res = []
    for fp in files:
        try: ImageFont.truetype(fp, 20)
        except Exception: continue
        try: axes = ImageFont.truetype(fp, 20).get_variation_axes()
        except Exception: axes = None
        variants = [None]
        if axes:
            wi = [i for i, ax in enumerate(axes) if str(ax.get('name', b'')).lower().find('weight') >= 0 or ax.get('minimum', 0) >= 100]
            variants = []
            for w in (300, 400, 500, 600, 700, 800, 900):
                v = [ax['default'] for ax in axes]
                if wi: v[wi[0]] = min(max(w, axes[wi[0]]['minimum']), axes[wi[0]]['maximum'])
                variants.append(v)
        for v in variants:
            im = render(fp, a.text, var=v)
            if im is None: continue
            m = ink(im, False)
            if m is None: continue
            res.append((score(target, m), os.path.basename(fp), v[0] if v else '-'))
    res.sort()
    seen = set()
    for s, f, w in res:
        if (f, w) in seen: continue
        seen.add((f, w)); print(f'{s:7.2f}  {f}  axes0={w}')
        if len(seen) >= 10: break
if __name__ == '__main__': main()
