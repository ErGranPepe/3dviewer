#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cámara real de cada foto de referencia: datos EXIF + puntos de correspondencia + ajuste por mínimos cuadrados.

  python3 pose.py init C n [force]     refs/C/n.pose.json desde EXIF (GPS, brújula, focal) o, si no hay, la ficha antigua
  python3 pose.py view C n [k] [sess]  render k veces más ancho que la foto + hoja foto|juego con rejilla (studio/pv_<id>.jpg)
  python3 pose.py add C n "pu,pv=ru,rv:etiqueta; ..."   píxel de la foto = píxel del render de 'view' → rayo en la escena
  python3 pose.py addw C n "pu,pv=x,y,z:etiqueta; ..."  píxel de la foto = punto 3D (coordenadas locales: x, y, altura)
  python3 pose.py del C n i[,j...]     quita puntos
  python3 pose.py solve C n [rot|pos|all] [cxy]         ajusta; 'cxy' deja libre el punto principal (fotos recortadas)
  python3 pose.py check C n [sess]     render a la pose ajustada, llevado al encuadre exacto de la foto; superposición y errores
  python3 pose.py tri C n              tríptico REALIDAD | ANTES | AHORA a la pose ajustada
  python3 pose.py set C n yaw=..,pitch=..  retoca a mano (solo para empezar la búsqueda)

