#!/usr/bin/env python3
"""Edificios OSM junto a un tramo del circuito: distancia al eje, altura, lado y si el juego los descarta por estar a menos de WALL+1,2.
   python3 near.py Monaco 0.08 0.14"""
import json, glob, math, sys
import numpy as np
KEY, f0, f1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
s = open(glob.glob('/home/claude/pages/a/data.*.js')[0]).read()
i = s.find('window.REAL_TRACKS='); j = s.find(';window.', i + 5)
T = [t for t in json.loads(s[i + 19:j]) if t['key'] == KEY][0]
X = np.array(T['x']); Y = np.array(T['y']); Z = np.array(T['z']); N = len(X)
d = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]; L = d[-1]
m = re.search if False else None
import re
wf = re.search(r'"w_%s": "(t/w_%s\.[0-9a-f]+\.json)"' % (KEY, KEY), s).group(1)
W = json.load(open('/home/claude/pages/' + wf))
HW = T['hw']; WALL = HW + 1.9 if KEY == 'Monaco' else HW + 17
print('HW', HW, 'WALL', WALL, 'edificios', len(W['b']))
dem = W['dem']; h0 = dem.get('h0', 0)
def demH(x, y):
    c = (x - dem['x0']) / dem['step']; r = (y - dem['y0']) / dem['step']
    if c < 0 or r < 0 or c > dem['nx'] - 1 or r > dem['ny'] - 1: return None
    c0 = min(int(c), dem['nx'] - 2); r0 = min(int(r), dem['ny'] - 2); fc = c - c0; fr = r - r0; h = dem['h']; n = dem['nx']
    return (h[r0*n+c0]*(1-fc)*(1-fr) + h[r0*n+c0+1]*fc*(1-fr) + h[(r0+1)*n+c0]*(1-fc)*fr + h[(r0+1)*n+c0+1]*fc*fr) * .1 + h0
rows = []
for b in W['b']:
    n = (len(b) - 3) // 2
    if n < 3: continue
    P = np.array(b[3:3 + 2 * n], float).reshape(-1, 2) * .1
    # distancia de cada vértice al eje (polilínea)
    best = (1e9, 0, 0)
    for q in P:
        dd = np.hypot(X - q[0], Y - q[1]); k = int(np.argmin(dd))
        if dd[k] < best[0]: best = (dd[k], k, q)
    near, k, q = best
    fr = d[k] / L
    if not (f0 <= fr <= f1) or near > float(__import__("os").environ.get("MAXD", 40)): continue
    hd = math.atan2(Y[(k + 1) % N] - Y[k], X[(k + 1) % N] - X[k])
    lat = -(q[0] - X[k]) * math.sin(hd) + (q[1] - Y[k]) * math.cos(hd)
    gm = min((demH(p[0], p[1]) or 0) for p in P)
    rows.append((fr, near, 'izq' if lat > 0 else 'der', b[0], b[1], b[2], n, Z[k], gm, near < WALL + 1.2))
rows.sort()
print(' f      dist  lado  alto  base  tipo  vert  zPista  zDEMmin  descartado')
for r in rows: print('%.3f %6.1f  %s  %5.1f %5.1f   %d   %3d  %6.1f  %6.1f   %s' % r)
