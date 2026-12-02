#!/usr/bin/env python3
"""Recorta la foto de la captura de pantalla (imagen ajustada a la ventana sobre fondo negro).
  python3 crop.py Monaco  → refs/<C>/<n>.jpg para cada refs/<C>/raw/<n>.jpg con su tamaño de sel.json"""
import json, os, sys
from PIL import Image
C = sys.argv[1]; D = '/home/claude/trailer/refs/' + C
sel = {str(r['n']): r for r in json.load(open(D + '/sel.json'))}
for f in sorted(os.listdir(D + '/raw')):
    n = f[:-4]; r = sel.get(n)
    if not r: continue
    out = '%s/%s.jpg' % (D, n)
    if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(D + '/raw/' + f): continue
    im = Image.open(D + '/raw/' + f).convert('RGB'); W, H = im.size; a = r['w'] / r['h']
    if a > W / H: w, h = W, W / a
    else: w, h = H * a, H
    x0, y0 = (W - w) / 2, (H - h) / 2
    im.crop((round(x0) + 1, round(y0) + 1, round(x0 + w) - 1, round(y0 + h) - 1)).save(out, quality=94)
    print(n, im.size, '→', Image.open(out).size)