Ejes locales del circuito: x, y (≈ este, norte, en metros) y z = altura. La escena del juego usa (x, z, y)."""
import json, math, os, sys, time, datetime
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import refcam

T = '/home/claude/trailer'
OUT = T + '/studio'
EX = json.load(open(T + '/refs/exif.json'))
TITLES = {(c, str(n)): t for c, n, t in json.load(open(T + '/refs/titles.json'))}
FONT = refcam.FONT

# factor de recorte (sensor) por cámara, para las que no dan la focal equivalente en 35 mm
CROP = {'Canon EOS REBEL T2i': 1.6, 'Canon EOS 5D Mark III': 1.0, 'Canon EOS 6D': 1.0, 'Canon EOS 5D': 1.0, 'Canon EOS 7D': 1.6,
        'Canon EOS 60D': 1.6, 'Canon EOS 20D': 1.6, 'Canon EOS 350D DIGITAL': 1.6, 'Canon EOS 400D DIGITAL': 1.6, 'Canon EOS-1D X': 1.0,
        'NIKON D3': 1.0, 'NIKON D800': 1.0, 'SLT-A55V': 1.5, 'ILCE-5000': 1.5, 'PENTAX K-7 ': 1.53, 'PENTAX K-7': 1.53,
        'FinePix A310 ': 6.06, 'FinePix F770EXR': 5.43, 'FinePix S6500fd': 4.52, 'FinePix4700 ZOOM': 4.34, 'Nokia 3250': 7.6,
        'DSC-T50': 6.0, 'DSC-T90': 5.66, 'DSC-P72': 6.5, 'Canon PowerShot SD750': 6.03, 'CX3 ': 5.71, 'Nexus S': 9.4}
for k in ('NIKON D40', 'NIKON D90', 'NIKON D5000', 'NIKON D5100', 'NIKON D5300', 'NIKON D5600', 'NIKON D3200', 'NIKON D7500'): CROP[k] = 1.5
DECL = {}   # declinación magnética (° este) por foto, calculada con el modelo WMM


def rot(yaw, pitch, roll=0.0):
    """Filas: derecha, abajo, adelante (convención OpenCV) en ejes locales (x, y, z arriba). yaw desde +y hacia +x."""
    y, p, r = map(math.radians, (yaw, pitch, roll))
    f = np.array([math.cos(p) * math.sin(y), math.cos(p) * math.cos(y), math.sin(p)])
    r0 = np.array([math.cos(y), -math.sin(y), 0.0])
    u0 = np.cross(r0, f)
    rr = math.cos(r) * r0 + math.sin(r) * u0
    uu = -math.sin(r) * r0 + math.cos(r) * u0
    return np.array([rr, -uu, f])


def K(cam, W, H, f=None):
    fp = f or (W / 2) / math.tan(math.radians(cam['hfov']) / 2)
    return np.array([[fp, 0, W / 2 + cam.get('cx', 0)], [0, fp, H / 2 + cam.get('cy', 0)], [0, 0, 1.0]])


def project(Xs, cam, W, H):
    R = rot(cam['yaw'], cam['pitch'], cam.get('roll', 0)); C = np.array([cam['x'], cam['y'], cam['z']])
    pc = (np.asarray(Xs, float) - C) @ R.T
    k = K(cam, W, H)
    z = np.maximum(pc[:, 2], 1e-3)
    return np.stack([k[0, 0] * pc[:, 0] / z + k[0, 2], k[1, 1] * pc[:, 1] / z + k[1, 2]], 1), pc[:, 2]


def load(c, n):
    return json.load(open('%s/refs/%s/%s.pose.json' % (T, c, n)))


def save(c, n, P):
    json.dump(P, open('%s/refs/%s/%s.pose.json' % (T, c, n), 'w'), ensure_ascii=False, indent=1)


def frame(ph):
    asp = ph.width / ph.height
    H = 720; W = round(H * asp)
    if W > 1400: W = 1400; H = round(W / asp)
    return W, H


def exif_time(e):
    try:
        d = datetime.datetime.strptime(e['DateTimeOriginal'][:19], '%Y:%m:%d %H:%M:%S')
        return d.year + (d.timetuple().tm_yday - 1) / 365.25
    except Exception:
        return 2020.0


def ratio(v):
    if isinstance(v, (int, float)): return float(v)
    if isinstance(v, str) and '/' in v:
        a, b = v.split('/'); return float(a) / float(b) if float(b) else 0.0
    try: return float(v)
    except Exception: return 0.0


def hfov_prior(e, W, H):
    """Campo horizontal del encuadre de la foto tal y como está en Commons (si se recortó, el campo es menor)."""
    asp = W / H
    f35 = e.get('FocalLengthIn35mmFilm')
    src = 'f35'
    if not f35 and e.get('FocalLength') and e.get('Model') in CROP:
        f35 = ratio(e['FocalLength']) * CROP[e['Model']]; src = 'focal×%.2f' % CROP[e['Model']]
    if not f35: return None, 'sin focal'
    # la equivalencia en 35 mm se define por la diagonal (43,27 mm) del fotograma original, cuyo formato puede no ser el de la foto
    w0, h0 = e.get('ImageWidth'), e.get('ImageLength')
    try: w0, h0 = int(w0), int(h0)
    except Exception: w0 = h0 = None
    if not w0 or not h0: w0, h0 = e.get('w'), e.get('h')
    a0 = w0 / h0
    diag = 43.27
    sw = diag * a0 / math.sqrt(1 + a0 * a0)        # anchura del sensor equivalente
    t0 = sw / (2 * f35)
    crop = 1.0
    if e.get('w') and w0 and e['w'] < w0 * .985 and abs(e['w'] / e['h'] - a0) > .02:
        crop = e['w'] / w0                            # recorte del autor (anchura de la foto / anchura del original)
    elif abs(e['w'] / e['h'] - a0) > .02:            # formato distinto sin tamaño original conocido: se supone recorte de la altura
        pass
    return 2 * math.degrees(math.atan(t0 * crop)), '%s %.0f mm%s' % (src, f35, ' recorte %.2f' % crop if crop < 1 else '')


def cmd_init(c, n, force=False):
    p = '%s/refs/%s/%s.pose.json' % (T, c, n)
    if os.path.exists(p) and not force:
        print('ya existe', p); return
    sp = json.load(open('%s/refs/%s/%s.json' % (T, c, n)))
    title = TITLES.get((c, str(n)), '')
    e = EX.get(title, {})
    ph = Image.open(sp['photo']); W, H = frame(ph)
    R = refcam.xf(c)[0]
    P = {'key': c, 'n': str(n), 'photo': sp['photo'], 'title': title, 'W': W, 'H': H, 'credit': sp.get('credit', ''),
         'name': sp.get('name', ''), 'circuit': sp.get('circuit', c), 'pts': [], 'notes': []}
    pri = {}
    if 'GPSLatitude' in e: lat, lon, src = e['GPSLatitude'], e['GPSLongitude'], 'gps'
    elif 'extLat' in e: lat, lon, src = float(e['extLat']), float(e['extLon']), 'commons'
    elif 'lat' in sp: lat, lon, src = sp['lat'], sp['lon'], 'ficha'
    else: lat = lon = None; src = 'ficha-f'
    a = {'x': 0, 'y': 0}
    if lat is not None:
        q = refcam.local(c, lat, lon); a = {'x': float(q[0]), 'y': float(q[1])}
    else:
        a = {'f': sp['f'], 'off': sp.get('off', 0)}
    x, y, g, dx, dy, fr, bd = json.loads(refcam.repl('new', 'js', refcam.JS % json.dumps(a)))
    if lat is None: x += sp.get('dx', 0); y += sp.get('dy', 0)
    terr = json.loads(refcam.repl('new', 'js', 'R3D.__luAt(%f,%f)' % (x, y)))
    pri.update(src=src, x=x, y=y, sxy={'gps': 15, 'commons': 40, 'ficha': 80, 'ficha-f': 80}[src], ground=g, terr=terr[2])
    # rumbo
    yaw = None; ysrc = None
    if 'GPSImgDirection' in e:
        h = ratio(e['GPSImgDirection'])
        if e.get('GPSImgDirectionRef') == 'M':
            from pygeomag import GeoMag
            dcl = GeoMag().calculate(glat=lat, glon=lon, alt=0, time=exif_time(e), allow_date_outside_lifespan=True).d
            h += dcl; ysrc = 'brújula magnética %+.1f° decl.' % dcl
        else: ysrc = 'brújula (norte verdadero)'
        d = np.array([math.sin(math.radians(h)), math.cos(math.radians(h))]) @ R
        yaw = math.degrees(math.atan2(d[0], d[1])); pri.update(yaw=yaw, syaw=15, ysrc=ysrc)
    # rumbo inicial de la ficha vieja (solo para empezar: no cuenta como dato)
    if 'look' in sp: d = np.array([sp['look'][0] - x, sp['look'][1] - y])
    elif 'lhead' in sp: d = np.array([math.sin(math.radians(sp['lhead'])), math.cos(math.radians(sp['lhead']))])
    elif 'head' in sp: d = np.array([math.sin(math.radians(sp['head'])), math.cos(math.radians(sp['head']))]) @ R
    else:
        t = math.radians(sp.get('hrel', 0)); d = np.array([dx * math.cos(t) + dy * math.sin(t), -dx * math.sin(t) + dy * math.cos(t)])
    yaw0 = math.degrees(math.atan2(d[0], d[1]))
    hf, hsrc = hfov_prior(e, W, H)
    if hf: pri.update(hfov=hf, shfov=.06, hsrc=hsrc)
    z = sp['alt'] if 'alt' in sp else g + sp.get('eye', 1.7)
    pri.update(z=g + 1.7, sz=4.0)
    P['prior'] = pri
    P['cam'] = {'x': x, 'y': y, 'z': z, 'yaw': yaw if yaw is not None else yaw0, 'pitch': sp.get('pitch', 0), 'roll': 0,
                'hfov': hf or sp.get('hfov', 62), 'cx': 0, 'cy': 0}
    P['exif'] = {k: e.get(k) for k in ('Model', 'FocalLength', 'FocalLengthIn35mmFilm', 'DigitalZoomRatio', 'GPSImgDirection',
                                        'GPSImgDirectionRef', 'GPSAltitude', 'DateTimeOriginal', 'w', 'h') if e.get(k) is not None}
    save(c, n, P)
    print(json.dumps(P['prior'], ensure_ascii=False)); print(json.dumps(P['cam']))


TZ = {'Sakhir': 'Asia/Bahrain', 'Melbourne': 'Australia/Melbourne', 'Suzuka': 'Asia/Tokyo', 'Shanghai': 'Asia/Shanghai', 'Monaco': 'Europe/Monaco',
      'Montreal': 'America/Toronto', 'Catalunya': 'Europe/Madrid', 'Spielberg': 'Europe/Vienna', 'Silverstone': 'Europe/London', 'Budapest': 'Europe/Budapest',
      'Spa': 'Europe/Brussels', 'Zandvoort': 'Europe/Amsterdam', 'Monza': 'Europe/Rome', 'Austin': 'America/Chicago', 'MexicoCity': 'America/Mexico_City',
      'SaoPaulo': 'America/Sao_Paulo', 'YasMarina': 'Asia/Dubai'}


def sunpos(lat, lon, when):
    """Rumbo (desde el norte, horario) y elevación del sol en grados; when: datetime con zona horaria (algoritmo de la NOAA)."""
    import datetime
    u = when.astimezone(datetime.timezone.utc)
    jd = u.timestamp() / 86400.0 + 2440587.5; T = (jd - 2451545.0) / 36525.0
    L0 = (280.46646 + T * (36000.76983 + T * .0003032)) % 360; M = 357.52911 + T * (35999.05029 - .0001537 * T)
    e = .016708634 - T * (.000042037 + .0000001267 * T); Mr = math.radians(M)
    C = math.sin(Mr) * (1.914602 - T * (.004817 + .000014 * T)) + math.sin(2 * Mr) * (.019993 - .000101 * T) + math.sin(3 * Mr) * .000289
    lam = L0 + C - .00569 - .00478 * math.sin(math.radians(125.04 - 1934.136 * T))
    eps = 23 + (26 + (21.448 - T * (46.815 + T * (.00059 - T * .001813))) / 60) / 60 + .00256 * math.cos(math.radians(125.04 - 1934.136 * T))
    dec = math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(lam)))
    y = math.tan(math.radians(eps) / 2) ** 2; L0r = math.radians(L0)
    eot = 4 * math.degrees(y * math.sin(2 * L0r) - 2 * e * math.sin(Mr) + 4 * e * y * math.sin(Mr) * math.cos(2 * L0r) - .5 * y * y * math.sin(4 * L0r) - 1.25 * e * e * math.sin(2 * Mr))
    tst = (u.hour * 60 + u.minute + u.second / 60 + eot + 4 * lon) % 1440
    ha = math.radians(tst / 4 - 180); la = math.radians(lat)
    cz = math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha); zen = math.acos(max(-1, min(1, cz)))
    az = math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(dec) * math.cos(la))) + 180
    return az % 360, 90 - math.degrees(zen)


def photo_sun(P):
    """Sol a la hora de la foto (EXIF DateTimeOriginal, hora local del circuito) o None."""
    import datetime
    from zoneinfo import ZoneInfo
    ex = EX.get(P.get('title', '')) or {}
    dt = ex.get('DateTimeOriginal')
    if not dt or P['key'] not in TZ: return None
    try: when = datetime.datetime.strptime(dt[:19], '%Y:%m:%d %H:%M:%S').replace(tzinfo=ZoneInfo(TZ[P['key']]))
    except ValueError: return None
    lat = ex.get('GPSLatitude') or float(ex.get('extLat') or 0); lon = ex.get('GPSLongitude') or float(ex.get('extLon') or 0)
    if not lat: return None
    az, el = sunpos(lat, lon, when)
    return (round(az, 1), round(el, 1)) if el > 2 else None


SUN = [None]   # (rumbo, elevación) que se impone en los render de las fotos (None: el sol de serie del juego)
CLOUD = [None]  # nubosidad de la foto (0 = despejado); None: la del juego


def render(sess, cam, W, H, name, k=1.0, wide=1.0, maxw=1900):
    """Render del juego para la cámara 'cam' (encuadre W×H): cámara sin alabeo y más ancha, después homografía exacta.
    wide > 1 deja el render sin deformar y más abierto (para buscar puntos). Devuelve (imagen, cámara del render)."""
    Rp = rot(cam['yaw'], cam['pitch'], cam.get('roll', 0)); Rr = rot(cam['yaw'], cam['pitch'], 0)
    Kp = K(cam, W, H)
    cs = np.array([[0, 0, 1], [W, 0, 1], [0, H, 1], [W, H, 1], [W / 2, 0, 1], [W / 2, H, 1], [0, H / 2, 1], [W, H / 2, 1]], float)
    d = (Rr @ Rp.T @ np.linalg.inv(Kp) @ cs.T).T
    tx = np.max(np.abs(d[:, 0] / d[:, 2])) * 1.04 * wide; ty = np.max(np.abs(d[:, 1] / d[:, 2])) * 1.04 * wide
    if tx / ty < 1.36: tx = 1.36 * ty                      # el juego abre el campo si el formato es más estrecho que 1,3
    fp = Kp[0, 0]
    fr = fp * k
    if 2 * fr * tx > maxw: fr = maxw / (2 * tx)
    Wr, Hr = int(round(2 * fr * tx)), int(round(2 * fr * ty))
    vf = 2 * math.degrees(math.atan(ty))
    f = Rr[2]
    cw = [cam['x'], cam['z'], cam['y'], cam['x'] + 100 * f[0], cam['z'] + 100 * f[2], cam['y'] + 100 * f[1], vf]
    sz = json.loads(refcam.repl(sess, 'size', Wr, Hr))
    refcam.repl(sess, 'js', 'R3D.__sunAt ? R3D.__sunAt(%s) : 0' % ('%f, %f' % SUN[0] if SUN[0] else 'null'))
    refcam.repl(sess, 'js', 'R3D.__cloudO = %s; 1' % ('null' if CLOUD[0] is None else float(CLOUD[0])))
    r = refcam.repl(sess, 'shot', name, json.dumps({'camW': cw, 'warm': 4}))
    im = Image.open('%s/%s.jpg' % (OUT, name)).convert('RGB')
    Wa, Ha = im.size
    fa = (Ha / 2) / ty
    rc = {'x': cam['x'], 'y': cam['y'], 'z': cam['z'], 'yaw': cam['yaw'], 'pitch': cam['pitch'], 'roll': 0, 'f': float(fa), 'W': Wa, 'H': Ha}
    return im, rc


def warp(im, rc, cam, W, H):
    import cv2
    Kr = np.array([[rc['f'], 0, rc['W'] / 2], [0, rc['f'], rc['H'] / 2], [0, 0, 1.0]])
    Hm = K(cam, W, H) @ rot(cam['yaw'], cam['pitch'], cam.get('roll', 0)) @ rot(rc['yaw'], rc['pitch'], 0).T @ np.linalg.inv(Kr)
    a = cv2.warpPerspective(np.asarray(im), Hm, (W, H), flags=cv2.INTER_AREA if rc['f'] > K(cam, W, H)[0, 0] * 1.3 else cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 0, 255))
    return Image.fromarray(a)


def grid(im, step=50, col=(255, 255, 255)):
    im = im.copy(); d = ImageDraw.Draw(im, 'RGBA'); W, H = im.size
    f = ImageFont.truetype(FONT, 15)
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill=(0, 0, 0, 90) if x % 100 else (255, 255, 0, 120), width=1)
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=(0, 0, 0, 90) if y % 100 else (255, 255, 0, 120), width=1)
    for x in range(100, W, 100):
        for y0 in (2, H // 2 - 8, H - 18):
            d.rectangle([x + 1, y0, x + 30, y0 + 16], fill=(0, 0, 0, 160)); d.text((x + 3, y0), str(x), font=f, fill=(255, 255, 0))
    for y in range(100, H, 100):
        for x0 in (2, W // 2 - 16, W - 34):
            d.rectangle([x0, y + 1, x0 + 31, y + 17], fill=(0, 0, 0, 160)); d.text((x0 + 2, y + 1), str(y), font=f, fill=(0, 255, 255))
    return im


def rid(c, n): return '%s_%s' % (c, n)


def cmd_view(c, n, k=1.6, sess='new'):
    P = load(c, n); W, H = P['W'], P['H']
    ph = Image.open(P['photo']).convert('RGB').resize((W, H), Image.LANCZOS)
    im, rc = render(sess, P['cam'], W, H, 'pv_%s_r' % rid(c, n), k=1.0, wide=k, maxw=1400)
    rc['file'] = '%s/pv_%s_r.jpg' % (OUT, rid(c, n)); P['render'] = rc; save(c, n, P)
    a = grid(ph); b = grid(im)
    # puntos ya marcados: en la foto (verde) y donde caen en el render
    da = ImageDraw.Draw(a); db = ImageDraw.Draw(b)
    f = ImageFont.truetype(FONT, 16)
    for i, q in enumerate(P['pts']):
        u, v = q['p']; da.ellipse([u - 5, v - 5, u + 5, v + 5], outline=(0, 255, 0), width=2); da.text((u + 7, v - 8), str(i), font=f, fill=(0, 255, 0))
        uv, z = project([q['X']], dict(rc, hfov=2 * math.degrees(math.atan(rc['W'] / 2 / rc['f']))), rc['W'], rc['H'])
        if z[0] > 0:
            u, v = uv[0]; db.ellipse([u - 5, v - 5, u + 5, v + 5], outline=(0, 255, 0), width=2); db.text((u + 7, v - 8), str(i), font=f, fill=(0, 255, 0))
    S = Image.new('RGB', (max(W, im.width), H + im.height + 10), (20, 20, 20)); S.paste(a, (0, 0)); S.paste(b, (0, H + 10))
    S.save('%s/pv_%s.jpg' % (OUT, rid(c, n)), quality=90)
    print('%s/pv_%s.jpg' % (OUT, rid(c, n)), 'foto %dx%d, render %dx%d (campo %.0f° vs foto %.0f°)' % (W, H, im.width, im.height,
          2 * math.degrees(math.atan(rc['W'] / 2 / rc['f'])), P['cam']['hfov']))


RAYJS = '''(rays => { const sc = R3D.__scene(), rc = new THREE.Raycaster(); rc.layers.enableAll(); rc.far = 30000; const out = [], L = [];
  const vis = o => { while (o) { if (!o.visible) return false; o = o.parent } return true };
  sc.traverse(o => { if (o.isMesh && !o.isSprite && vis(o)) { const m = Array.isArray(o.material) ? o.material[0] : o.material;
    if (m && m.visible !== false && m.colorWrite !== false && !(m.transparent && m.opacity < .35) && !(m.alphaTest > 0)) L.push(o) } });
  for (const [ox, oy, oz, dx, dy, dz] of rays) {
    rc.set(new THREE.Vector3(ox, oy, oz), new THREE.Vector3(dx, dy, dz).normalize());
    const h = rc.intersectObjects(L, false)[0];
    if (!h) { out.push(null); continue }
    const m = Array.isArray(h.object.material) ? h.object.material[0] : h.object.material, g = h.object.geometry;
    g.boundingSphere || g.computeBoundingSphere();
    out.push([h.point.x, h.point.y, h.point.z, h.distance, (h.object.name || h.object.userData.k || h.object.type) + '|' + (m && m.type || '') +
      '|' + (m && m.color ? m.color.getHexString() : '') + '|r' + Math.round(g.boundingSphere.radius * h.object.scale.x)]) }
  return out })(%s)'''


def rays_for(rc, pix):
    if rc.get('warp'):                                   # imagen ya llevada al encuadre de la foto: rayos con esa cámara
        cam = rc['cam']; R = rot(cam['yaw'], cam['pitch'], cam.get('roll', 0)); Ki = np.linalg.inv(K(cam, rc['W'], rc['H'])); out = []
        for u, v in pix:
            d = R.T @ Ki @ np.array([u, v, 1.0]); d /= np.linalg.norm(d)
            out.append([float(v2) for v2 in (cam['x'], cam['z'], cam['y'], d[0], d[2], d[1])])
        return out
    R = rot(rc['yaw'], rc['pitch'], 0); out = []
    for u, v in pix:
        d = R.T @ np.array([(u - rc['W'] / 2) / rc['f'], (v - rc['H'] / 2) / rc['f'], 1.0])
        d /= np.linalg.norm(d)
        out.append([float(v) for v in (rc['x'], rc['z'], rc['y'], d[0], d[2], d[1])])     # a ejes de la escena (x, altura, y)
    return out


def parse(s):
    out = []
    for it in s.split(';'):
        it = it.strip()
        if not it: continue
        lab = ''
        if ':' in it: it, lab = it.split(':', 1)
        a, b = it.split('=')
        out.append(([float(v) for v in a.split(',')], [float(v) for v in b.split(',')], lab.strip()))
    return out


def cmd_add(c, n, s, sess='new'):
    P = load(c, n); rc = P['render']; L = parse(s)
    hits = json.loads(refcam.repl(sess, 'js', RAYJS % json.dumps(rays_for(rc, [b for a, b, l in L]))))
    for (a, b, lab), h in zip(L, hits):
        if not h: print('  sin impacto:', lab, b); continue
        X = [h[0], h[2], h[1]]
        q = {'p': a, 'X': [round(v, 2) for v in X], 'lab': lab, 'via': 'rayo %s d=%.0f' % (h[4], h[3])}
        if lab.endswith('|v'): q['X2'] = [q['X'][0], q['X'][1], q['X'][2] + 10]; q['lab'] = lab[:-2]   # arista vertical: solo cuenta la dirección
        P['pts'].append(q)
        print('  %2d %-22s foto %s → (%.1f, %.1f, %.1f)  d=%.0f  %s' % (len(P['pts']) - 1, lab, a, X[0], X[1], X[2], h[3], h[4]))
    save(c, n, P)


def bverts(WD, i):
    b = WD['b'][i]; return [(b[3 + 2 * q] * .1, b[4 + 2 * q] * .1) for q in range((len(b) - 3) // 2)], b[0]


def ground(xy, sess='new'):
    return json.loads(refcam.repl(sess, 'js', 'JSON.stringify(%s.map(([x, y]) => R3D.__luAt(x, y)[2]))' % json.dumps([[float(a), float(b)] for a, b in xy])))


def ref3d(c, tok):
    """Punto 3D (y opcionalmente segundo punto de una línea) a partir de una referencia de texto."""
    if tok[0] == 'b':                                  # b123.4 (suelo), b123.4t (arriba), b123.4v (arista vertical)
        k = tok[1:].rstrip('tv'); i, j = k.split('.'); i, j = int(i), int(j)
        V, h = bverts(world(c), i); x, y = V[j % len(V)]; g = ground([(x, y)])[0]
        if tok.endswith('t'): return [x, y, g + h], None
        if tok.endswith('v'): return [x, y, g], [x, y, g + h]
        return [x, y, g], None
    if tok[0] == 't' and '-' in tok[1:]:              # tl0.370-0.380: borde izquierdo (o tr / t = eje) como curva
        tr = track(c); N = len(tr['x']); k = tok[1:]; side = 0
        if k[0] in 'lr': side = 1 if k[0] == 'l' else -1; k = k[1:]
        f1, f2 = [float(v) for v in k.split('-')]; C = []
        i1, i2 = int(round(f1 * N)), int(round(f2 * N))
        for i in range(i1, i2 + 1):
            i0 = i % N; j = (i0 + 1) % N; dx, dy = tr['x'][j] - tr['x'][i0], tr['y'][j] - tr['y'][i0]; L = math.hypot(dx, dy) or 1
            C.append([tr['x'][i0] - dy / L * tr['hw'] * side, tr['y'][i0] + dx / L * tr['hw'] * side, tr['z'][i0] + .05])
        return C, 'curve'
    if tok[0] == 'b' and '-' in tok:                   # b123.4-5: arista de la base (de un vértice al siguiente) como curva
        k = tok[1:]; i, js = k.split('.'); a1, a2 = [int(v) for v in js.split('-')]
        V, h = bverts(world(c), int(i)); idx = [a1]
        while idx[-1] != a2 % len(V): idx.append((idx[-1] + 1) % len(V))
        g = ground([V[j] for j in idx]); return [[V[j][0], V[j][1], gz] for j, gz in zip(idx, g)], 'curve'
    if tok[0] == 't':                                  # t0.371 eje, tl0.371 / tr0.371 bordes (izq./dcha. en el sentido de la carrera); 'v' al final = línea del borde
        tr = track(c); N = len(tr['x']); side = 0
        k = tok[1:]
        if k[0] in 'lr': side = 1 if k[0] == 'l' else -1; k = k[1:]
        line = k.endswith('v'); k = k.rstrip('v')
        fr = float(k); t = fr % 1 * N; i = int(t) % N; j = (i + 1) % N; u = t - int(t)
        x = tr['x'][i] + (tr['x'][j] - tr['x'][i]) * u; y = tr['y'][i] + (tr['y'][j] - tr['y'][i]) * u; z = tr['z'][i] + (tr['z'][j] - tr['z'][i]) * u
        dx, dy = tr['x'][j] - tr['x'][i], tr['y'][j] - tr['y'][i]; L = math.hypot(dx, dy) or 1; dx /= L; dy /= L
        hw = tr['hw']; x += -dy * hw * side; y += dx * hw * side
        if line: return [x, y, z + .05], [x + dx * 8, y + dy * 8, z + .05]
        return [x, y, z + .05], None
    v = [float(a) for a in tok.split(',')]
    if len(v) == 6: return v[:3], v[3:]
    return v, None


def cmd_addw(c, n, s):
    P = load(c, n)
    for it in s.split(';'):
        it = it.strip()
        if not it: continue
        lab = ''
        if ':' in it: it, lab = it.split(':', 1)
        a, b = it.split('=')
        b = b.strip(); q = {'p': [float(v) for v in a.split(',')], 'lab': lab.strip() or b, 'via': b}
        if b.startswith('hz'):
            q['hz'] = float(b[2:] or 0); q['X'] = [0, 0, 0]
        else:
            X, X2 = ref3d(c, b)
            if X2 == 'curve': q['C'] = [[round(float(v), 2) for v in pt] for pt in X]; q['X'] = q['C'][len(X) // 2]
            else:
                q['X'] = [round(float(v), 2) for v in X]
                if X2: q['X2'] = [round(float(v), 2) for v in X2]
        P['pts'].append(q); print('  %2d %-18s %s → %s%s' % (len(P['pts']) - 1, q['lab'], q['p'], q['X'], ' curva' if 'C' in q else ' línea' if 'X2' in q else ' horizonte' if 'hz' in q else ''))
    save(c, n, P)


def cmd_wire(c, n, Rm=260, show=None, hmin=0, tag=''):
    """Foto con los edificios (huellas OSM/Overture) y los bordes de la pista proyectados con la cámara actual."""
    P = load(c, n); cam = P['cam']; W, H = P['W'], P['H']
    ph = Image.open(P['photo']).convert('RGB').resize((W, H), Image.LANCZOS)
    im = Image.blend(ph, Image.new('RGB', ph.size, (0, 0, 0)), .35)
    d = ImageDraw.Draw(im, 'RGBA'); f = ImageFont.truetype(FONT, 13); fb = ImageFont.truetype(FONT, 16)
    WD = world(c); C = np.array([cam['x'], cam['y']])
    Rf = rot(cam['yaw'], cam['pitch'], cam.get('roll', 0))
    sel = []
    for i, b in enumerate(WD['b']):
        V, h = bverts(WD, i)
        if len(V) < 3: continue
        A = np.array(V)
        if np.min(np.hypot(*(A - C).T)) > Rm or h < hmin: continue
        # algún vértice delante de la cámara y dentro (aprox.) del campo
        sel.append(i)
    allv = [(x, y) for i in sel for (x, y) in bverts(WD, i)[0]]
    G = ground(allv) if allv else []
    k = 0; drawn = []
    for i in sel:
        V, h = bverts(WD, i); g = G[k:k + len(V)]; k += len(V)
        B = [[x, y, gz] for (x, y), gz in zip(V, g)]; Tt = [[x, y, gz + h] for (x, y), gz in zip(V, g)]
        ub, zb = project(B, cam, W, H); ut, zt = project(Tt, cam, W, H)
        vis = False
        for j in range(len(V)):
            j2 = (j + 1) % len(V)
            if zb[j] > 1 and zb[j2] > 1:
                for (p1, p2, col) in ((ub[j], ub[j2], (0, 255, 255, 200)), (ut[j], ut[j2], (255, 0, 255, 200))):
                    if max(abs(p1[0]), abs(p2[0])) < 4 * W and max(abs(p1[1]), abs(p2[1])) < 4 * H:
                        d.line([tuple(p1), tuple(p2)], fill=col, width=2); vis = vis or (0 <= p1[0] <= W and 0 <= p1[1] <= H)
            if zb[j] > 1 and abs(ub[j][0]) < 4 * W:
                d.line([tuple(ub[j]), tuple(ut[j])], fill=(255, 255, 255, 110), width=1)
                if 0 <= ub[j][0] <= W and 0 <= ub[j][1] <= H + 40: d.text((ub[j][0] + 2, min(H - 14, ub[j][1] + 1)), str(j), font=f, fill=(0, 255, 255))
        if vis:
            cxy = ut[np.argmin(ut[:, 1])] if len(ut) else None
            if cxy is not None and 0 <= cxy[0] <= W: d.text((cxy[0] + 3, max(0, cxy[1] - 18)), 'b%d·%.0fm' % (i, h), font=fb, fill=(255, 120, 255)); drawn.append(i)
    tr = track(c); N = len(tr['x'])
    for side, col in ((1, (255, 230, 0, 230)), (-1, (255, 140, 0, 230))):
        pts = []
        for i in range(N):
            j = (i + 1) % N; dx, dy = tr['x'][j] - tr['x'][i], tr['y'][j] - tr['y'][i]; L = math.hypot(dx, dy) or 1
            pts.append([tr['x'][i] - dy / L * tr['hw'] * side, tr['y'][i] + dx / L * tr['hw'] * side, tr['z'][i] + .05])
        uv, z = project(pts, cam, W, H)
        for i in range(N):
            j = (i + 1) % N
            if z[i] > .5 and z[j] > .5 and abs(uv[i][0]) < 3 * W and abs(uv[j][0]) < 3 * W: d.line([tuple(uv[i]), tuple(uv[j])], fill=col, width=2)
        for i in range(0, N, max(1, N // 400)):
            if z[i] > .5 and 0 <= uv[i][0] <= W and 0 <= uv[i][1] <= H and side == 1: d.text((uv[i][0] + 2, uv[i][1] - 14), '%.3f' % (i / N), font=f, fill=(255, 230, 0))
    for i, q in enumerate(P['pts']):
        u, v = q['p']; d.ellipse([u - 5, v - 5, u + 5, v + 5], outline=(0, 255, 0), width=2); d.text((u + 6, v + 2), str(i), font=fb, fill=(0, 255, 0))
    im.save('%s/wire_%s%s.jpg' % (OUT, rid(c, n), tag), quality=90)
    print('%s/wire_%s%s.jpg' % (OUT, rid(c, n), tag), 'edificios', drawn[:40])


def cmd_del(c, n, ids):
    P = load(c, n); ids = sorted({int(i) for i in ids.split(',')}, reverse=True)
    for i in ids: print('quito', i, P['pts'].pop(i))
    save(c, n, P)


def seg_vec(p, A, B):
    """Vector de p al punto más cercano del segmento AB (2D)."""
    t = B - A; L2 = float(np.dot(t, t))
    u = 0.0 if L2 < 1e-9 else min(1.0, max(0.0, float(np.dot(p - A, t)) / L2))
    return A + t * u - p


def residuals(P, cam):
    """Puntos: vector en px. Líneas (X, X2): distancia a la recta proyectada. Curvas ('C'): distancia a la polilínea proyectada.
    Horizonte ('hz'): distancia vertical al horizonte a esa altitud (mar = 0) en la dirección del píxel."""
    pts = [q for q in P['pts'] if q.get('w', 1) > 0]
    if not pts: return np.zeros((0, 2)), []
    W, H = P['W'], P['H']
    e = np.zeros((len(pts), 2))
    R = rot(cam['yaw'], cam['pitch'], cam.get('roll', 0)); Kc = K(cam, W, H); C = np.array([cam['x'], cam['y'], cam['z']])
    for i, q in enumerate(pts):
        p = np.array(q['p'], float)
        if 'hz' in q:
            d = R.T @ np.linalg.inv(Kc) @ np.array([p[0], p[1], 1.0]); b = math.atan2(d[0], d[1])
            D = 20000.0; X = C + np.array([math.sin(b) * D, math.cos(b) * D, q['hz'] - C[2] - D * D / (2 * 6371000 * 1.15)])
            uv, z = project([X], cam, W, H); e[i] = [0, uv[0][1] - p[1]] if z[0] > 0 else [0, 999]; continue
        if 'C' in q:
            uv, z = project(q['C'], cam, W, H)
            best = None
            for j in range(len(uv) - 1):
                if z[j] <= .3 or z[j + 1] <= .3: continue
                v = seg_vec(p, uv[j], uv[j + 1])
                if best is None or np.hypot(*v) < np.hypot(*best): best = v
            e[i] = best if best is not None else [999, 999]; continue
        uv, z = project([q['X']], cam, W, H)
        if z[0] <= 0: e[i] = [999, 999]; continue
        if q.get('X2'):
            uv2, z2 = project([q['X2']], cam, W, H)
            a, b = uv[0], uv2[0]; t = b - a; L = np.hypot(*t)
            if L < 1e-6 or z2[0] <= 0: e[i] = [999, 999]; continue
            nrm = np.array([-t[1], t[0]]) / L
            e[i] = -nrm * float(np.dot(p - a, nrm)); continue
        e[i] = uv[0] - p
    return e, pts


PRI = {}


def cmd_solve(c, n, mode='rot', cxy=False, fix=()):
    from scipy.optimize import least_squares
    P = load(c, n); pri = P['prior']; W, H = P['W'], P['H']
    names = ['yaw', 'pitch', 'roll', 'hfov'] + (['x', 'y', 'z'] if mode in ('pos', 'all') else []) + (['cx', 'cy'] if cxy else [])
    if mode == 'pos': names = ['x', 'y', 'z', 'yaw', 'pitch', 'roll'] + (['cx', 'cy'] if cxy else [])
    names = [k for k in names if k not in fix]
    for k, v in PRI.items(): pri[k] = v
    cam0 = dict(P['cam'])
    for k in fix:
        if k == 'hfov' and 'hfov' in pri: cam0['hfov'] = pri['hfov']
    SPX = 3.0

    def build(v):
        cam = dict(cam0); cam.update(dict(zip(names, v))); return cam

    def fun(v):
        cam = build(v); e, pts = residuals(P, cam)
        wv = np.array([q.get('w', 1) for q in pts], float)
        r = list((e / SPX * wv[:, None]).ravel()) if len(pts) else []
        if 'x' in names:
            r += [(cam['x'] - pri['x']) / pri['sxy'], (cam['y'] - pri['y']) / pri['sxy'], (cam['z'] - pri['z']) / pri.get('sz', 4) * .5]
        if 'yaw' in pri and 'yaw' in names:
            dy = (cam['yaw'] - pri['yaw'] + 180) % 360 - 180; r.append(dy / pri['syaw'])
        if 'hfov' in pri and 'hfov' in names: r.append((cam['hfov'] / pri['hfov'] - 1) / pri['shfov'])
        if 'roll' in names: r.append(cam['roll'] / 6.0)
        if cxy: r += [cam['cx'] / (W * .15), cam['cy'] / (H * .15)]
        return np.array(r)

    best = None
    starts = [0] if len(P['pts']) >= 3 else [0]
    if 'yaw' in names and 'yaw' not in pri: starts = [0, 40, -40, 90, -90, 150, -150]
    for dy0 in starts:
        v0 = [cam0[k] + (dy0 if k == 'yaw' else 0) for k in names]
        try:
            r = least_squares(fun, v0, loss='soft_l1', f_scale=2.0, x_scale='jac', max_nfev=4000)
        except Exception as ex:
            print('fallo', ex); continue
        if best is None or r.cost < best.cost: best = r
    cam = build(best.x); cam['yaw'] = (cam['yaw'] + 180) % 360 - 180
    e, pts = residuals(P, cam)
    d = np.hypot(e[:, 0], e[:, 1])
    # incertidumbre aproximada de los parámetros
    try:
        J = best.jac; cov = np.linalg.inv(J.T @ J); sd = np.sqrt(np.diag(cov))
    except Exception: sd = [float('nan')] * len(names)
    print('modo %s  puntos %d  error medio %.1f px  mediana %.1f  máx %.1f  (encuadre %dx%d)' % (mode, len(pts), float(np.sqrt(np.mean(d ** 2))) if len(d) else 0,
          float(np.median(d)) if len(d) else 0, float(d.max()) if len(d) else 0, W, H))
    for i, (q, di, ei) in enumerate(zip(pts, d, e)): print('  %2d %-24s %5.1f px  (%+.0f, %+.0f)' % (i, q['lab'][:24], di, ei[0], ei[1]))
    print('  ' + '  '.join('%s=%.2f±%.2f' % (k, cam[k], s) for k, s in zip(names, sd)))
    if 'x' in names: print('  posición: %.1f m del dato (%s), altura %.1f m sobre el suelo del juego' % (math.hypot(cam['x'] - pri['x'], cam['y'] - pri['y']), pri['src'], cam['z'] - pri['ground']))
    if 'yaw' in pri: print('  rumbo: %+.1f° respecto a la brújula' % ((cam['yaw'] - pri['yaw'] + 180) % 360 - 180))
    if 'hfov' in pri: print('  campo: %.1f° (EXIF %.1f°, %s)' % (cam['hfov'], pri['hfov'], pri.get('hsrc', '')))
    P['cam'] = cam; P['fit'] = {'mode': mode, 'n': len(pts), 'rms': float(np.sqrt(np.mean(d ** 2))) if len(d) else None,
                                'max': float(d.max()) if len(d) else None, 'W': W, 'when': time.strftime('%Y-%m-%d %H:%M')}
    save(c, n, P)


def cmd_set(c, n, kv):
    P = load(c, n)
    for it in kv.split(','):
        k, v = it.split('='); P['cam'][k] = float(v)
    save(c, n, P); print(P['cam'])


def cmd_check(c, n, sess='new', tag=None, sun=True):
    P = load(c, n); W, H = P['W'], P['H']; cam = P['cam']
    SUN[0] = photo_sun(P) if sun else None
    CLOUD[0] = P.get('cov') if sun else None
    ph = Image.open(P['photo']).convert('RGB').resize((W, H), Image.LANCZOS)
    im, rc = render(sess, cam, W, H, 'pc_%s_%s' % (rid(c, n), sess), k=1.25)
    g = warp(im, rc, cam, W, H)
    g.save('%s/ref_%s_%s.jpg' % (OUT, rid(c, n), tag or sess), quality=92)
    if sess != 'new' and not tag: return g
    e, pts = residuals(P, cam)
    m = Image.blend(ph, g, .5)
    ed = ph.convert('L').filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 70 else 0)
    m.paste((255, 220, 0), mask=ed)
    d = ImageDraw.Draw(m); f = ImageFont.truetype(FONT, 15)
    for i, q in enumerate(pts):
        u, v = q['p']; a, b = u + e[i][0], v + e[i][1]
        d.line([(u, v), (a, b)], fill=(255, 0, 0), width=2)
        d.ellipse([u - 5, v - 5, u + 5, v + 5], outline=(0, 255, 0), width=2); d.text((u + 7, v - 9), str(i), font=f, fill=(0, 255, 0))
        d.line([(a - 5, b), (a + 5, b)], fill=(255, 40, 40), width=2); d.line([(a, b - 5), (a, b + 5)], fill=(255, 40, 40), width=2)
    S = Image.new('RGB', (W * 2 + 8, H), (0, 0, 0)); S.paste(ph, (0, 0)); S.paste(g, (W + 8, 0))
    m.save('%s/chk_%s.jpg' % (OUT, rid(c, n)), quality=88); S.save('%s/sbs_%s.jpg' % (OUT, rid(c, n)), quality=88)
    d2 = np.hypot(e[:, 0], e[:, 1]) if len(e) else np.zeros(0)
    print('%s/chk_%s.jpg' % (OUT, rid(c, n)), '%s/sbs_%s.jpg' % (OUT, rid(c, n)), 'error medio %.1f px' % (float(np.sqrt(np.mean(d2 ** 2))) if len(d2) else -1))
    return g


def cmd_tri(c, n):
    P = load(c, n); ph = Image.open(P['photo']).convert('RGB')
    for s in ('old', 'new'): cmd_check(c, n, s, tag=s)
    sp = {'key': c, 'circuit': P.get('circuit', c), 'name': P.get('name', ''), 'credit': P.get('credit', '')}
    fit = P.get('fit') or {}
    how = {'gps': 'GPS de la foto', 'commons': 'situación en Commons', 'ficha': 'situación estimada', 'ficha-f': 'situación estimada'}[P['prior']['src']]
    if fit.get('mode') in ('pos', 'all'): how += ' + %d puntos' % fit['n']
    elif fit.get('n'): how += ', orientación con %d puntos' % fit['n']
    if fit.get('rms') is not None: how += ' (error medio %.0f px de %d)' % (fit['rms'], P['W'])
    sp['credit'] = sp['credit'] + '   ·   Cámara: ' + how
    refcam.tri(sp, rid(c, n), ph, ['old', 'new'])


def track(c, sess=None):
    """Eje de la pista tal y como está publicado (REAL_TRACKS del data.*.js): x, y, z, hw."""
    import glob
    dp = glob.glob('/home/claude/pages/a/data.*.js')[0]
    key = (dp, c)
    if key in _TRK: return _TRK[key]
    s = open(dp).read(); i = s.find('window.REAL_TRACKS='); j = s.find(';window.', i + 5)
    t = [t for t in json.loads(s[i + 19:j]) if t['key'] == c][0]
    _TRK[key] = {'k': c, 'x': t['x'], 'y': t['y'], 'z': t['z'], 'hw': t.get('hw', 6), 'L': t['L']}
    return _TRK[key]


_TRK = {}


def world(c):
    import glob
    f = sorted(glob.glob('/home/claude/pages/t/w_%s.*.json' % c))[0]
    return json.load(open(f))


def cmd_map(c, n, Rm=200, cx=None, cy=None):
    P = load(c, n); cam = P['cam']; pri = P['prior']
    cx = cam['x'] if cx is None else cx; cy = cam['y'] if cy is None else cy
    S = 1000; s = S / 2 / Rm
    def px(x, y): return (S / 2 + (x - cx) * s, S / 2 - (y - cy) * s)
    im = Image.new('RGB', (S, S), (236, 234, 226)); d = ImageDraw.Draw(im, 'RGBA'); f = ImageFont.truetype(FONT, 13)
    WD = world(c)
    for wpol in WD.get('w', []):
        pts = [px(wpol[2 * q] * .1, wpol[2 * q + 1] * .1) for q in range(len(wpol) // 2)]
        if len(pts) > 2: d.polygon(pts, fill=(150, 195, 235))
    for r0 in WD['r']:
        pts = [px(r0[2 + 2 * q] * .1, r0[3 + 2 * q] * .1) for q in range((len(r0) - 2) // 2)]
        if len(pts) > 1: d.line(pts, fill=(200, 200, 200), width=max(1, int(r0[0] * s)))
    for b in WD['b']:
        pts = [px(b[3 + 2 * q] * .1, b[4 + 2 * q] * .1) for q in range((len(b) - 3) // 2)]
        if len(pts) > 2 and any(0 <= a <= S and 0 <= c2 <= S for a, c2 in pts):
            d.polygon(pts, fill=(150, 140, 130, 150), outline=(80, 70, 60))
            if Rm <= 150:
                for q, (a, c2) in enumerate(pts):
                    if 0 <= a <= S and 0 <= c2 <= S: d.text((a + 2, c2 - 7), str(q), font=f, fill=(150, 0, 0))
                mx = sum(a for a, _ in pts) / len(pts); my = sum(c2 for _, c2 in pts) / len(pts)
                d.text((mx - 20, my + 8), 'b%d' % WD['b'].index(b), font=f, fill=(0, 0, 120))
            if b[0] > 15:
                mx = sum(a for a, _ in pts) / len(pts); my = sum(c2 for _, c2 in pts) / len(pts)
                d.text((mx - 8, my - 6), '%.0f' % b[0], font=f, fill=(40, 20, 0))
    tr = track(c)
    tp = [px(x, y) for x, y in zip(tr['x'], tr['y'])]
    d.line(tp + tp[:1], fill=(60, 60, 70), width=max(2, int(2 * tr['hw'] * s)))
    d.line(tp + tp[:1], fill=(255, 255, 255), width=1)
    N = len(tr['x'])
    for i in range(0, N, max(1, N // 60)):
        a, b2 = tp[i]
        if 0 <= a <= S and 0 <= b2 <= S: d.text((a + 4, b2 + 2), '%.2f' % (i / N), font=f, fill=(0, 0, 160))
    g0 = int(math.floor((cx - Rm) / 50) * 50)
    for gx in range(g0, int(cx + Rm) + 50, 50):
        a, _ = px(gx, 0); d.line([(a, 0), (a, S)], fill=(0, 0, 0, 40)); d.text((a + 2, 2), str(gx), font=f, fill=(0, 0, 0))
    g0 = int(math.floor((cy - Rm) / 50) * 50)
    for gy in range(g0, int(cy + Rm) + 50, 50):
        _, b2 = px(0, gy); d.line([(0, b2), (S, b2)], fill=(0, 0, 0, 40)); d.text((2, b2 + 2), str(gy), font=f, fill=(0, 0, 0))
    a, b2 = px(pri['x'], pri['y']); r = pri['sxy'] * s
    d.ellipse([a - r, b2 - r, a + r, b2 + r], outline=(0, 90, 255), width=2); d.text((a + 6, b2 - 16), pri['src'], font=f, fill=(0, 90, 255))
    a, b2 = px(cam['x'], cam['y'])
    for t in (-cam['hfov'] / 2, 0, cam['hfov'] / 2):
        h = math.radians(cam['yaw'] + t); e = px(cam['x'] + math.sin(h) * Rm * 1.5, cam['y'] + math.cos(h) * Rm * 1.5)
        d.line([(a, b2), e], fill=(220, 0, 0, 200 if t else 120), width=2 if t else 1)
    d.ellipse([a - 6, b2 - 6, a + 6, b2 + 6], fill=(220, 0, 0))
    if 'yaw' in pri:
        h = math.radians(pri['yaw']); e = px(pri['x'] + math.sin(h) * Rm, pri['y'] + math.cos(h) * Rm)
        d.line([px(pri['x'], pri['y']), e], fill=(0, 90, 255, 160), width=2)
    for i, q in enumerate(P['pts']):
        a, b2 = px(q['X'][0], q['X'][1]); d.ellipse([a - 4, b2 - 4, a + 4, b2 + 4], fill=(0, 170, 0)); d.text((a + 5, b2 - 5), str(i), font=f, fill=(0, 120, 0))
    im.save('%s/map_%s.jpg' % (OUT, rid(c, n)), quality=88); print('%s/map_%s.jpg' % (OUT, rid(c, n)))


def cmd_zoom(c, n, x0, y0, x1, y1, which='wire', z=2.0):
    """Recorte ampliado con rejilla fina (cada 10 px del encuadre de trabajo) para leer coordenadas con precisión."""
    P = load(c, n); W, H = P['W'], P['H']
    if which == 'photo': im = Image.open(P['photo']).convert('RGB').resize((W, H), Image.LANCZOS)
    elif which in ('render', 'look'): im = Image.open(P['render']['file']).convert('RGB')
    else: im = Image.open('%s/%s_%s.jpg' % (OUT, which, rid(c, n))).convert('RGB')
    cr = im.crop((x0, y0, x1, y1)).resize((int((x1 - x0) * z), int((y1 - y0) * z)), Image.LANCZOS)
    d = ImageDraw.Draw(cr, 'RGBA'); f = ImageFont.truetype(FONT, 14)
    for x in range((x0 // 10 + 1) * 10, x1, 10):
        X = (x - x0) * z; d.line([(X, 0), (X, cr.height)], fill=(255, 255, 0, 140) if x % 50 == 0 else (0, 0, 0, 60), width=1)
        if x % 50 == 0: d.text((X + 2, 2), str(x), font=f, fill=(255, 255, 0))
    for y in range((y0 // 10 + 1) * 10, y1, 10):
        Y = (y - y0) * z; d.line([(0, Y), (cr.width, Y)], fill=(0, 255, 255, 140) if y % 50 == 0 else (0, 0, 0, 60), width=1)
        if y % 50 == 0: d.text((2, Y + 2), str(y), font=f, fill=(0, 255, 255))
    fn = '%s/zoom_%s_%s.jpg' % (OUT, rid(c, n), which); cr.save(fn, quality=90); print(fn)


def cmd_look(c, n, over='', sess='new'):
    """Render a la cámara actual (o con cambios: 'z=25,yaw=50'), llevado al encuadre exacto de la foto, y hoja foto|juego con rejilla.
    Los píxeles de esta hoja valen tal cual para 'add' (se lanzan los rayos con esa misma cámara)."""
    P = load(c, n); W, H = P['W'], P['H']; cam = dict(P['cam'])
    for it in [x for x in over.split(',') if x]:
        k, v = it.split('='); cam[k] = float(v)
    ph = Image.open(P['photo']).convert('RGB').resize((W, H), Image.LANCZOS)
    im, rc = render(sess, cam, W, H, 'lk_%s' % rid(c, n), k=1.25)
    g = warp(im, rc, cam, W, H); fn = '%s/lk_%s_w.jpg' % (OUT, rid(c, n)); g.save(fn, quality=92)
    P['render'] = {'warp': True, 'cam': cam, 'W': W, 'H': H, 'file': fn}; save(c, n, P)
    S = Image.new('RGB', (W, 2 * H + 8), (20, 20, 20)); S.paste(grid(ph), (0, 0)); S.paste(grid(g), (0, H + 8))
    S.save('%s/look_%s.jpg' % (OUT, rid(c, n)), quality=88); print('%s/look_%s.jpg' % (OUT, rid(c, n)), cam)


if __name__ == '__main__':
    a = sys.argv[1:]
    cmd = a[0]; c, n = a[1], a[2]
    if cmd == 'init': cmd_init(c, n, len(a) > 3)
    elif cmd == 'view': cmd_view(c, n, float(a[3]) if len(a) > 3 else 1.6, a[4] if len(a) > 4 else 'new')
    elif cmd == 'add': cmd_add(c, n, a[3])
    elif cmd == 'addw': cmd_addw(c, n, a[3])
    elif cmd == 'del': cmd_del(c, n, a[3])
    elif cmd == 'solve':
        for x in a[4:]:
            if x.startswith('sz=') or x.startswith('sxy=') or x.startswith('syaw=') or x.startswith('shfov='): PRI[x.split('=')[0]] = float(x.split('=')[1])
        cmd_solve(c, n, a[3] if len(a) > 3 else 'rot', 'cxy' in a[4:], [k for x in a[4:] if x.startswith('fix=') for k in x[4:].split(',')])
    elif cmd == 'set': cmd_set(c, n, a[3])
    elif cmd == 'check': cmd_check(c, n, a[3] if len(a) > 3 else 'new')
    elif cmd == 'tri': cmd_tri(c, n)
    elif cmd == 'wire': cmd_wire(c, n, float(a[3]) if len(a) > 3 else 260, None, float(a[4]) if len(a) > 4 else 0, a[5] if len(a) > 5 else '')
    elif cmd == 'zoom': cmd_zoom(c, n, *map(int, a[3:7]), *(a[7:8] or ['wire']), *(map(float, a[8:9])))
    elif cmd == 'look': cmd_look(c, n, a[3] if len(a) > 3 else '')
    elif cmd == 'map': cmd_map(c, n, float(a[3]) if len(a) > 3 else 200, *(float(v) for v in a[4:6]))
