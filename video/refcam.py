#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recrea en el juego el encuadre de una foto real y monta el tríptico REALIDAD | ANTES | AHORA.

  python3 refcam.py refs/Monaco/casino1.json [old,new] [head=+2,pitch=-1,hfov=55,eye=1.7,dx=1,dy=-2]

ref.json:
  {"key": "Monaco", "name": "Plaza del Casino", "photo": "refs/Monaco/casino1.jpg",
   "credit": "Foto: Autor · CC BY-SA 4.0 · Wikimedia Commons",
   "lat": 43.7382, "lon": 7.4276,          punto desde donde se hizo la foto
   "eye": 1.7 | "alt": 12.0,               altura sobre el suelo del juego, o altura absoluta (coordenadas del juego)
   "head": 39, "pitch": -2, "hfov": 62}    rumbo (grados desde el norte), inclinación y campo de visión horizontal de la foto
Los ajustes de la línea de órdenes se suman (head, pitch, dx, dy, eye) o sustituyen (hfov) a los del archivo y se guardan en él.

Sesiones (cada una con su versión del juego y el circuito cargado):
  REPL=old python3 repl.py serve 4 high <raíz de la versión de ayer>
  REPL=new python3 repl.py serve 4 high /home/claude/pages
Salida: studio/ref_<id>_old.jpg, studio/ref_<id>_new.jpg, studio/tri_<id>.jpg y studio/mix_<id>.jpg (foto y juego superpuestos,
para afinar el encuadre)."""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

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


def local(key, lat, lon):
    XF = json.load(open('/home/claude/src/xf.json'))[key]
    R = np.array(XF['R']); S = XF['s']; Tt = np.array(XF['t']); la0, lo0 = XF['la'], XF['lo']; Rm = 6378137.0
    en = np.array([math.radians(lon - lo0) * Rm * math.cos(math.radians(la0)), math.radians(lat - la0) * Rm])
    return ((en - Tt) @ R) / S, R


def main():
    spec_p = sys.argv[1]
    sp = json.load(open(spec_p))
    sess = (sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else 'old,new').split(',')
    if len(sys.argv) > 3:
        for kv in sys.argv[3].split(','):
            k, v = kv.split('='); v = float(v)
            if k in ('hfov',): sp[k] = v
            else: sp[k] = round(sp.get(k, 1.7 if k == 'eye' else 0) + v, 3)
        json.dump(sp, open(spec_p, 'w'), ensure_ascii=False, indent=1)
    rid = os.path.splitext(os.path.basename(spec_p))[0]
    ph = Image.open(sp['photo']).convert('RGB')
    asp = ph.width / ph.height
    H = 720; W = round(H * asp)
    if W > 1400: W = 1400; H = round(W / asp)
    q, Rm = local(sp['key'], sp['lat'], sp['lon'])
    x, y = q[0] + sp.get('dx', 0), q[1] + sp.get('dy', 0)
    h = math.radians(sp['head'])
    d = np.array([math.sin(h), math.cos(h)]) @ Rm          # rumbo este-norte → ejes del circuito
    d /= np.linalg.norm(d)
    pit = math.radians(sp.get('pitch', 0))
    vfov = math.degrees(2 * math.atan(math.tan(math.radians(sp['hfov']) / 2) / asp))
    for s in sess:
        sz = repl(s, 'size', W, H)
        # suelo: en la calzada o junto a ella (aceras, gradas bajas) la cota de la pista; fuera, la del terreno
        g = json.loads(repl(s, 'js', '''(() => { const tr = __app.w.track, x = %f, y = %f; let b = 0, bd = 1e9;
          for (let i = 0; i < tr.N; i++) { const d = Math.hypot(tr.x[i] - x, tr.y[i] - y); if (d < bd) bd = d, b = i }
          const r = R3D.__luAt(x, y), hw = tr.hw || 6;
          return bd < hw + 8 ? tr.z[b] + (bd > hw ? .15 : 0) : (r ? r[2] : tr.z[b]) })()''' % (x, y)) or 'null')
        z = sp['alt'] if 'alt' in sp else (g if g is not None else 0) + sp.get('eye', 1.7)
        cw = [x, z, y, x + d[0] * 100 * math.cos(pit), z + 100 * math.sin(pit), y + d[1] * 100 * math.cos(pit), vfov]
        r = repl(s, 'shot', 'ref_%s_%s' % (rid, s), json.dumps({'camW': cw, 'warm': 4}))
        print(s, 'suelo %.2f, ojo a %.2f, tamaño %s' % (g if g is not None else float('nan'), z, sz), r[:160])
    tri(sp, rid, ph, sess)


def lab(d, xy, t, size, fill=(255, 255, 255), bg=(12, 13, 16), font=None):
    f = ImageFont.truetype(font or FONT, size)
    w = d.textlength(t, font=f)
    d.rectangle([xy[0] - 10, xy[1] - 6, xy[0] + w + 10, xy[1] + size + 8], fill=bg)
    d.text(xy, t, font=f, fill=fill)


def tri(sp, rid, ph, sess):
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
    f2 = ImageFont.truetype(FONT2 or FONT, 22)
    d.text((14, top + H + 10), sp.get('credit', ''), font=f2, fill=(200, 200, 200))
    S.save('%s/tri_%s.jpg' % (OUT, rid), quality=88)
    # superposición foto / juego actual, con los bordes de la foto en amarillo (para afinar rumbo, inclinación y zoom)
    g = Image.open('%s/ref_%s_%s.jpg' % (OUT, rid, sess[-1])).convert('RGB').resize(ph.size)
    m = Image.blend(ph, g, .5)
    e = ph.convert('L').filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0)
    m.paste((255, 220, 0), mask=e)
    m.thumbnail((1400, 1400)); m.save('%s/mix_%s.jpg' % (OUT, rid), quality=85)
    print('%s/tri_%s.jpg' % (OUT, rid))


if __name__ == '__main__':
    main()
