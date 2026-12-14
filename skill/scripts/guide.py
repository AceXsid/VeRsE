#!/usr/bin/env python3
"""mvr guide: write a step-by-step manual for rebuilding a video by hand.
Usage: python3 guide.py RECIPE.json OUT_DIR [--keys DIR]
RECIPE: {title, ref_url, canvas:{w,h,fps,dur}, palette:{name:hex}, fonts:[...], assets:[...],
         scenes:[{t0,t1,title,what,techniques:[ids],notes:[...]}], cannot_rebuild:[...]}
Writes MANUAL.md and a self-contained MANUAL.html (stills embedded) using techniques.json for per-tool steps.
"""
import json, sys, os, base64, glob, html, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('recipe'); ap.add_argument('out'); ap.add_argument('--keys'); a = ap.parse_args()
    R = json.load(open(a.recipe)); T = json.load(open(os.path.join(HERE, 'techniques.json'))); os.makedirs(a.out, exist_ok=True)
    used = []; [used.append(t) for s in R['scenes'] for t in s.get('techniques', []) if t not in used]
    c = R['canvas']; md = [f"# How to make it by hand: {R['title']}", '', f"Reference: {R.get('ref_url','')}", '',
        f"**Canvas** {c['w']}x{c['h']}, {c['fps']} fps, {c['dur']} s.  ", f"**Fonts** {', '.join(R.get('fonts', []))}.  ",
        '**Palette** ' + ', '.join(f"{k} `{v}`" for k, v in R.get('palette', {}).items()) + '.', '',
        '## Assets you need', *[f'- {x}' for x in R.get('assets', [])], '', '## Scene by scene', '']
    for i, s in enumerate(R['scenes'], 1):
        md += [f"### {i}. {s['title']}  ({s['t0']:.2f}-{s['t1']:.2f} s)", '', s['what'], '']
        if s.get('techniques'): md += ['Techniques: ' + ', '.join(T[t]['name'] for t in s['techniques'] if t in T), '']
        md += [f'- {n}' for n in s.get('notes', [])] + ['']
    md += ['## Technique recipes (per tool)', '']
    for t in used:
        if t not in T: continue
        d = T[t]; md += [f"### {d['name']}", '', f"*How to spot it:* {d['spot']}", '']
        for key, label in [('ae', 'After Effects'), ('resolve', 'DaVinci Resolve (free)'), ('capcut', 'CapCut (free)'), ('blender', 'Blender (free)')]:
            if key in d: md += [f'**{label}**', *[f'{j}. {x}' for j, x in enumerate(d[key], 1)], '']
        if 'free_code' in d: md += [f"**Code route (what this toolkit does):** {d['free_code']}", '']
    if R.get('cannot_rebuild'): md += ['## What cannot be copied exactly, and the closest route', *[f'- {x}' for x in R['cannot_rebuild']], '']
    open(os.path.join(a.out, 'MANUAL.md'), 'w').write('\n'.join(md))
    # HTML (self-contained)
    def esc(x): return html.escape(x)
    imgs = ''
    if a.keys:
        for p in sorted(glob.glob(os.path.join(a.keys, '*.jpg')) + glob.glob(os.path.join(a.keys, '*.png')))[:12]:
            b = base64.b64encode(open(p, 'rb').read()).decode(); mime = 'png' if p.endswith('png') else 'jpeg'
            imgs += f'<figure><img src="data:image/{mime};base64,{b}"><figcaption>{esc(os.path.basename(p))}</figcaption></figure>'
    body = []
    for line in md:
        if line.startswith('### '): body.append(f'<h3>{esc(line[4:])}</h3>')
        elif line.startswith('## '): body.append(f'<h2>{esc(line[3:])}</h2>')
        elif line.startswith('# '): body.append(f'<h1>{esc(line[2:])}</h1>')
        elif line.startswith('- ') or (line[:2].strip().rstrip('.').isdigit() and '. ' in line[:4]): body.append(f'<li>{esc(line.split(" ", 1)[1])}</li>')
        elif line.strip(): body.append(f'<p>{esc(line).replace("**", "")}</p>')
    css = 'body{font:15px/1.55 -apple-system,Inter,sans-serif;max-width:900px;margin:40px auto;padding:0 20px;color:#1b1b1b}h1{font-size:30px}h2{margin-top:36px;border-top:1px solid #ddd;padding-top:18px}h3{margin-top:22px}li{margin:3px 0}figure{display:inline-block;width:23%;margin:0 1% 12px 0;vertical-align:top}figure img{width:100%;border-radius:8px}figcaption{font-size:11px;color:#777}'
    open(os.path.join(a.out, 'MANUAL.html'), 'w').write(f'<!doctype html><meta charset="utf-8"><title>{esc(R["title"])}</title><style>{css}</style>{body[0]}<div>{imgs}</div>' + ''.join(body[1:]))
    print('wrote', a.out, len(used), 'techniques', len(R['scenes']), 'scenes')
if __name__ == '__main__': main()
