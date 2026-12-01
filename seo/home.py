#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Posicionamiento de la portada (index.html): título, descripción, datos estructurados, tráiler, enlaces a las
páginas de circuitos y pie. Se aplica UNA vez sobre la portada publicada (cada cambio comprueba que su texto de partida
está exactamente una vez; si no, se para sin escribir nada).   python3 home.py [/home/claude/pages/index.html]
"""
import html
import json
import re
import sys

P = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/pages/index.html'
BASE = 'https://ergranpepe.github.io/3dviewer'
PAGES = json.load(open('/home/claude/seo/pages.json', encoding='utf-8'))
DATA = json.load(open('/home/claude/seo/circdata.json', encoding='utf-8'))
s = open(P, encoding='utf-8').read()

TITLE = 'Simulador de carreras online gratis — Parrilla Neuronal'
DESC = 'Juego de carreras de monoplazas en 3D para el navegador, gratis y sin descargar: 17 circuitos reales, pilotos de IA, estrategia, lluvia y reglamento 2026.'
OGT = 'Parrilla Neuronal — Simulador de carreras gratis en el navegador'
OGD = '20 pilotos de IA, 17 circuitos reales en 3D, estrategia desde el muro de boxes, lluvia y reglamento 2026. Sin descargas ni registro.'
OLDT = 'Parrilla Neuronal — Simulador de carreras gratis en el navegador con circuitos reales'
OLDD = 'Simulador de carreras de monoplazas gratis y sin descargas: 17 circuitos reales, pilotos de IA, estrategia desde el muro de boxes, lluvia, narrador en español y modo temporada.'


def sub(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:90])
    s = s.replace(a, b)


# ---- cabecera
sub('<title>%s</title>' % OLDT, '<title>%s</title>' % TITLE)
sub('<meta name="description" content="%s">' % OLDD, '<meta name="description" content="%s">' % DESC)
sub('<link rel="canonical" href="%s/">' % BASE,
    '<link rel="canonical" href="%s/">\n<link rel="alternate" hreflang="es" href="%s/"><link rel="alternate" hreflang="en" href="%s/en/"><link rel="alternate" hreflang="x-default" href="%s/">' % (BASE, BASE, BASE, BASE))
sub('<meta property="og:type" content="website"><meta property="og:locale" content="es_ES">',
    '<meta property="og:type" content="website"><meta property="og:locale" content="es_ES"><meta property="og:site_name" content="Parrilla Neuronal">')
sub('<meta property="og:title" content="%s"><meta property="og:description" content="%s">' % (OLDT, OLDD),
    '<meta property="og:title" content="%s"><meta property="og:description" content="%s">' % (OGT, OGD))
sub('<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">',
    '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="Monoplazas en carrera en Parrilla Neuronal, un simulador de carreras gratis para el navegador">')
sub('<meta name="twitter:title" content="%s"><meta name="twitter:description" content="%s">' % (OLDT, OLDD),
    '<meta name="twitter:title" content="%s"><meta name="twitter:description" content="%s">' % (OGT, OGD))
sub('<link rel="preconnect" href="https://fonts.googleapis.com">', '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>')

# ---- preguntas frecuentes: tres nuevas (lo que la gente busca) y las de siempre
FAQ_NEW = [
    ('¿Es un juego oficial de Fórmula 1?', 'No. Es un proyecto independiente, sin relación con ningún campeonato, equipo ni organizador. Simula carreras de monoplazas con la física y los reglamentos técnicos de la F1 —el de 2026 y el de 2014-2025— en circuitos reales, pero los equipos y los pilotos son inventados.'),
    ('¿Se puede jugar online sin descargar nada?', 'Sí. Funciona en el navegador, en ordenador, móvil y tableta: abres la página y la carrera empieza. No hay que descargar, instalar ni registrarse, y es gratis.'),
    ('¿Qué tiene del reglamento de 2026?', 'El motor híbrido con 350 kW eléctricos y sin MGU-H, la batería que hay que recargar y administrar en cada vuelta, la aerodinámica activa en las rectas y el modo de adelantamiento. Puedes correr también con el reglamento de 2014-2025, con DRS.'),
]
m = re.search(r'<h3>Preguntas frecuentes</h3>\n(.*?)\n    </div>', s, re.S)
assert m
old_faq = re.findall(r'<details><summary>(.*?)</summary><p>(.*?)</p></details>', m.group(1))
assert len(old_faq) == 5, len(old_faq)
faq = [old_faq[0], FAQ_NEW[1], FAQ_NEW[0], old_faq[2], FAQ_NEW[2]] + [old_faq[1], old_faq[3], old_faq[4]]
block = '<h3>Preguntas frecuentes</h3>\n' + '\n'.join('      <details><summary>%s</summary><p>%s</p></details>' % (q, a) for q, a in faq) + '\n    </div>'
s = s[:m.start()] + block + s[m.end():]

# ---- datos estructurados
plain = lambda t: html.unescape(re.sub(r'<[^>]+>', '', t))
ld = {'@context': 'https://schema.org', '@graph': [
    {'@type': 'WebSite', '@id': BASE + '/#website', 'url': BASE + '/', 'name': 'Parrilla Neuronal', 'alternateName': 'Parrilla Neuronal, simulador de carreras', 'inLanguage': 'es',
     'description': DESC},
    {'@type': ['VideoGame', 'WebApplication'], '@id': BASE + '/#game', 'name': 'Parrilla Neuronal', 'url': BASE + '/', 'description': DESC, 'inLanguage': 'es',
     'genre': ['Carreras', 'Simulación', 'Estrategia'], 'gamePlatform': ['Navegador web', 'PC', 'Móvil', 'Tableta'], 'applicationCategory': 'GameApplication',
     'operatingSystem': 'Cualquiera con un navegador moderno', 'browserRequirements': 'Requiere JavaScript y WebGL', 'playMode': 'SinglePlayer', 'isAccessibleForFree': True,
     'image': BASE + '/og.jpg', 'screenshot': BASE + '/og.jpg', 'trailer': {'@id': BASE + '/#trailer'},
     'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'EUR', 'availability': 'https://schema.org/InStock'},
     'isPartOf': {'@id': BASE + '/#website'}},
    {'@type': 'VideoObject', '@id': BASE + '/#trailer', 'name': 'Parrilla Neuronal: tráiler del simulador',
     'description': 'Imágenes reales del simulador: la salida en Monza, una pelea rueda a rueda, Mónaco, el peralte de Zandvoort, Spa bajo la lluvia y el muro de boxes.',
     'thumbnailUrl': BASE + '/media/trailer.jpg', 'contentUrl': BASE + '/media/parrilla-neuronal-trailer.mp4', 'uploadDate': '2026-12-01T00:00:00+01:00', 'duration': 'PT22S', 'inLanguage': 'es'},
    {'@type': 'FAQPage', '@id': BASE + '/#faq', 'mainEntity': [{'@type': 'Question', 'name': plain(q), 'acceptedAnswer': {'@type': 'Answer', 'text': plain(a)}} for q, a in faq]},
    {'@type': 'ItemList', '@id': BASE + '/#circuitos', 'name': 'Circuitos del simulador',
     'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': PAGES[c['key']]['tname'], 'url': PAGES[c['key']]['url']} for i, c in enumerate(DATA)]},
]}
m = re.search(r'<script type="application/ld\+json">.*?</script>', s, re.S)
assert m and '"VideoGame"' in m.group(0)
s = s[:m.start()] + '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>' + s[m.end():]

# ---- texto de la portada
sub('<p>Pilotos de IA en 3D con física de F1, elevaciones, clima, dirección de carrera y narración en directo</p>',
    '<p>Simulador de carreras online y gratis: pilotos de IA en 3D con física de F1, clima, estrategia y narración en directo</p>')
sub('      <h2>Un fin de semana de gran premio entero, en el navegador</h2>\n      <p>Parrilla Neuronal es un simulador de carreras de monoplazas gratuito que funciona en cualquier navegador moderno, sin descargas ni registro.',
    '      <h2>Simulador de carreras online, gratis y sin descargas</h2>\n      <p><b>Un fin de semana de gran premio entero, en el navegador.</b> Parrilla Neuronal es un simulador de carreras de monoplazas gratuito que funciona en cualquier navegador moderno, sin descargas ni registro.')
sub('las longitudes coinciden con las reales con menos de un 1 % de diferencia,',
    'las longitudes coinciden con las oficiales con menos de un 1 % de diferencia (salvo Mónaco, un 2 % más corto: su eje sale de la trazada de la telemetría),')

# tráiler, justo después de la primera caja
TR = '''    <div class="box trailer">
      <div class="tr-v"><video controls preload="none" playsinline poster="media/trailer.jpg" width="540" height="960" aria-label="Tráiler de Parrilla Neuronal"><source src="media/parrilla-neuronal-trailer.mp4" type="video/mp4"></video></div>
      <div class="tr-t"><h3>Tráiler</h3>
      <p>Veintidós segundos del simulador en marcha: la salida en Monza, una pelea rueda a rueda, Mónaco, el peralte de Zandvoort, Spa bajo la lluvia y el muro de boxes. Todas las imágenes están grabadas del propio juego.</p>
      <p><a href="circuitos/">Los 17 circuitos, con sus mapas de velocidad</a> · <a href="https://www.tiktok.com/@latente.ai" target="_blank" rel="noopener">Más vídeos en TikTok</a></p></div>
    </div>
'''
a = '      <p>Puedes limitarte a ver la carrera como en la tele, dirigir un equipo desde el muro de boxes, jugar una temporada completa desarrollando el coche, o ponerte tú al volante.</p>\n    </div>\n'
sub(a, a + TR)
sub('.info details{border-bottom:1px solid var(--line,#2a3038);padding:8px 0}',
    '.info .trailer{display:grid;grid-template-columns:minmax(0,200px) minmax(0,1fr);gap:18px;align-items:center}\n'
    '.info .trailer video{display:block;width:100%;height:auto;aspect-ratio:9/16;border-radius:6px;background:#000}\n'
    '.info a{color:var(--accent,#ff6a1a)}\n.tracklist a{color:#e6eaee;text-decoration:none}.tracklist a:hover{color:var(--accent,#ff6a1a);text-decoration:underline}\n'
    '@media(max-width:560px){.info .trailer{grid-template-columns:1fr}.info .trailer .tr-v{max-width:230px;margin:0 auto}}\n'
    '.info details{border-bottom:1px solid var(--line,#2a3038);padding:8px 0}')

# ---- los 17 circuitos enlazan a su página
for c in DATA:
    a = '<li><div><b>%s</b>' % html.escape(c['name'], quote=False)
    sub(a, '<li><div><b><a href="circuitos/%s">%s</a></b>' % (PAGES[c['key']]['slug'], html.escape(c['name'], quote=False)))
sub('<h3>Los 17 circuitos</h3>', '<h3>Los 17 circuitos</h3>\n      <p>Cada uno tiene su página con el mapa de velocidades reales, las curvas una a una y la comparación con el simulador: <a href="circuitos/">ver todos los circuitos</a>.</p>')

# ---- pie
sub('<span><a href="privacidad.html">Privacidad y cookies</a></span></footer>',
    '<span><a href="circuitos/">Circuitos</a> · <a href="lab.html">Laboratorio</a> · <a href="en/" hreflang="en" lang="en">English</a> · <a href="https://www.tiktok.com/@latente.ai" target="_blank" rel="noopener">TikTok</a> · <a href="privacidad.html">Privacidad y cookies</a></span></footer>')

open(P, 'w', encoding='utf-8').write(s)
print('título', len(TITLE), '| descripción', len(DESC), '| og', len(OGT), len(OGD), '| preguntas', len(faq))
