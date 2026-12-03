#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recrea en el juego el encuadre de una foto real y monta el tríptico REALIDAD | ANTES | AHORA.

  python3 refcam.py refs/Monaco/160.json [old,new] [head=+2,pitch=-1,hfov=55,eye=1.7,off=1,f=.002] [--try]

ref.json:
  {"key": "Monaco", "name": "Horquilla del Fairmont", "photo": "refs/Monaco/160.jpg",
   "credit": "Foto: Autor · CC BY 2.0 · Wikimedia Commons",
   "lat": 43.7382, "lon": 7.4276,           punto desde donde se hizo la foto (o bien "f" = punto de la vuelta 0..1
   "f": 0.375, "off": -3,                   y "off" = metros a la izquierda (+) o derecha (-) del eje)
   "eye": 1.7 | "alt": 12.0,                altura sobre el suelo del juego, o altura absoluta (coordenadas del juego)
   "head": 39 | "hrel": 10,                 rumbo (grados desde el norte) o giro respecto al sentido de la carrera (+ = derecha)
   "pitch": -2, "hfov": 62, "roll": 0}      inclinación y campo de visión horizontal de la foto
Los ajustes de la línea de órdenes se suman (head, hrel, pitch, dx, dy, eye, off, f) o sustituyen (hfov, alt) y se guardan,
salvo con --try (prueba: no guarda y solo saca studio/ref_<id>_try.jpg y studio/mix_<id>.jpg).

Sesiones (cada una con su versión del juego y el circuito cargado):
  REPL=old python3 repl.py serve 4 high <raíz de la versión de ayer>
  REPL=new python3 repl.py serve 4 high /home/claude/pages"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

T = '/home/claude/trailer'
OUT = T + '/studio'
FONT = None
for f in ('/usr/share/fonts/truetype/google-fonts/BarlowCondensed-SemiBold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'):
    if os.path.exists(f): FONT = f; break
FONT2 = None
for f in ('/usr/share/fonts/truetype/google-fonts/BarlowCondensed-Regular.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf'):
    if os.path.exists(f): FONT2 = f; break


def repl(sess, *args, timeout=900):
    env = dict(os.environ, REPL=sess)
    r = subprocess.run(['python3', T + '/repl.py'] + [str(a) for a in args], capture_output=True, text=True, env=env, timeout=timeout)
    return r.stdout.strip()


def xf(key):
    XF = json.load(open('/home/claude/src/xf.json'))[key]
    return np.array(XF['R']), XF['s'], np.array(XF['t']), XF['la'], XF['lo']


def local(key, lat, lon):
    R, S, Tt, la0, lo0 = xf(key); Rm = 6378137.0
    en = np.array([math.radians(lon - lo0) * Rm * math.cos(math.radians(la0)), math.radians(lat - la0) * Rm])
    return ((en - Tt) @ R) / S


JS = '''(() => { const tr = __app.w.track, N = tr.N, a = %s; let x = a.x, y = a.y, dx = 0, dy = 1, b = 0, bd = 1e9;
  if (a.f != null) { const t = ((a.f %% 1) + 1) %% 1 * N, i = Math.floor(t) %% N, j = (i + 1) %% N, u = t - Math.floor(t);
    dx = tr.x[j] - tr.x[i], dy = tr.y[j] - tr.y[i]; const l = Math.hypot(dx, dy) || 1; dx /= l, dy /= l;
    x = tr.x[i] + (tr.x[j] - tr.x[i]) * u - dy * (a.off || 0); y = tr.y[i] + (tr.y[j] - tr.y[i]) * u + dx * (a.off || 0) }
  for (let i = 0; i < N; i++) { const d = Math.hypot(tr.x[i] - x, tr.y[i] - y); if (d < bd) bd = d, b = i }
  if (a.f == null) { const j = (b + 1) %% N; dx = tr.x[j] - tr.x[b], dy = tr.y[j] - tr.y[b]; const l = Math.hypot(dx, dy) || 1; dx /= l, dy /= l }
  const r = R3D.__luAt(x, y), hw = tr.hw || 6;
  const g = bd < hw + 8 ? tr.z[b] + (bd > hw ? .15 : 0) : (r ? r[2] : tr.z[b]);
  return [x, y, g, dx, dy, b / N, bd] })()'''


