#!/usr/bin/env python3
"""Eje del circuito en lat/lon cada STEP metros (para filtrar fotos de Commons en el navegador).
  python3 poly.py Monaco [STEP=40]  → [[lat,lon],...] (f del punto k = k*STEP/L) y la longitud"""
import json, glob, math, sys
import numpy as np
KEY = sys.argv[1]; STEP = float(sys.argv[2]) if len(sys.argv) > 2 else 40
s = open(glob.glob('/home/claude/pages/a/data.*.js')[0]).read()
i = s.find('window.REAL_TRACKS='); j = s.find(';window.', i + 5)
T = [t for t in json.loads(s[i + 19:j]) if t['key'] == KEY][0]
X = np.array(T['x'], float); Y = np.array(T['y'], float)
d = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]; L = d[-1]
XF = json.load(open('/home/claude/src/xf.json'))[KEY]
R = np.array(XF['R']); S = XF['s']; Tt = np.array(XF['t']); la0, lo0 = XF['la'], XF['lo']; Rm = 6378137.0
out = []
for k in range(int(L // STEP)):
    t = k * STEP; m = int(np.searchsorted(d, t)); m = min(max(m, 1), len(X) - 1)
    a = (t - d[m - 1]) / max(d[m] - d[m - 1], 1e-9)
    q = np.array([X[m - 1] + (X[m] - X[m - 1]) * a, Y[m - 1] + (Y[m] - Y[m - 1]) * a])
    en = S * (R @ q) + Tt
    out.append([round(la0 + math.degrees(en[1] / Rm), 5), round(lo0 + math.degrees(en[0] / (Rm * math.cos(math.radians(la0)))), 5)])
print(json.dumps({'L': round(L), 'step': STEP, 'p': out}, separators=(',', ':')))
