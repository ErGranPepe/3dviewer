#!/usr/bin/env python3
"""lat,lon → coordenadas locales del circuito y edificios cuya huella contiene el punto (o el más cercano)."""
import json, math, glob, re, sys
import numpy as np
KEY = sys.argv[1]
XF = json.load(open('/home/claude/src/xf.json'))[KEY]
R = np.array(XF['R']); S = XF['s']; T = np.array(XF['t']); la0, lo0 = XF['la'], XF['lo']; Rm = 6378137.0
s = open(glob.glob('/home/claude/pages/a/data.*.js')[0]).read()
wf = re.search(r'"w_%s": "(t/w_%s\.[0-9a-f]+\.json)"' % (KEY, KEY), s).group(1)
W = json.load(open('/home/claude/pages/' + wf))
def local(la, lo):
    en = np.array([math.radians(lo - lo0) * Rm * math.cos(math.radians(la0)), math.radians(la - la0) * Rm])
    return ((en - T) @ R) / S
def inside(P, x, y):
    o = False
    for i in range(len(P)):
        xi, yi = P[i]; xj, yj = P[i - 1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: o = not o
    return o
for arg in sys.argv[2:]:
    name, la, lo = arg.split(':'); la = float(la); lo = float(lo)
    q = local(la, lo)
    best = []
    for k, b in enumerate(W['b']):
        n = (len(b) - 3) // 2
        P = np.array(b[3:3 + 2 * n], float).reshape(-1, 2) * .1
        c = P.mean(0); dd = math.hypot(c[0] - q[0], c[1] - q[1])
        if dd < 120: best.append((0 if inside(P, *q) else 1, dd, k, b[0], b[1], b[2], n, W['bx'][k]))
    best.sort()
    print(name, 'local %.1f %.1f' % tuple(q))
    for r in best[:4]: print('   dentro' if r[0] == 0 else '   cerca ', 'd %.0f  idx %d  h %.1f  mh %.1f  tipo %d  vert %d  ex %s' % r[1:])
