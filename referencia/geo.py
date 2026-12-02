#!/usr/bin/env python3
"""Puntos de la vuelta (fracción f) de un circuito → latitud, longitud y rumbo (grados desde el norte, en el sentido de la marcha).
   python3 geo.py Monaco 0.03,0.10,0.20"""
import json, math, glob, sys
import numpy as np
KEY = sys.argv[1]
FR = [float(x) for x in sys.argv[2].split(',')]
s = open(glob.glob('/home/claude/pages/a/data.*.js')[0]).read()
i = s.find('window.REAL_TRACKS='); j = s.find(';window.', i + 5)
T = [t for t in json.loads(s[i + 19:j]) if t['key'] == KEY][0]
X = np.array(T['x'], float); Y = np.array(T['y'], float)
XF = json.load(open('/home/claude/src/xf.json'))[KEY]
R = np.array(XF['R']); S = XF['s']; Tt = np.array(XF['t'])
la0, lo0 = XF['la'], XF['lo']
Rm = 6378137.0
def ll(q):
    en = S * (np.asarray(q) @ R.T) + Tt
    return la0 + math.degrees(en[1] / Rm), lo0 + math.degrees(en[0] / (Rm * math.cos(math.radians(la0))))
# resample to arc length like the game (approx: cumulative distance on the raw polyline)
d = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]
L = d[-1] + math.hypot(X[0] - X[-1], Y[0] - Y[-1])
out = []
for f in FR:
    sx = (f % 1) * L
    k = int(np.searchsorted(d, sx) - 1); k = max(0, min(k, len(X) - 2))
    t = (sx - d[k]) / max(1e-9, d[k + 1] - d[k])
    q = np.array([X[k] + (X[k + 1] - X[k]) * t, Y[k] + (Y[k + 1] - Y[k]) * t])
    v = np.array([X[k + 1] - X[k], Y[k + 1] - Y[k]])
    e = S * (v @ R.T)
    hd = (math.degrees(math.atan2(e[0], e[1])) + 360) % 360
    la, lo = ll(q)
    out.append({'f': f, 'lat': round(la, 6), 'lon': round(lo, 6), 'head': round(hd, 1)})
    print('%.3f  %.6f,%.6f  rumbo %5.1f  https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=%.6f,%.6f&heading=%.0f&pitch=0&fov=80' % (f, la, lo, hd, la, lo, hd))
print('L', round(L))
