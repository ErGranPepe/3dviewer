#!/usr/bin/env python3
"""Comprobación de las páginas estáticas: enlaces internos, imágenes, datos estructurados, título, descripción, h1 y canónica.
   python3 check.py [carpeta]"""
import glob, json, os, re, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/pages'
BASE = 'https://ergranpepe.github.io/3dviewer'
files = [ROOT + '/index.html', ROOT + '/en/index.html', ROOT + '/reglamento-2026.html'] + sorted(glob.glob(ROOT + '/circuitos/*.html'))
bad = 0
def exists(p):
    p = p.split('#')[0].split('?')[0]
    if p.endswith('/'): return os.path.isfile(p + 'index.html')
    return os.path.isfile(p) or os.path.isfile(p + '.html') or os.path.isfile(os.path.join(p, 'index.html'))
canon = set()
for f in files:
    s = open(f, encoding='utf-8').read()
    rel = os.path.relpath(f, ROOT)
    t = re.search(r'<title>(.*?)</title>', s, re.S); d = re.search(r'<meta name="description" content="(.*?)">', s)
    c = re.search(r'<link rel="canonical" href="(.*?)">', s)
    h1 = len(re.findall(r'<h1[ >]', s))
    msgs = []
    if not t or not d or not c: msgs.append('falta título, descripción o canónica')
    if h1 != 1: msgs.append('h1 = %d' % h1)
    if c:
        if c.group(1) in canon: msgs.append('canónica repetida')
        canon.add(c.group(1))
        if not exists(ROOT + c.group(1)[len(BASE):]): msgs.append('la canónica no existe: ' + c.group(1))
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try: json.loads(m.group(1))
        except Exception as e: msgs.append('JSON-LD: ' + str(e)[:80])
    for m in re.finditer(r'(?:href|src|poster)="([^"]+)"', s):
        u = m.group(1)
        if u.startswith(BASE): tgt = ROOT + u[len(BASE):]
        elif re.match(r'^(https?:|mailto:|#|data:|javascript:)', u): continue
        else: tgt = os.path.normpath(os.path.join(os.path.dirname(f), u.split('#')[0].split('?')[0])) + ('/' if u.split('#')[0].split('?')[0].endswith('/') else '')
        if not exists(tgt): msgs.append('no existe: ' + u)
    for m in re.finditer(r'content="(%s/[^"]+\.(?:jpg|png|mp4))"' % re.escape(BASE), s):
        if not exists(ROOT + m.group(1)[len(BASE):]): msgs.append('no existe: ' + m.group(1))
    bad += len(msgs)
    print(('MAL ' if msgs else 'ok  ') + rel.ljust(48), 'título %3d  descripción %3d' % (len(t.group(1)) if t else 0, len(d.group(1)) if d else 0), ' | '.join(sorted(set(msgs)))[:300])
sm = open(ROOT + '/sitemap.xml').read()
for u in re.findall(r'<loc>(.*?)</loc>', sm):
    if not exists(ROOT + u[len(BASE):]): bad += 1; print('MAL sitemap', u)
    if u not in canon and not u.endswith('lab.html') and not u.endswith('privacidad'): bad += 1; print('MAL sitemap sin canónica igual', u)
print('errores:', bad)
