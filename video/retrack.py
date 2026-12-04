#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pone en el juego el eje de pista corregido con OpenStreetMap y traslada todo lo que va por punto o por fracción de vuelta.

  python3 retrack.py C refs/C/new_xy.npy [--dry]

- x, y: el eje nuevo (mismo número de puntos, mismo origen que la salida actual, mismo sentido).
- L: la longitud del eje nuevo (en 3D).
- z, rl, wv, corners, drs, ref.f: se trasladan con la correspondencia antiguo→nuevo (cada punto antiguo proyectado sobre el eje nuevo).
- fit: desviación frente a OSM recalculada.
Guarda lo anterior en refs/C/track_old.json e imprime cómo quedan las tablas en metros de app.js (TUNNEL, TECPRO_ST, ESCAPE)."""
import json, glob, hashlib, os, re, subprocess, sys, math
import numpy as np
sys.path.insert(0, '/home/claude/trailer')
import osmtrack

P = '/home/claude/pages'


def load():
    dpath = glob.glob(f'{P}/a/data.*.js')[0]
    s = open(dpath).read()
    i = s.find('window.REAL_TRACKS='); j = s.find(';window.', i + 5)
    return dpath, s, i, j, json.loads(s[i + 19:j])


def mapping(OLD, NEW):
    """Fracción nueva de cada punto antiguo (proyección sobre la polilínea nueva, forzada a crecer)."""
    N = len(NEW)
    seg = np.hypot(*(np.roll(NEW, -1, 0) - NEW).T); s = np.concatenate([[0], np.cumsum(seg)]); L = s[-1]
    A = NEW; B = np.roll(NEW, -1, 0)
    d, k, Q = osmtrack.seg_d(OLD, A, B)
    t = np.hypot(*(Q - A[k]).T)
    fn = (s[k] + t) / L
    # desenrollar y forzar monotonía (la salida es la misma: fn[0] ≈ 0)
    un = np.unwrap(fn * 2 * np.pi) / (2 * np.pi)
    un -= un[0]
    mono = np.maximum.accumulate(un)
    return mono, d, L


def remap_series(vals, fo_of_new):
    """Valores definidos sobre fracciones antiguas uniformes → evaluados en las fracciones antiguas de cada punto nuevo."""
    v = np.asarray(vals, float); n = len(v)
    fo = np.arange(n) / n
    x = np.concatenate([fo - 1, fo, fo + 1]); y = np.concatenate([v, v, v])
    return np.interp(fo_of_new % 1, x, y)


def main():
    c, newp = sys.argv[1], sys.argv[2]; dry = '--dry' in sys.argv
    dpath, s, i, j, T = load()
    t = [t for t in T if t['key'] == c][0]
    OLD = np.array([t['x'], t['y']]).T; N = len(OLD)
    NEW = np.load(newp); assert len(NEW) == N
    fmap, dproj, Lxy = mapping(OLD, NEW)              # fracción nueva (en vueltas) de cada punto antiguo
    fo = np.arange(N) / N
    # inversa: fracción antigua de cada punto nuevo
    fn_new = np.arange(N) / N
    fo_of_new = np.interp(fn_new, np.concatenate([fmap - 1, fmap, fmap + 1]), np.concatenate([fo - 1, fo, fo + 1]))
    Fn = lambda f: float(np.interp(f % 1, np.concatenate([fo - 1, fo, fo + 1]), np.concatenate([fmap - 1, fmap, fmap + 1])) % 1)
    old = {k: t[k] for k in ('x', 'y', 'z', 'L', 'rl', 'wv', 'corners', 'drs', 'ref', 'fit')}
    z = remap_series(t['z'], fo_of_new)
    dz = np.diff(np.append(z, z[0])); dxy = np.hypot(*(np.roll(NEW, -1, 0) - NEW).T)
    L3 = float(np.sum(np.hypot(dxy, dz)))
    t['x'] = [round(float(v), 2) for v in NEW[:, 0]]; t['y'] = [round(float(v), 2) for v in NEW[:, 1]]
    t['z'] = [round(float(v), 2) for v in z]
    t['L'] = round(L3, 1)
    t['rl'] = [round(float(v), 2) for v in remap_series(t['rl'], fo_of_new)]
    M = len(t['wv'])
    t['wv'] = [round(float(v), 2) for v in remap_series(t['wv'], np.interp(np.arange(M) / M, fn_new, fo_of_new))]
    t['corners'] = [[cn, round(Fn(f), 6)] + rest for cn, f, *rest in t['corners']]
    t['drs'] = [[round(Fn(a), 6), round(Fn(b), 6) if b < 1 else 1.0] for a, b in t['drs']]
    if t.get('ref') and 'f' in t['ref']: t['ref']['f'] = [round(Fn(f), 5) for f in t['ref']['f']]
    print('%s: longitud %.1f → %.1f m (3D %.1f) · desplazamiento del eje: mediana %.1f m, p95 %.1f, máx %.1f' % (
        c, old['L'], Lxy, L3, np.median(dproj), np.percentile(dproj, 95), dproj.max()))
    ds_old = old['L'] / N
    def m2m(sm): return round(Fn(sm / old['L']) * L3)
    print('tablas en metros (antes → ahora): multiplica por la correspondencia; ejemplo 1432 →', m2m(1432), '· 1832 →', m2m(1832))
    json.dump({'m2m_old_L': old['L'], 'new_L': L3, 'fmap': [round(float(v), 6) for v in fmap]}, open('/home/claude/trailer/refs/%s/track_map.json' % c, 'w'))
    if dry: return
    json.dump(old, open('/home/claude/trailer/refs/%s/track_old.json' % c, 'w'))
    s2 = s[:i + 19] + json.dumps(T, separators=(',', ':'), ensure_ascii=False) + s[j:]
    hd = hashlib.sha256(s2.encode()).hexdigest()[:10]
    ndp = f'{P}/a/data.{hd}.js'
    if ndp != dpath:
        open(ndp, 'w').write(s2)
        subprocess.run(['git', '-C', P, 'rm', '-q', '--cached', dpath[len(P) + 1:]], capture_output=True)
        os.remove(dpath)
        for f in ('index.html', 'lab.html'):
            ix = open(f'{P}/{f}').read()
            if dpath[len(P) + 1:] in ix: open(f'{P}/{f}', 'w').write(ix.replace(dpath[len(P) + 1:], ndp[len(P) + 1:]))
        ix = open(f'{P}/index.html').read()
        app = re.search(r'a/app\.([0-9a-f]+)\.js', ix).group(1)
        v = app + hd[:4]
        open(f'{P}/version.json', 'w').write('{"b": "%s"}\n' % v)
        open(f'{P}/index.html', 'w').write(re.sub(r'var B="[0-9a-f]*"', 'var B="%s"' % v, ix))
        print('data ->', ndp)


if __name__ == '__main__':
    main()
