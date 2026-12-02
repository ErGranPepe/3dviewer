#!/usr/bin/env python3
"""Fotos geolocalizadas de Wikimedia Commons junto a un circuito: de la respuesta de la API (geosearch, guardada en un .json)
saca las que se hicieron a menos de MAXD metros del eje, con su punto de la vuelta, el lado y la distancia.

  python3 commons_pick.py Monaco geosearch.json [MAXD=80]

geosearch.json: la respuesta tal cual de
  https://commons.wikimedia.org/w/api.php?action=query&list=geosearch&gsbbox=N|W|S|E&gsnamespace=6&gslimit=500&format=json
(o una lista [{"title", "lat", "lon"}]). Salida: tabla ordenada por punto de la vuelta y refs/<Circuito>/candidatas.json."""
import json, glob, math, os, sys
import numpy as np

KEY, SRC = sys.argv[1], sys.argv[2]
MAXD = float(sys.argv[3]) if len(sys.argv) > 3 else 80
s = open(glob.glob('/home/claude/pages/a/data.*.js')[0]).read()
i = s.find('window.REAL_TRACKS='); j = s.find(';window.', i + 5)
T = [t for t in json.loads(s[i + 19:j]) if t['key'] == KEY][0]
X = np.array(T['x'], float); Y = np.array(T['y'], float)
d = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]; L = d[-1]
XF = json.load(open('/home/claude/src/xf.json'))[KEY]
R = np.array(XF['R']); S = XF['s']; Tt = np.array(XF['t']); la0, lo0 = XF['la'], XF['lo']; Rm = 6378137.0


def local(la, lo):
    en = np.array([math.radians(lo - lo0) * Rm * math.cos(math.radians(la0)), math.radians(la - la0) * Rm])
    return ((en - Tt) @ R) / S


raw = json.load(open(SRC))
items = raw['query']['geosearch'] if isinstance(raw, dict) else raw
out = []
for it in items:
    q = local(it['lat'], it['lon'])
    dd = np.hypot(X - q[0], Y - q[1]); k = int(np.argmin(dd))
    if dd[k] > MAXD: continue
    k2 = min(k + 1, len(X) - 1)
    hd = math.atan2(Y[k2] - Y[k], X[k2] - X[k])
    lat = -(q[0] - X[k]) * math.sin(hd) + (q[1] - Y[k]) * math.cos(hd)
    # rumbo hacia el punto de la pista 40 m más adelante (primera aproximación del encuadre)
    k3 = int(np.searchsorted(d, (d[k] + 40) % L)) % len(X)
    e = S * (np.array([X[k3] - q[0], Y[k3] - q[1]]) @ R.T)
    head = (math.degrees(math.atan2(e[0], e[1])) + 360) % 360
    out.append({'title': it['title'], 'lat': it['lat'], 'lon': it['lon'], 'f': round(d[k] / L, 4), 'dist': round(float(dd[k]), 1),
                'lado': 'izq' if lat > 0 else 'der', 'head0': round(head, 1)})
out.sort(key=lambda r: r['f'])
os.makedirs('/home/claude/trailer/refs/%s' % KEY, exist_ok=True)
json.dump(out, open('/home/claude/trailer/refs/%s/candidatas.json' % KEY, 'w'), ensure_ascii=False, indent=1)
for r in out: print('%.3f %5.1f m %s rumbo≈%5.1f  %s' % (r['f'], r['dist'], r['lado'], r['head0'], r['title'][:90]))
print(len(out), 'de', len(items), 'a menos de', MAXD, 'm de la pista')
