#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Página «El reglamento 2026 de la F1, explicado con un simulador» (reglamento-2026.html).
   python3 reg2026.py [carpeta_de_salida]
Las cifras del reglamento llevan su fuente enlazada; las del simulador salen de circdata.json (vuelta lanzada con el reglamento
2014-2025) y circdata26.json (la misma con el de 2026), y de la tanda de carreras de prueba del 24-11 (17 circuitos, 8 vueltas)."""
import json
import math
import os
import sys

sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
import gen  # noqa: E402

OUT = ARGS[0] if ARGS else '/home/claude/pages'
BASE = gen.BASE
URL = BASE + '/reglamento-2026'
D25 = {c['key']: c for c in gen.DATA}
D26 = {c['key']: c for c in json.load(open(os.path.join(gen.HERE, 'circdata26.json'), encoding='utf-8'))}
dif = [100 * (D26[k]['t'] - D25[k]['t']) / D25[k]['t'] for k in D25]
LO, HI, MEAN = min(dif), max(dif), sum(dif) / len(dif)
MZ25, MZ26 = D25['Monza'], D26['Monza']

S = {  # fuentes (todas abiertas y leídas el 1-12-2026)
    'f1pu': ('Fórmula 1: «2026 regulations explained: all you need to know about F1’s new power units»', 'https://www.formula1.com/en/latest/article/2026-regulations-explained-all-you-need-to-know-about-f1s-new-power-units.14jfv7a36905uDJDdNyfQd'),
    'ms': ('Motorsport.com: «What F1 2026’s new terminology and technology all means»', 'https://www.motorsport.com/f1/news/what-f1-2026s-new-terminology-and-technology-all-means/10787904/'),
    'fia': ('FIA: «Refinements to the 2026 FIA Formula 1 regulations agreed by all stakeholders» (20 de abril de 2026)', 'https://www.fia.com/news/refinements-2026-fia-formula-1-regulations-agreed-all-stakeholders'),
    'yoyo': ('Motorsport.com: «What is the yo-yo racing that has been seen in F1 2026» (30 de abril de 2026)', 'https://www.motorsport.com/f1/news/what-is-the-yo-yo-racing-that-has-been-seen-in-f1-2026/10816421/'),
    'gp': ('GPblog: «F1 highlight surge in Australian GP overtakes despite fierce driver backlash» (9 de marzo de 2026)', 'https://www.gpblog.com/en/news/f1-highlight-surge-in-australian-gp-overtakes-despite-fierce-driver-backlash'),
}
ORDER = ['f1pu', 'ms', 'fia', 'yoyo', 'gp']
ref = lambda k: '<sup><a href="#f%d">[%d]</a></sup>' % (ORDER.index(k) + 1, ORDER.index(k) + 1)


def chart():
    W, H, ml, mr, mt, mb = 1000, 400, 54, 14, 46, 38
    A, B, L = MZ25['sim'], MZ26['sim'], MZ25['L']
    M = len(A)
    top = math.ceil(max(max(A), max(B)) / 50) * 50
    X = lambda f: ml + f * (W - ml - mr)
    Y = lambda v: H - mb - v / top * (H - mt - mb)
    o = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Velocidad del simulador a lo largo de una vuelta a Monza con el reglamento de 2026 y con el de 2014-2025" font-family="Barlow,system-ui,sans-serif">' % (W, H)]
    for v in range(0, top + 1, 50):
        o.append('<path d="M%d %.1fH%d" stroke="%s" stroke-width="1"/>' % (ml, Y(v), W - mr, '#2c343d' if v % 100 == 0 else '#1b2128'))
        if v % 100 == 0:
            o.append('<text x="%d" y="%.1f" font-size="15" fill="#8b97a4" text-anchor="end">%d</text>' % (ml - 8, Y(v) + 5, v))
    o.append('<text x="6" y="%d" font-size="13" fill="#8b97a4">km/h</text>' % (mt - 26))
    for d in range(0, int(L) + 1, 1000):
        o.append('<text x="%.1f" y="%d" font-size="15" fill="#8b97a4" text-anchor="middle">%s</text>' % (X(d / L), H - 12, '%d km' % (d // 1000) if d else 'Meta'))
    last = [-99, -99]
    for k in gen.corners_of(MZ25):
        x = X(k['s'] / L)
        row = 0 if x - last[0] >= 21 else 1
        if row == 1 and x - last[1] < 21:
            continue
        last[row] = x
        o.append('<path d="M%.1f %dV%d" stroke="#232a32" stroke-width="1"/><text x="%.1f" y="%d" font-size="13" fill="#b8c1ca" text-anchor="middle">%s</text>' % (x, mt - 4, H - mb, x, mt - 24 + 15 * row, k['n']))
    pl = lambda V: ' '.join('%.1f,%.1f' % (X((i + .5) / M), Y(v)) for i, v in enumerate(V))
    o.append('<polyline points="%s" fill="none" stroke="#8b97a4" stroke-width="2.2" stroke-linejoin="round"/>' % pl(A))
    o.append('<polyline points="%s" fill="none" stroke="#ff6b1a" stroke-width="2.4" stroke-linejoin="round"/>' % pl(B))
    o.append('</svg>')
    return ''.join(o)


TITLE = 'Reglamento F1 2026 explicado: batería, superclipping y modo adelantamiento'
DESC = 'Qué cambia en la F1 de 2026: 350 kW eléctricos, superclipping, aerodinámica activa y modo adelantamiento. Con cifras, fuentes y un simulador gratis.'
FAQ = [
    ('¿Qué es el superclipping?', 'Es recuperar energía con el motor eléctrico cerca del final de una recta mientras el piloto sigue con el acelerador a fondo. Parte de la potencia del motor de gasolina se va a cargar la batería, así que el coche deja de acelerar, o incluso pierde velocidad, antes de llegar a la frenada.'),
    ('¿Cuánta potencia eléctrica tiene un F1 de 2026?', 'El motor eléctrico (MGU-K) entrega 350 kW, frente a los 120 kW de la generación anterior. Esa potencia empieza a reducirse a 290 km/h y desaparece a 355 km/h.'),
    ('¿Qué sustituye al DRS en 2026?', 'Dos cosas. La aerodinámica activa, que abre los alerones de todos los coches en las rectas señaladas, y el modo adelantamiento, que da más energía y más potencia eléctrica al coche que pasa a menos de un segundo del de delante por el punto de detección.'),
]
ld = {'@context': 'https://schema.org', '@graph': [
    {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Parrilla Neuronal', 'item': BASE + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'Reglamento 2026', 'item': URL}]},
    {'@type': 'Article', '@id': URL, 'url': URL, 'headline': 'El reglamento 2026 de la F1, explicado con un simulador', 'description': DESC, 'inLanguage': 'es',
     'datePublished': '2026-12-01', 'dateModified': gen.TODAY, 'image': BASE + '/og.jpg', 'author': {'@type': 'Organization', 'name': 'Parrilla Neuronal', 'url': BASE + '/'},
     'publisher': {'@type': 'Organization', 'name': 'Parrilla Neuronal', 'url': BASE + '/'}, 'isPartOf': {'@type': 'WebSite', '@id': BASE + '/#website', 'name': 'Parrilla Neuronal', 'url': BASE + '/'},
     'citation': [S[k][1] for k in ORDER]},
    {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]}]}

n1 = gen.n1
H = [gen.head(TITLE, DESC, URL, BASE + '/og.jpg', ld, depth=''),
     '<body>\n<div class="wrap">\n<header class="top"><a class="brand" href="./">Parrilla <span>Neuronal</span></a><nav aria-label="Secciones"><a href="circuitos/">Circuitos</a><a class="hide" href="lab.html">Laboratorio</a><a class="btn sm" href="./">Jugar gratis</a></nav></header>\n<main>\n',
     '<p class="crumbs"><a href="./">Parrilla Neuronal</a> › Reglamento 2026</p>\n<h1>El reglamento 2026 de la F1, explicado con un simulador</h1>\n',
     '<p class="sub">Desde 2026, cerca de la mitad de la potencia de un Fórmula 1 es eléctrica, y la batería no da para toda la vuelta. Eso explica por qué los coches pierden velocidad al final de las rectas, por qué hay muchos más adelantamientos y por qué tantos se devuelven en la recta siguiente. Aquí están las cifras, con sus fuentes, y un simulador gratuito donde verlo funcionar.</p>\n',
     '<p><a class="btn" href="./">Probarlo en el simulador</a></p>\n',
     '<div class="tiles"><div class="tile"><span>Motor eléctrico</span><b>350 kW</b><small>antes, 120 kW</small></div><div class="tile"><span>Parte eléctrica</span><b>≈ 50 %</b><small>antes, alrededor del 20 %</small></div>'
     '<div class="tile"><span>La potencia eléctrica cae</span><b>290–355 km/h</b><small>a 355 km/h ya no queda</small></div><div class="tile"><span>Modo adelantamiento</span><b>a menos de 1 s</b><small>350 kW hasta 337 km/h</small></div></div>\n',
     '<h2>La mitad de la potencia es eléctrica</h2>\n',
     '<p>El motor de gasolina sigue siendo un V6 turbo de 1,6 litros, de unos 400 kW%s. Lo que cambia es lo que lleva al lado: el motor eléctrico (MGU-K) pasa de 120 a 350 kW y desaparece el MGU-H, que recuperaba energía del turbo. La parte eléctrica sube de alrededor del 20 %% de la potencia total a cerca del 50 %%%s.</p>\n' % (ref('ms'), ref('f1pu')),
     '<p>Esa potencia no está disponible a cualquier velocidad: empieza a reducirse a 290 km/h y llega a cero a 355 km/h%s. A partir de ahí el coche empuja solo con el motor de gasolina.</p>\n' % ref('ms'),
     '<h2>La batería no da para toda la vuelta</h2>\n',
     '<p>A 350 kW la batería se vacía en pocos segundos de recta, así que el coche se pasa la vuelta recargándola: en las frenadas, levantando el pie antes de la curva y también con el acelerador pisado%s. El piloto tiene un botón de potencia para gastar esa energía donde le conviene, atacando o defendiendo%s, y lo que gasta en una recta no lo tiene en la siguiente.</p>\n' % (ref('f1pu'), ref('f1pu')),
     '<h2>Superclipping: por qué pierden velocidad al final de la recta</h2>\n',
     '<p>El superclipping consiste en recuperar energía cerca del final de una recta con el acelerador todavía a fondo%s. Parte de la potencia del motor de gasolina se va a cargar la batería en lugar de empujar el coche, que deja de acelerar o incluso pierde velocidad antes de la frenada. Los alerones siguen abiertos, a diferencia de cuando el piloto levanta el pie.</p>\n' % ref('f1pu'),
     '<p>Desde el Gran Premio de Miami, la recarga máxima en clasificación baja de 8 a 7 MJ, con el objetivo de que el superclipping dure como mucho de 2 a 4 segundos por vuelta, y su potencia máxima sube de 250 a 350 kW%s.</p>\n' % ref('fia'),
     '<figure class="fig"><div class="scroll">%s</div><div class="legend"><span><i class="key" style="background:#ff6b1a"></i>Simulador, reglamento 2026</span><span><i class="key" style="background:#8b97a4"></i>Simulador, reglamento 2014-2025</span><span>Monza, vuelta lanzada</span></div></figure>\n' % chart(),
     '<p>La gráfica es un cálculo del simulador, no telemetría real. En Monza da %d km/h de punta con el reglamento de 2026 frente a %d con el anterior, y una vuelta un %s %% más lenta: la curva naranja gana velocidad más despacio en la segunda mitad de cada recta y llega a la frenada con menos velocidad, que es el efecto de repartir la energía y del superclipping.</p>\n' % (
         round(MZ26['vmaxSim']), round(MZ25['vmaxSim']), n1(100 * (MZ26['t'] - MZ25['t']) / MZ25['t'])),
     '<h2>Aerodinámica activa en lugar de DRS</h2>\n',
     '<p>El DRS desaparece. En su lugar, los alerones delantero y trasero tienen dos posiciones: el modo recta, que baja su ángulo para reducir la resistencia en las zonas señaladas de cada circuito, y el modo curva, al que vuelven en cuanto el piloto frena%s. Lo usan todos los coches en todas las vueltas, no solo el que persigue.</p>\n' % ref('ms'),
     '<h2>El modo adelantamiento</h2>\n',
     '<p>La ayuda al que persigue pasa a ser eléctrica. El coche que cruza el punto de detección a menos de un segundo del de delante dispone en la vuelta siguiente de 0,5 MJ más de recarga y de un perfil de potencia adicional%s: mantiene los 350 kW hasta 337 km/h, en vez de empezar a perderlos a 290%s.</p>\n' % (ref('f1pu'), ref('ms')),
     '<h2>Lo que se ha visto en la pista</h2>\n',
     '<p>En la primera carrera, en Australia, se contaron hasta 120 adelantamientos, frente a 45 un año antes%s. Muchos son de ida y vuelta: quien adelanta gastando la batería se queda sin ella y lo repasan en la recta siguiente. Se le ha llamado «carreras yoyó», y se han llegado a ver diferencias de velocidad de casi 50 km/h entre dos coches%s.</p>\n' % (ref('gp'), ref('yoyo')),
     '<h2>Los retoques de Miami</h2>\n<p>El 20 de abril de 2026 la FIA anunció un paquete de ajustes acordado por todas las partes, pensado para aplicarse desde el Gran Premio de Miami%s:</p>\n<ul class="facts">\n' % ref('fia'),
     '<li><b>Clasificación:</b> la recarga máxima por vuelta baja de 8 a 7 MJ, para que el superclipping dure menos.</li>\n',
     '<li><b>Superclipping:</b> su potencia máxima sube de 250 a 350 kW, también en carrera.</li>\n',
     '<li><b>Botón de potencia:</b> no puede añadir más de 150 kW sobre la potencia que llevaba el coche al activarlo.</li>\n',
     '<li><b>Despliegue en carrera:</b> 350 kW en las zonas de aceleración, de la salida de la curva al punto de frenada, y 250 kW en el resto de la vuelta.</li>\n',
     '<li><b>Salidas</b> (a prueba en Miami): un sistema detecta al coche que arranca con muy poca aceleración, le da potencia eléctrica automáticamente y avisa con luces a los de detrás.</li>\n',
     '<li><b>Lluvia:</b> se reduce el despliegue eléctrico máximo y se calientan más los neumáticos intermedios.</li>\n</ul>\n',
     '<h2>Qué hace el simulador con todo esto</h2>\n',
     '<p>Parrilla Neuronal corre por defecto con el reglamento de 2026 y permite cambiar al de 2014-2025 en el panel «Gran Premio». Esto es lo que modela:</p>\n<ul class="facts">\n',
     '<li>Motor de gasolina más 350 kW eléctricos, con la caída de potencia entre 290 y 355 km/h.</li>\n',
     '<li>Batería con hasta 8,5 MJ recuperados por vuelta y 4 MJ de margen útil; una centralita reparte el despliegue para que la energía cuadre al final de la vuelta.</li>\n',
     '<li>Superclipping al final de las rectas largas, unos 4 segundos por vuelta y hasta 350 kW, y despliegue limitado a 250 kW en las curvas.</li>\n',
     '<li>Modo recta para todos y modo adelantamiento para el que pasa a menos de un segundo por el punto de detección.</li>\n',
     '<li>Pilotos que deciden con la batería: unos la vacían para atacar en la recta, otros la gastan para defenderse y los más pacientes guardan una vuelta para atacar con ella llena. Los adelantamientos devueltos salen solos.</li>\n</ul>\n',
     '<p>Y esto es lo que no modela todavía: el límite de +150 kW del botón de potencia, los límites de recarga reducidos de clasificación y de algunos circuitos, y el sistema de detección de salidas lentas. El carácter de cada piloto —cuánta batería exige para atacar o cuánta se guarda— es un rasgo de personajes inventados, no un dato de pilotos reales.</p>\n',
     '<p>En el simulador, la vuelta rápida de 2026 sale entre un %s %% y un %s %% más lenta que la del reglamento anterior según el circuito, un %s %% de media en los 17. En las carreras de prueba, de ocho vueltas y con el pelotón junto, salen entre 1 y 4 adelantamientos por vuelta según el circuito, y ninguno en Mónaco.</p>\n' % (
         n1(LO), n1(HI), n1(MEAN)),
     '<div class="cta"><p>Veinte pilotos de inteligencia artificial, 17 circuitos reales y los dos reglamentos. Gratis, en el navegador y sin instalar nada.</p><a class="btn" href="./">Jugar ahora</a></div>\n',
     '<h2>Preguntas rápidas</h2>\n' + ''.join('<p><b>%s</b> %s</p>\n' % (gen.esc(q), gen.esc(a)) for q, a in FAQ),
     '<h2>Fuentes</h2>\n<ol class="facts">\n' + ''.join('<li id="f%d"><a href="%s" rel="noopener">%s</a></li>\n' % (i + 1, S[k][1], gen.esc(S[k][0])) for i, k in enumerate(ORDER)) + '</ol>\n',
     '<p>Consultadas el 1 de diciembre de 2026. Las cifras del simulador son de sus propias pruebas. Este sitio es un proyecto independiente, sin relación con la Fórmula 1 ni con la FIA.</p>\n',
     '</main>\n' + gen.FOOT.replace('href="../', 'href="').replace('href="./"', 'href="circuitos/"').replace('href="">', 'href="./">') + '</div>\n</body>\n</html>\n']
doc = ''.join(H)
open(os.path.join(OUT, 'reglamento-2026.html'), 'w', encoding='utf-8').write(doc)
print('reglamento-2026.html', len(doc), 'título', len(TITLE), 'descripción', len(DESC), '| dif vuelta %.1f..%.1f media %.1f' % (LO, HI, MEAN))
