#!/usr/bin/env python3
"""Plano de la zona de una foto: edificios de OSM (gris según altura), calles, el eje del circuito con su punto de la vuelta
y las cámaras de refs/<C>/*.json con su cono de visión. Para colocar a mano el punto y el rumbo de cada foto.
  python3 mapcam.py Monaco X Y [R=120] [ids,...]   (X, Y en coordenadas locales; o «f=0.37» para centrar en ese punto)
Salida: /home/claude/trailer/studio/map_<C>.png"""
import json, glob, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
C = sys.argv[1]
s = open(glob.glob('/home/claude/pages/a/data.*.js')[0]).read()
i = s.find('window.REAL_TRACKS='); j = s.find(';window.', i + 5)
T = [t for t in json.loads(s[i + 19:j]) if t['key'] == C][0]
X = np.array(T['x'], float); Y = np.array(T['y'], float)
d = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]; L = d[-1]
def at(f):
    t = (f % 1) * L; m = min(max(int(np.searchsorted(d, t)), 1), len(X) - 1); a = (t - d[m - 1]) / max(d[m] - d[m - 1], 1e-9)
    p = np.array([X[m - 1] + (X[m] - X[m - 1]) * a, Y[m - 1] + (Y[m] - Y[m - 1]) * a]); v = np.array([X[m] - X[m - 1], Y[m] - Y[m - 1]]); v /= np.linalg.norm(v)
    return p, v
if sys.argv[2].startswith('f='):
    cx, cy = at(float(sys.argv[2][2:]))[0]; a3 = 3
else:
    cx, cy = float(sys.argv[2]), float(sys.argv[3]); a3 = 4
RAD = float(sys.argv[a3]) if len(sys.argv) > a3 else 120
ids = sys.argv[a3 + 1].split(',') if len(sys.argv) > a3 + 1 else None
W = json.load(open(glob.glob('/home/claude/pages/t/w_%s.*.json' % C)[0]))
XF = json.load(open('/home/claude/src/xf.json'))[C]
Rm = np.array(XF['R']); S = XF['s']; Tt = np.array(XF['t']); la0, lo0 = XF['la'], XF['lo']
def local(la, lo):
    en = np.array([math.radians(lo - lo0) * 6378137 * math.cos(math.radians(la0)), math.radians(la - la0) * 6378137])
    return ((en - Tt) @ Rm) / S
SZ = 1000; k = SZ / (2 * RAD)
def P(x, y): return ((x - cx) * k + SZ / 2, SZ / 2 - (y - cy) * k)
im = Image.new('RGB', (SZ, SZ), (236, 233, 226)); g = ImageDraw.Draw(im)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
for r in W.get('r', []):
    pts = [P(r[2 + q * 2] * .1, r[3 + q * 2] * .1) for q in range((len(r) - 2) // 2)]
    len(pts) > 1 and g.line(pts, fill=(255, 255, 255), width=max(2, int(r[0] * k * .8)))
for b in W['b']:
    n = (len(b) - 3) // 2; pts = [P(b[3 + q * 2] * .1, b[4 + q * 2] * .1) for q in range(n)]
    if max(abs(p[0] - SZ / 2) for p in pts) > SZ * .8 or max(abs(p[1] - SZ / 2) for p in pts) > SZ * .8: continue
    h = b[0]; v = int(max(60, 200 - h * 2.2))
    g.polygon(pts, fill=(120, 150, 210) if b[2] >= 3 else (v, v, v - 8), outline=(60, 60, 60))
    if h >= 6:
        mx = sum(p[0] for p in pts) / n; my = sum(p[1] for p in pts) / n
        0 < mx < SZ and 0 < my < SZ and g.text((mx - 8, my - 6), '%d' % round(h), fill=(255, 255, 255) if v < 130 else (0, 0, 0), font=F)
g.line([P(x, y) for x, y in zip(X, Y)] + [P(X[0], Y[0])], fill=(40, 40, 46), width=max(3, int(9 * k)))
for q in range(0, 1000, 5):
    p, v = at(q / 1000); xy = P(*p)
    if 0 < xy[0] < SZ and 0 < xy[1] < SZ:
        g.ellipse([xy[0] - 3, xy[1] - 3, xy[0] + 3, xy[1] + 3], fill=(230, 60, 40)); g.text((xy[0] + 5, xy[1] - 7), '%.3f' % (q / 1000), fill=(200, 30, 20), font=F)
for fn in sorted(glob.glob('/home/claude/trailer/refs/%s/*.json' % C)):
    rid = os.path.basename(fn)[:-5]
    if not rid[0].isdigit() and not rid.startswith('p'): continue
    if ids and rid not in ids: continue
    try: sp = json.load(open(fn))
    except Exception: continue
    if 'photo' not in sp: continue
    if 'f' in sp:
        p, v = at(sp['f']); p = p + np.array([-v[1], v[0]]) * sp.get('off', 0); base = math.atan2(v[0], v[1])
    else:
        p = local(sp['lat'], sp['lon']); base = None
    p = p + np.array([sp.get('dx', 0), sp.get('dy', 0)])
    if 'head' in sp:
        e = np.array([math.sin(math.radians(sp['head'])), math.cos(math.radians(sp['head']))]) @ Rm; hd = math.atan2(e[0], e[1])
    else:
        hd = (base if base is not None else 0) + math.radians(sp.get('hrel', 0))
    hf = math.radians(sp.get('hfov', 60)) / 2; Lc = 60
    a = P(*p); b1 = P(p[0] + Lc * math.sin(hd - hf), p[1] + Lc * math.cos(hd - hf)); b2 = P(p[0] + Lc * math.sin(hd + hf), p[1] + Lc * math.cos(hd + hf))
    g.polygon([a, b1, b2], outline=(0, 150, 60)); g.line([a, P(p[0] + Lc * math.sin(hd), p[1] + Lc * math.cos(hd))], fill=(0, 150, 60), width=2)
    g.ellipse([a[0] - 5, a[1] - 5, a[0] + 5, a[1] + 5], fill=(0, 170, 70)); g.text((a[0] + 7, a[1] + 3), rid, fill=(0, 110, 40), font=F)
g.text((8, 8), '%s  centro (%.0f, %.0f)  radio %d m  · norte arriba (aprox.)' % (C, cx, cy, RAD), fill=(0, 0, 0), font=F)
im.save('/home/claude/trailer/studio/map_%s.png' % C)
print('/home/claude/trailer/studio/map_%s.png' % C)
