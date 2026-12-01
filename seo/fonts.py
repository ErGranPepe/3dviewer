#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fuentes servidas desde la propia web (sin Google Fonts): copia los .woff2 necesarios de los paquetes de Fontsource
(licencia SIL Open Font 1.1) y escribe fonts/fonts.css con los mismos nombres de familia que usaba Google Fonts.

  python3 -I fonts.py <carpeta_con_los_paquetes_extraídos> [carpeta_del_sitio]

Los paquetes se bajan aparte (npm pack @fontsource/barlow @fontsource/barlow-condensed @fontsource/jetbrains-mono) y se
extraen en <carpeta>/x/<paquete>/package. De su CSS solo se toma el texto de unicode-range."""
import glob
import os
import re
import shutil
import sys

PKG = sys.argv[1]
SITE = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/pages'
OUT = os.path.join(SITE, 'fonts')
# familia, carpeta del paquete, prefijo de archivo, pesos que usa el sitio
FAM = [('Barlow Condensed', 'barlow-condensed', 'barlow-condensed', (500, 600, 700, 800)),
       ('Barlow', 'barlow', 'barlow', (400, 500, 600)),
       ('JetBrains Mono', 'jetbrains-mono', 'jetbrains-mono', (400, 600))]
SUBSETS = ('latin', 'latin-ext')          # español y nombres europeos; sin cirílico, griego ni vietnamita

os.makedirs(OUT, exist_ok=True)
css = ['/* Fuentes servidas desde este sitio (sin llamadas a terceros). Barlow, Barlow Condensed y JetBrains Mono:\n'
       '   SIL Open Font License 1.1, ver OFL-*.txt en esta carpeta. Archivos de Fontsource. */\n']
total = 0
for fam, pkg, pre, weights in FAM:
    root = glob.glob(os.path.join(PKG, 'x', 'fontsource-%s-[0-9]*' % pkg, 'package'))
    assert len(root) == 1, (pkg, root)
    root = root[0]
    shutil.copyfile(os.path.join(root, 'LICENSE'), os.path.join(OUT, 'OFL-%s.txt' % pre))
    for w in weights:
        src_css = open(os.path.join(root, '%d.css' % w), encoding='utf-8').read()
        for sub in SUBSETS:
            fn = '%s-%s-%d-normal.woff2' % (pre, sub, w)
            m = re.search(r'/\* %s-%s-%d-normal \*/\s*@font-face\s*\{(.*?)\}' % (re.escape(pre), re.escape(sub), w), src_css, re.S)
            assert m, (fn, 'sin bloque en el CSS del paquete')
            ur = re.search(r'unicode-range:\s*([^;]+);', m.group(1))
            assert ur and re.fullmatch(r'[U+0-9A-Fa-f, \-?]+', ur.group(1).strip()), (fn, 'unicode-range raro')
            shutil.copyfile(os.path.join(root, 'files', fn), os.path.join(OUT, fn))
            total += os.path.getsize(os.path.join(OUT, fn))
            css.append("@font-face{font-family:'%s';font-style:normal;font-display:swap;font-weight:%d;src:url(%s) format('woff2');unicode-range:%s}\n"
                       % (fam, w, fn, ur.group(1).strip()))
open(os.path.join(OUT, 'fonts.css'), 'w', encoding='utf-8').write(''.join(css))
print('fonts.css con', len(css) - 1, 'caras;', round(total / 1024), 'KB de woff2 en', OUT)
