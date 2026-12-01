#!/usr/bin/env python3
"""sitemap.xml del sitio: portada, índice y páginas de circuitos, reglamento 2026, página en inglés, laboratorio y privacidad,
con la imagen principal de cada página (extensión de imágenes de Google: los mapas de circuito salen en Google Imágenes).
   python3 sitemap.py [carpeta_de_salida]   (la fecha de cada página es la de su último cambio en git; las nuevas, hoy)"""
import datetime, json, os, subprocess, sys
from xml.sax.saxutils import escape
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/pages'
BASE = 'https://ergranpepe.github.io/3dviewer'
PAGES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pages.json'), encoding='utf-8'))
today = datetime.date.today().isoformat()


def mod(f):
    try:
        dirty = subprocess.check_output(['git', '-C', OUT, 'status', '--porcelain', '--', f]).decode().strip()
        d = subprocess.check_output(['git', '-C', OUT, 'log', '-1', '--format=%cs', '--', f]).decode().strip()
        return today if dirty or not d else d
    except Exception:
        return today


# (ruta, archivo, prioridad, imagen) — la imagen solo si existe en el sitio
rows = [('/', 'index.html', '1.0', 'og.jpg'), ('/circuitos/', 'circuitos/index.html', '0.9', 'og.jpg')]
rows += [('/circuitos/' + p['slug'], 'circuitos/%s.html' % p['slug'], '0.8', 'circuitos/img/%s.jpg' % p['slug']) for p in PAGES.values()]
rows += [('/reglamento-2026', 'reglamento-2026.html', '0.8', 'og.jpg'), ('/en/', 'en/index.html', '0.7', 'og.jpg'),
         ('/lab.html', 'lab.html', '0.7', None), ('/privacidad', 'privacidad.html', '0.2', None)]
x = ['<?xml version="1.0" encoding="UTF-8"?>',
     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
for u, f, pr, img in rows:
    im = '<image:image><image:loc>%s/%s</image:loc></image:image>' % (BASE, escape(img)) if img and os.path.isfile(os.path.join(OUT, img)) else ''
    x.append('<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority>%s</url>' % (BASE, u, mod(f), pr, im))
x.append('</urlset>')
open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(x) + '\n')
print(len(rows), 'URL,', sum(1 for r in x if 'image:loc' in r), 'con imagen')
