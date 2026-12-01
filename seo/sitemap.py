#!/usr/bin/env python3
"""sitemap.xml del sitio: portada, índice y páginas de circuitos, página en inglés, laboratorio y privacidad.
   python3 sitemap.py [carpeta_de_salida]   (la fecha de cada página es la de su último cambio en git; las nuevas, hoy)"""
import datetime, json, os, subprocess, sys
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
rows = [('/', 'index.html', '1.0'), ('/circuitos/', 'circuitos/index.html', '0.9')]
rows += [('/circuitos/' + p['slug'], 'circuitos/%s.html' % p['slug'], '0.8') for p in PAGES.values()]
rows += [('/reglamento-2026', 'reglamento-2026.html', '0.8'), ('/en/', 'en/index.html', '0.7'), ('/lab.html', 'lab.html', '0.7'), ('/privacidad', 'privacidad.html', '0.2')]
x = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
x += ['<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>' % (BASE, u, mod(f), pr) for u, f, pr in rows]
x.append('</urlset>')
open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(x) + '\n')
print(len(rows), 'URL')
