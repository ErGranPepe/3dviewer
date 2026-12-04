#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pista del juego frente a la de OpenStreetMap (coordenadas reales).

  python3 osmtrack.py cmp C            desviación del eje del juego respecto a las vías de OSM (refs/C/osm_rw.json)
  python3 osmtrack.py loop C           encadena las vías de la relación del circuito en una vuelta cerrada (refs/C/osm_loop.json)
"""
import json, math, sys
import numpy as np
import refcam, pose

T = '/home/claude/trailer'


def ways(c):
    try: W = json.load(open('%s/refs/%s/osm_rw.json' % (T, c)))
    except FileNotFoundError: W = [[w[0], w[1], w[2], w[6]] for w in json.load(open('%s/refs/%s/osm_circuit.json' % (T, c)))['ways']]
    out = []
    for w in W:
        P = np.array([refcam.local(c, la, lo) for la, lo in w[3]])
        if len(P) > 1: out.append((w[0], w[1], w[2], P))
    return out


def seg_d(P, A, B):
    """Distancia de cada punto P (n×2) al segmento AB más cercano de la lista (m×2, m×2)."""
    t = B - A; L2 = np.maximum((t * t).sum(1), 1e-9)
    u = np.clip(((P[:, None, :] - A[None]) * t[None]).sum(2) / L2[None], 0, 1)
    Q = A[None] + t[None] * u[..., None]
    d = np.hypot(*(P[:, None, :] - Q).transpose(2, 0, 1))
    k = d.argmin(1)
    return d[np.arange(len(P)), k], k, Q[np.arange(len(P)), k]


def cmp(c, skip=('Voie des stands', 'Sortie des stands', 'pit')):
    tr = pose.track(c); TP = np.array([tr['x'], tr['y']]).T; N = len(TP)
    W = [w for w in ways(c) if not any(s.lower() in (w[1] or '').lower() for s in skip)]
    A = np.concatenate([w[3][:-1] for w in W]); B = np.concatenate([w[3][1:] for w in W])
    names = sum([[w[1]] * (len(w[3]) - 1) for w in W], [])
    d, k, Q = seg_d(TP, A, B)
    res = {'med': float(np.median(d)), 'p90': float(np.percentile(d, 90)), 'p95': float(np.percentile(d, 95)), 'max': float(d.max()),
           'tramos': []}
    cur = None
    for i in range(N + 1):
        i0 = i % N
        if i < N and d[i0] > 4:
            if cur is None: cur = [i0 / N, i0 / N, float(d[i0]), names[k[i0]]]
            else: cur[1] = i0 / N; cur[2] = max(cur[2], float(d[i0]))
        elif cur is not None:
            res['tramos'].append([round(cur[0], 3), round(cur[1], 3), round(cur[2], 1), cur[3]]); cur = None
    return res, d, Q


if __name__ == '__main__':
    cmd, c = sys.argv[1], sys.argv[2]
    if cmd == 'cmp':
        res, d, Q = cmp(c)
        print('%-12s mediana %.1f m · p90 %.1f · p95 %.1f · máx %.1f' % (c, res['med'], res['p90'], res['p95'], res['max']))
        for t in res['tramos']: print('   %.3f–%.3f  máx %.1f m  %s' % tuple(t))


def chain(c, skip=('Voie des stands', 'Sortie des stands')):
    """Encadena las vías (polilíneas en coordenadas locales) en una sola vuelta cerrada, uniendo extremos cercanos."""
    W = [w for w in ways(c) if w[1] not in skip]
    segs = [w[3] for w in W]
    used = [False] * len(segs)
    # empieza por la vía más cercana a la salida del juego
    tr = pose.track(c); S0 = np.array([tr['x'][0], tr['y'][0]]); S1 = np.array([tr['x'][3], tr['y'][3]])
    d0 = [np.min(np.hypot(*(s - S0).T)) for s in segs]; k = int(np.argmin(d0))
    s = segs[k]; used[k] = True
    # sentido: el de la carrera
    j = np.argmin(np.hypot(*(s - S0).T)); j2 = np.argmin(np.hypot(*(s - S1).T))
    if j2 < j: s = s[::-1]
    loop = [s]; gaps = []
    for _ in range(len(segs)):
        end = loop[-1][-1]; best = None
        for i, t in enumerate(segs):
            if used[i]: continue
            for rev in (False, True):
                a = t[::-1] if rev else t
                d = np.hypot(*(a[0] - end))
                if best is None or d < best[0]: best = (d, i, a)
        if best is None: break
        if best[0] > 40: gaps.append(round(best[0], 1)); break
        if best[0] > .5: gaps.append((round(best[0], 1), sum(len(x) for x in loop) - 1))   # (metros, índice del final antes del salto)
        used[best[1]] = True; loop.append(best[2][1:] if best[0] < .5 else best[2])
    P = np.concatenate(loop)
    unused = [W[i][1] for i in range(len(segs)) if not used[i]]
    return P, gaps, unused


def build(c, sig=2.5, blend=25.0):
    """Eje nuevo = vuelta de OSM; en los huecos de la relación (tramos que faltan en OSM) se usa el eje antiguo, fundido."""
    tr = pose.track(c); T = np.array([tr['x'], tr['y']]).T; N = len(T)
    P, gaps, unused = chain(c)
    seg = np.hypot(*np.diff(np.vstack([P, P[:1]]), axis=0).T); s = np.concatenate([[0], np.cumsum(seg)]); L = s[-1]
    n = int(L / .5); u = np.linspace(0, L, n, endpoint=False)
    D = np.stack([np.interp(u, s, np.append(P[:, 0], P[0, 0])), np.interp(u, s, np.append(P[:, 1], P[0, 1]))], 1)
    # peso del eje antiguo alrededor de cada hueco
    w = np.zeros(n)
    for g, iend in gaps:
        s0 = s[iend]; s1 = s[iend + 1]; mid = (s0 + s1) / 2; half = (s1 - s0) / 2 + blend
        dd = np.abs((u - mid + L / 2) % L - L / 2)
        w = np.maximum(w, np.clip(1 - (dd - (s1 - s0) / 2) / blend, 0, 1))
    if w.max() > 0:
        dmin, k, Q = seg_d(D, T, np.roll(T, -1, 0))
        D = D * (1 - w[:, None]) + Q * w[:, None]
    D = smooth(D, sig, L / n)
    k0 = int(np.argmin(np.hypot(*(D - T[0]).T))); D = np.roll(D, -k0, 0)
    NEW, L2 = resample(D, N)
    return NEW, L2, gaps, unused


def resample(P, n, closed=True):
    Q = np.vstack([P, P[:1]]) if closed else P
    d = np.hypot(*np.diff(Q, axis=0).T); s = np.concatenate([[0], np.cumsum(d)]); L = s[-1]
    u = np.linspace(0, L, n, endpoint=not closed)
    return np.stack([np.interp(u, s, Q[:, 0]), np.interp(u, s, Q[:, 1])], 1), L


def smooth(P, sig_m, step):
    """Suavizado gaussiano circular (sig_m en metros, step = separación entre puntos)."""
    k = max(1, int(round(3 * sig_m / step))); x = np.arange(-k, k + 1); w = np.exp(-.5 * (x * step / sig_m) ** 2); w /= w.sum()
    out = np.zeros_like(P)
    for i, wi in zip(x, w): out += wi * np.roll(P, -i, axis=0)
    return out


def curv(P):
    a = np.roll(P, 1, 0); b = P; c = np.roll(P, -1, 0)
    ab = np.hypot(*(b - a).T); bc = np.hypot(*(c - b).T); ca = np.hypot(*(a - c).T)
    cr = (b - a)[:, 0] * (c - b)[:, 1] - (b - a)[:, 1] * (c - b)[:, 0]
    return 2 * cr / np.maximum(ab * bc * ca, 1e-9)


SK = ('pit', 'box', 'kart', 'drag', 'bokszutca', 'boxen', 'voie des stands', 'sortie des stands', 'corsia', 'sopraelevata', 'junior',
      'oval', 'anello', 'paddock', 'endurance', 'inner', 'outer', 'national', 'club', 'international', 'südschleife', 'long lap',
      'moto gp chicane', 'motogp')


def snap(c, skip=SK, maxd=20.0, ang=35.0, sig=6.0, keep=(), mw=6, mode='near', T0=None, sig2=0.0, tol=.5):
    """Lleva el eje del juego a las vías de OSM del trazado de GP: desplazamiento al punto más cercano con la misma dirección,
    sin saltos (mediana), suavizado a lo largo de la vuelta y remuestreo uniforme desde la misma salida.
    mode='normal': en vez del punto más cercano, el corte de la normal del eje con la vía (sigue bien una curva más abierta o
    más larga que la del juego, donde el punto más cercano se queda en el lateral y recorta la curva)."""
    tr = pose.track(c); T = np.array([tr['x'], tr['y']], float).T if T0 is None else np.asarray(T0, float); N = len(T)
    W = [w for w in ways(c) if not any(s in (w[1] or '').lower() for s in skip) or any(k in (w[1] or '').lower() for k in keep)]
    A = np.concatenate([w[3][:-1] for w in W]); B = np.concatenate([w[3][1:] for w in W])
    WID = np.concatenate([[n] * (len(w[3]) - 1) for n, w in enumerate(W)])
    sd = B - A; sl = np.hypot(*sd.T); ok = sl > 1e-6; A, B, sd, sl, WID = A[ok], B[ok], sd[ok], sl[ok], WID[ok]; sd = sd / sl[:, None]
    tg = np.roll(T, -1, 0) - np.roll(T, 1, 0); tg /= np.hypot(*tg.T)[:, None]
    cosmin = math.cos(math.radians(ang))
    delta = np.full((N, 2), np.nan); dist = np.full(N, np.nan)
    cand = []
    for i in range(N):
        good = np.abs(sd @ tg[i]) > cosmin
        if not good.any(): cand.append(None); continue
        a, t = A[good], sd[good] * sl[good][:, None]
        if mode == 'normal':
            nv = np.array([-tg[i][1], tg[i][0]])
            den = nv[0] * t[:, 1] - nv[1] * t[:, 0]
            ap = a - T[i]
            okd = np.abs(den) > 1e-9
            den = np.where(okd, den, 1.0)
            tt = (ap[:, 0] * t[:, 1] - ap[:, 1] * t[:, 0]) / den
            uu = (ap[:, 0] * nv[1] - ap[:, 1] * nv[0]) / den
            hit = okd & (uu >= -1e-6) & (uu <= 1 + 1e-6)
            q = T[i] + tt[:, None] * nv[None]
            d = np.where(hit, np.abs(tt), np.inf)
        else:
            u = np.clip(((T[i] - a) * t).sum(1) / np.maximum((t * t).sum(1), 1e-9), 0, 1)
            q = a + t * u[:, None]; d = np.hypot(*(q - T[i]).T)
        # mejor punto de cada vía
        best = {}
        for wid, dd, qq in zip(WID[good], d, q):
            if dd < maxd and (wid not in best or dd < best[wid][0]): best[wid] = (dd, qq)
        cand.append(best or None)
    # recorrido con continuidad: se sigue en la misma vía mientras no haya otra más de 2,5 m más cerca (evita saltar a ramales)
    start = next((i for i in range(N) if cand[i] and len(cand[i]) == 1), 0)
    prev = None
    for n in range(N):
        i = (start + n) % N; cd = cand[i]
        if not cd: prev = None; continue
        wbest = min(cd, key=lambda w: cd[w][0])
        if prev is not None and prev in cd and cd[prev][0] <= cd[wbest][0] + 8.0: wbest = prev
        dd, qq = cd[wbest]; delta[i] = qq - T[i]; dist[i] = dd; prev = wbest
    cover = float(np.mean(~np.isnan(dist)))
    # mediana móvil (quita emparejamientos sueltos con otra vía) y relleno de huecos
    D = delta.copy()
    for comp in (0, 1):
        v = delta[:, comp]; out = np.full(N, np.nan)
        for i in range(N):
            w = v[[(i + k) % N for k in range(-mw, mw + 1)]]; w = w[~np.isnan(w)]
            if len(w) >= mw: out[i] = np.median(w)
        idx = np.where(~np.isnan(out))[0]
        if len(idx) < 2: return None
        x = np.concatenate([idx - N, idx, idx + N]); y = np.concatenate([out[idx]] * 3)
        D[:, comp] = np.interp(np.arange(N), x, y)
    step = np.hypot(*np.diff(np.vstack([T, T[:1]]), axis=0).T).mean()
    D6 = smooth(D, sig, step)
    if sig2:
        # suavizado adaptativo: las vías de OSM son polilíneas (cuerdas de 10-40 m) y seguirlas con σ 6 m deja dientes de sierra en la
        # curvatura (en Blanchimont el radio bajaba de 320 a 200 m). Donde el suavizado fuerte no se aparta más de 'tol' del fino se
        # usa el fuerte; donde la corrección cambia deprisa (horquillas, curvas que OSM pone en otro sitio) se queda el fino
        D2 = smooth(D, sig2, step)
        dev = np.hypot(*(D6 - D2).T)
        w = np.clip((dev - tol) / tol, 0, 1)
        w = np.clip(smooth(w[:, None], sig2, step)[:, 0] * 2.0, 0, 1)
        D6 = D2 * (1 - w)[:, None] + D6 * w[:, None]
    D = D6
    NEWp = T + D
    dense, L = resample(NEWp, N * 8)
    dense = smooth(dense, 1.0, L / (N * 8))
    k0 = int(np.argmin(np.hypot(*(dense - NEWp[0]).T))); dense = np.roll(dense, -k0, 0)
    NEW, L2 = resample(dense, N)
    return NEW, {'cover': cover, 'L_old': float(np.hypot(*np.diff(np.vstack([T, T[:1]]), axis=0).T).sum()), 'L_new': float(L2),
                 'move_med': float(np.median(np.hypot(*D.T))), 'move_max': float(np.hypot(*D.T).max())}


def dekink(NEW, T, rad=25.0, sig=10.0, kmin=1 / 40, fac=2.2):
    """Donde el eje nuevo tiene un doblez que el antiguo no tenía (curvatura > kmin y más de 'fac' veces), se suaviza solo esa zona."""
    N = len(NEW); kn = np.abs(curv(NEW)); ko = np.abs(curv(T))
    step = np.hypot(*np.diff(np.vstack([NEW, NEW[:1]]), axis=0).T).mean()
    kinks = [i for i in range(N) if kn[i] > kmin and kn[i] > fac * max(ko[[(i + q) % N for q in range(-3, 4)]].max(), 1e-3)]
    if not kinks: return NEW, []
    S = smooth(NEW, sig, step); w = np.zeros(N)
    for i in kinks:
        for q in range(-int(rad / step) * 2, int(rad / step) * 2 + 1):
            j = (i + q) % N; w[j] = max(w[j], np.clip(1 - (abs(q) * step - rad) / rad, 0, 1))
    return NEW * (1 - w[:, None]) + S * w[:, None], kinks
