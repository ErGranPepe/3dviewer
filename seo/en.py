#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Página de aterrizaje en inglés (en/index.html). El juego está solo en español: la página lo dice.
   python3 en.py [carpeta_de_salida]"""
import json
import os
import sys

sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
import gen  # noqa: E402

OUT = ARGS[0] if ARGS else '/home/claude/pages'
BASE = gen.BASE
URL = BASE + '/en/'
TITLE = 'Free online racing simulator with AI drivers — Parrilla Neuronal'
DESC = 'Free open-wheel racing simulator in your browser: 17 real circuits in 3D, 20 AI drivers, pit-wall strategy, rain and the 2026 rules. No download.'
ok = [gen.VALID[c['key']] for c in gen.DATA if c['key'] != 'Monaco']
MEAN = sum(abs(v['err']) for v in ok) / len(ok)

FAQ = [
    ('Is it really free?', 'Yes. There is nothing to download, install or sign up for. The project is kept alive by voluntary donations.'),
    ('Is this an official Formula 1 game?', 'No. It is an independent project with no affiliation to any championship, team or organiser. It simulates open-wheel racing with F1-style physics and technical rules (2026 and 2014-2025) on real circuits; the teams and drivers are fictional.'),
    ('Does it work on a phone?', 'Yes. Phones and tablets get a lighter graphics preset automatically. For the “High” and “Ultra” presets a computer with a dedicated graphics card is recommended.'),
    ('Is the game in English?', 'Not yet. The interface and the live commentary are in Spanish. The controls are simple enough to find your way around: choose a circuit under “Gran Premio” and press “Empezar”.'),
]
ld = {'@context': 'https://schema.org', '@graph': [
    {'@type': 'WebPage', '@id': URL, 'url': URL, 'name': TITLE, 'description': DESC, 'inLanguage': 'en', 'dateModified': gen.TODAY,
     'isPartOf': {'@type': 'WebSite', '@id': BASE + '/#website', 'name': 'Parrilla Neuronal', 'url': BASE + '/'},
     'primaryImageOfPage': {'@type': 'ImageObject', 'url': BASE + '/og.jpg', 'width': 1200, 'height': 630}},
    {'@type': ['VideoGame', 'WebApplication'], 'name': 'Parrilla Neuronal', 'url': BASE + '/', 'description': DESC, 'inLanguage': 'es', 'genre': ['Racing', 'Simulation', 'Strategy'],
     'gamePlatform': ['Web browser', 'PC', 'Mobile'], 'applicationCategory': 'GameApplication', 'operatingSystem': 'Any (modern web browser)', 'playMode': 'SinglePlayer', 'isAccessibleForFree': True,
     'image': BASE + '/og.jpg', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'EUR', 'availability': 'https://schema.org/InStock'}},
    {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]}]}

e = gen.esc
H = ['<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
     '<title>%s</title>\n<meta name="description" content="%s">\n<link rel="canonical" href="%s">\n' % (e(TITLE), e(DESC), URL),
     '<link rel="alternate" hreflang="es" href="%s/"><link rel="alternate" hreflang="en" href="%s"><link rel="alternate" hreflang="x-default" href="%s/">\n' % (BASE, URL, BASE),
     '<meta name="theme-color" content="#0c0f12">\n<meta property="og:type" content="website"><meta property="og:locale" content="en_US"><meta property="og:site_name" content="Parrilla Neuronal">\n'
     '<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:url" content="%s">\n' % (e(TITLE), e(DESC), URL),
     '<meta property="og:image" content="%s/og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">\n' % BASE,
     '<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="%s"><meta name="twitter:description" content="%s"><meta name="twitter:image" content="%s/og.jpg">\n' % (e(TITLE), e(DESC), BASE),
     '<link rel="icon" href="../icon.svg" type="image/svg+xml">\n<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
     '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&family=Barlow:wght@400;500;600&display=swap">\n'
     '<link rel="stylesheet" href="../circuitos/c.css?v=%s">\n' % gen.CSSV,
     '<style>.tr{display:grid;grid-template-columns:minmax(0,230px) minmax(0,1fr);gap:22px;align-items:center;margin:22px 0}.tr video{display:block;width:100%;height:auto;aspect-ratio:9/16;border-radius:8px;background:#000}'
     '.note{font-size:14px;color:#8b97a4}details{border-bottom:1px solid #262d35;padding:10px 0;max-width:72ch}summary{cursor:pointer;font-weight:600}details p{margin:8px 0 0}'
     '@media(max-width:600px){.tr{grid-template-columns:1fr}.tr div:first-child{max-width:240px}}</style>\n',
     '<script type="application/ld+json">%s</script>\n</head>\n<body>\n<div class="wrap">\n' % json.dumps(ld, ensure_ascii=False),
     '<header class="top"><a class="brand" href="../">Parrilla <span>Neuronal</span></a><nav aria-label="Sections"><a href="../circuitos/" hreflang="es">Circuits</a><a class="hide" href="../" hreflang="es" lang="es">Español</a><a class="btn sm" href="../">Play free</a></nav></header>\n<main>\n',
     '<h1>Free online racing simulator with AI drivers and real circuits</h1>\n',
     '<p class="sub">Parrilla Neuronal is a free open-wheel racing simulator that runs in any modern browser, with nothing to download and no sign-up. Twenty drivers, each driven by its own neural network, race on seventeen real circuits with qualifying, tyre strategy, pit stops, safety car, rain and live commentary.</p>\n',
     '<p><a class="btn" href="../">Play now, it’s free</a></p>\n<p class="note">The interface and the commentary are in Spanish for now.</p>\n',
     '<div class="tr"><div><video controls preload="none" playsinline poster="../media/trailer.jpg" width="540" height="960" aria-label="Parrilla Neuronal trailer"><source src="../media/parrilla-neuronal-trailer.mp4" type="video/mp4"></video></div>'
     '<div><h2 style="margin-top:0">Watch it, run a team, or drive</h2><p>Sit back and watch the race like a TV broadcast, run a team from the pit wall, play a full season developing your car, or take the wheel yourself.</p>'
     '<p>The trailer is 22 seconds of real in-game footage: the start at Monza, a wheel-to-wheel fight, Monaco, the banking at Zandvoort and Spa in the rain.</p></div></div>\n',
     '<h2>Real circuits, checked against real laps</h2>\n<p>The layout, width and elevation of each circuit come from open data (the TUM racetrack database, OpenStreetMap) aligned with public 2024 timing telemetry. '
     'Power, downforce, grip and braking are tuned against real reference laps: with the 2014-2025 rules, the simulator’s qualifying lap is on average %s%% away from the real one, and top speeds match. '
     'Every circuit has a page (in Spanish) with a real speed map and a corner-by-corner comparison.</p>\n' % ('%.1f' % MEAN),
     '<h2>The 2026 rules, playable</h2>\n<p>By default the cars run the 2026 technical rules: a hybrid power unit with 350 kW of electric power and no MGU-H, a battery that has to be recharged and managed every lap, active aerodynamics on the straights and an overtake mode for the car within one second. You can also race with the 2014-2025 rules and DRS.</p>\n',
     '<h2>Drivers with character and a working pit wall</h2>\n<p>Each driver has its own neural network and style: who brakes late, who dives down the inside, who covers the line, who looks after the tyres and who cracks with a car in the mirrors. Every team recalculates its race plan lap by lap — stops, compounds, undercuts, safety car — and you can see it drawn next to its rivals’.</p>\n',
     '<h2>TV direction and a technical lab</h2>\n<p>Trackside, onboard and helicopter cameras, slow-motion replays, sector times and an automatic director that looks for the action. The <a href="../lab.html" hreflang="es">technical lab</a> (in Spanish) opens up the car: suspension geometry, engine, chassis, tyres and gearbox.</p>\n',
     '<h2>The 17 circuits</h2>\n<ul class="grid">\n']
for c in gen.DATA:
    m = gen.META[c['key']]
    H.append('<li><a href="../circuitos/%s" hreflang="es">%s<b>%s</b><small>%s km · %d corners</small></a></li>\n' % (m['slug'], gen.thumb_svg(c), e(m['short']), ('%.3f' % m['oficial']), len(gen.corners_of(c))))
H.append('</ul>\n<h2>Questions</h2>\n' + ''.join('<details><summary>%s</summary><p>%s</p></details>\n' % (e(q), e(a)) for q, a in FAQ))
H.append('<div class="cta"><p>Twenty AI drivers, strategy, rain and seventeen real circuits. Free, in your browser.</p><a class="btn" href="../">Play now</a></div>\n</main>\n')
H.append('<footer class="foot"><p>© 2026 Parrilla Neuronal · An independent project, not affiliated with any championship, team or organiser. Circuit names are used only to identify them.</p>'
         '<p>Layouts: <a href="https://github.com/TUMFTM/racetrack-database" rel="noopener">TUM racetrack-database</a> (LGPL-3.0) and © <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a> contributors (ODbL). '
         '2024 reference telemetry obtained with <a href="https://github.com/theOehrly/Fast-F1" rel="noopener">FastF1</a>. Car model: «F1 2026 concept (polygon model)» by Qvist_designs, CC BY 4.0, adapted.</p>'
         '<p><a href="../" hreflang="es">Simulator</a> · <a href="../circuitos/" hreflang="es">Circuits</a> · <a href="../lab.html" hreflang="es">Lab</a> · <a href="../privacidad.html" hreflang="es">Privacy and cookies</a></p></footer>\n</div>\n</body>\n</html>\n')
os.makedirs(os.path.join(OUT, 'en'), exist_ok=True)
open(os.path.join(OUT, 'en', 'index.html'), 'w', encoding='utf-8').write(''.join(H))
print('en/index.html', len(''.join(H)), 'título', len(TITLE), 'descripción', len(DESC))