def main():
    args = [a for a in sys.argv[1:] if a != '--try']; TRY = '--try' in sys.argv
    spec_p = args[0]
    sp = json.load(open(spec_p))
    sess = (args[1] if len(args) > 1 and args[1] else 'old,new').split(',')
    if len(args) > 2 and args[2]:
        for kv in args[2].split(','):
            k, v = kv.split('='); v = float(v)
            if k in ('hfov', 'alt', 'head', 'lhead') and k not in sp: sp[k] = v
            elif k in ('hfov', 'alt'): sp[k] = v
            else: sp[k] = round(sp.get(k, 1.7 if k == 'eye' else 0) + v, 4)
        if not TRY: json.dump(sp, open(spec_p, 'w'), ensure_ascii=False, indent=1)
    if TRY: sess = sess[-1:]
    rid = sp['key'] + '_' + os.path.splitext(os.path.basename(spec_p))[0]   # con el circuito: los números de foto se repiten
    ph = Image.open(sp['photo']).convert('RGB')
    asp = ph.width / ph.height
    H = 720; W = round(H * asp)
    if W > 1400: W = 1400; H = round(W / asp)
    a = {}
    if 'f' in sp: a = {'f': sp['f'], 'off': sp.get('off', 0)}
    else:
        q = local(sp['key'], sp['lat'], sp['lon']); a = {'x': q[0] + sp.get('dx', 0), 'y': q[1] + sp.get('dy', 0)}
    R = xf(sp['key'])[0]
    pit = math.radians(sp.get('pitch', 0))
    vfov = math.degrees(2 * math.atan(math.tan(math.radians(sp['hfov']) / 2) / asp))
    for s in sess:
        sz = repl(s, 'size', W, H)
        x, y, g, dx, dy, fr, bd = json.loads(repl(s, 'js', JS % json.dumps(a)))
        if 'f' in sp: x += sp.get('dx', 0); y += sp.get('dy', 0)
        if 'look' in sp:                                      # punto al que mirar, en coordenadas locales del circuito
            d = np.array([sp['look'][0] - x, sp['look'][1] - y])
        elif 'lhead' in sp:                                   # rumbo en los ejes locales (0 = +y local, 90 = +x local)
            h = math.radians(sp['lhead']); d = np.array([math.sin(h), math.cos(h)])
        elif 'head' in sp:
            h = math.radians(sp['head'])
            d = np.array([math.sin(h), math.cos(h)]) @ R          # rumbo este-norte → ejes del circuito
        else:
            t = math.radians(sp.get('hrel', 0))                   # giro respecto al sentido de la carrera (+ = derecha)
            d = np.array([dx * math.cos(t) + dy * math.sin(t), -dx * math.sin(t) + dy * math.cos(t)])
        d = d / np.linalg.norm(d)
        z = sp['alt'] if 'alt' in sp else g + sp.get('eye', 1.7)
        cw = [x, z, y, x + d[0] * 100 * math.cos(pit), z + 100 * math.sin(pit), y + d[1] * 100 * math.cos(pit), vfov]
        nm = 'ref_%s_%s' % (rid, 'try' if TRY else s)
        shot = {'camW': cw, 'warm': 4}
        if sp.get('skip'): shot['skip'] = sp['skip']
        if os.environ.get('RAY'): shot['ray'] = json.loads(os.environ['RAY'])
        r = repl(s, 'shot', nm, json.dumps(shot))
        if os.environ.get('RAY'): print(r)
        en = (np.array([d[0], d[1]]) @ R.T)
        print(s, 'f=%.4f a %.1f m del eje, suelo %.2f, ojo a %.2f, rumbo %.0f°' % (fr, bd, g, z, (math.degrees(math.atan2(en[0], en[1])) + 360) % 360), sz, r[:120])
    if TRY: mix(ph, rid, 'try')
    else: tri(sp, rid, ph, sess)


def lab(d, xy, t, size, fill=(255, 255, 255), bg=(12, 13, 16), font=None):
    f = ImageFont.truetype(font or FONT, size)
    w = d.textlength(t, font=f)
    d.rectangle([xy[0] - 10, xy[1] - 6, xy[0] + w + 10, xy[1] + size + 8], fill=bg)
    d.text(xy, t, font=f, fill=fill)


def mix(ph, rid, s):
    # superposición foto / juego, con los bordes de la foto en amarillo (para afinar rumbo, inclinación y zoom)
    g = Image.open('%s/ref_%s_%s.jpg' % (OUT, rid, s)).convert('RGB').resize(ph.size)
    m = Image.blend(ph, g, .5)
    e = ph.convert('L').filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0)
    m.paste((255, 220, 0), mask=e)
    sb = Image.new('RGB', (ph.width * 2 + 6, ph.height), (0, 0, 0)); sb.paste(ph, (0, 0)); sb.paste(g, (ph.width + 6, 0))
    m.thumbnail((1100, 1100)); m.save('%s/mix_%s.jpg' % (OUT, rid), quality=85)
    sb.thumbnail((1400, 1400)); sb.save('%s/sbs_%s.jpg' % (OUT, rid), quality=85)
    print('%s/mix_%s.jpg' % (OUT, rid))


def tri(sp, rid, ph, sess):
    # la vista de ANTES no cambia: si ya está hecha, se reutiliza aunque esta vez solo se haya renderizado la de AHORA
    if 'old' not in sess and os.path.exists('%s/ref_%s_old.jpg' % (OUT, rid)): sess = ['old'] + list(sess)
    if 'new' not in sess and os.path.exists('%s/ref_%s_new.jpg' % (OUT, rid)): sess = list(sess) + ['new']
    H = 620
    def fit(im): return im.resize((round(im.width * H / im.height), H), Image.LANCZOS)
    P = [fit(ph)] + [fit(Image.open('%s/ref_%s_%s.jpg' % (OUT, rid, s)).convert('RGB')) for s in sess]
    names = ['REALIDAD'] + [{'old': 'ANTES', 'new': 'AHORA'}.get(s, s.upper()) for s in sess]
    gap, top, bot = 8, 64, 46
    Wt = sum(p.width for p in P) + gap * (len(P) - 1)
    S = Image.new('RGB', (Wt, H + top + bot), (12, 13, 16))
    d = ImageDraw.Draw(S)
    lab(d, (14, 14), '%s · %s' % (sp.get('circuit', sp['key']), sp.get('name', rid)), 34)
    x = 0
    for p, n in zip(P, names):
        S.paste(p, (x, top))
        lab(d, (x + 16, top + 14), n, 32, fill=(255, 210, 60) if n == 'AHORA' else (235, 235, 235))
        x += p.width + gap
    cr = sp.get('credit', '')
    CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    if any(ord(c) > 0x2FFF for c in cr) and os.path.exists(CJK): f2 = ImageFont.truetype(CJK, 20)   # títulos en japonés, chino…
    else: f2 = ImageFont.truetype(FONT2 or FONT, 22)
    d.text((14, top + H + 10), cr, font=f2, fill=(200, 200, 200))
    S.save('%s/tri_%s.jpg' % (OUT, rid), quality=88)
    mix(ph, rid, sess[-1])
    print('%s/tri_%s.jpg' % (OUT, rid))


if __name__ == '__main__':
    main()
