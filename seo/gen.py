#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Páginas de circuitos del sitio: circuitos/<slug>.html, circuitos/index.html, circuitos/c.css y sitemap.xml.

  python3 gen.py [carpeta_de_salida]        (por defecto /home/claude/pages)

Datos: circdata.json (sale de tools/tests/js/circdata.js: trazado, telemetría real de referencia y vuelta del simulador)
y tools/out/valid.json (la tabla de validación que publica el simulador). Todo lo que se afirma de cada circuito sale
de esos datos, salvo «oficial» (longitud oficial) y «notas» (carácter del circuito), que están escritos a mano aquí.
"""
import datetime
import html
import json
import math
import os
import sys

BASE = 'https://ergranpepe.github.io/3dviewer'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/pages'
TODAY = datetime.date.today().isoformat()
CSSV = '4'

DATA = json.load(open(os.path.join(HERE, 'circdata.json'), encoding='utf-8'))
VALID = {v['key']: v for v in json.load(open('/home/claude/tools/out/valid.json', encoding='utf-8'))['VALID']}

# slug, nombre corto, nombre para el título, localidad, país (ISO), longitud oficial en km, notas escritas a mano
META = {
    'Sakhir': dict(slug='barein-sakhir', short='Baréin', tname='Circuito de Baréin (Sakhir)', loc='Sakhir', cc='BH', oficial=5.412, notas=[
        'Está en pleno desierto, al sur de Manama, y desde 2014 la carrera se disputa de noche, con luz artificial.',
        'El viento mete arena en la pista y el asfalto, muy abrasivo, castiga sobre todo a los neumáticos traseros: aquí la tracción a la salida de las curvas lentas vale más que la velocidad punta.']),
    'Melbourne': dict(slug='albert-park-melbourne', short='Albert Park', tname='Albert Park (Melbourne)', loc='Melbourne', cc='AU', oficial=5.278, notas=[
        'Es un circuito semipermanente que rodea el lago de Albert Park: el resto del año, buena parte del trazado son calles abiertas al tráfico.',
        'En 2022 se rediseñó para hacerlo más rápido: se ensancharon varias curvas y desapareció la chicane de las antiguas curvas 9 y 10, que dejó en su lugar un tramo larguísimo a fondo.']),
    'Suzuka': dict(slug='suzuka', short='Suzuka', tname='Circuito de Suzuka', loc='Suzuka', cc='JP', oficial=5.807, notas=[
        'Es el único trazado en forma de ocho del calendario: la pista pasa por encima de sí misma con un puente.',
        'Las eses del primer sector, encadenadas sin respiro, y la 130R, que hoy se hace a fondo, son de las curvas más respetadas por los pilotos.']),
    'Shanghai': dict(slug='shanghai', short='Shanghái', tname='Circuito de Shanghái', loc='Shanghái', cc='CN', oficial=5.451, notas=[
        'Su planta dibuja el carácter chino «shang» (上), el primero del nombre de la ciudad.',
        'La curva 1 se cierra sobre sí misma en una espiral que parece no acabar, y la recta de atrás, de más de un kilómetro, termina en una horquilla donde se deciden casi todos los adelantamientos.']),
    'Montreal': dict(slug='gilles-villeneuve-montreal', short='Montreal', tname='Circuit Gilles Villeneuve (Montreal)', loc='Montreal', cc='CA', oficial=4.361, notas=[
        'Se corre sobre la isla artificial de Notre-Dame, en el río San Lorenzo, entre muros muy cercanos.',
        'Son rectas largas cortadas por chicanes y frenadas fuertes; a la salida de la última chicane espera el «Muro de los Campeones», que se ha llevado por delante a más de un campeón del mundo.']),
    'Catalunya': dict(slug='barcelona-catalunya-montmelo', short='Montmeló', tname='Circuito de Barcelona-Catalunya (Montmeló)', loc='Montmeló', cc='ES', oficial=4.657, notas=[
        'Durante años fue la pista de las pruebas de pretemporada, así que los equipos la conocen de memoria y es difícil sorprender con la puesta a punto.',
        'Desde 2023 se corre sin la chicane del último sector: las dos últimas curvas vuelven a ser rápidas y se llega a la recta con mucha más velocidad.']),
    'Spielberg': dict(slug='red-bull-ring-spielberg', short='Red Bull Ring', tname='Red Bull Ring (Spielberg)', loc='Spielberg', cc='AT', oficial=4.318, notas=[
        'Es una de las vueltas más cortas del calendario, poco más de un minuto, en las colinas de Estiria.',
        'Tres rectas enlazadas por frenadas fuertes, con la subida hasta la curva 3 como punto más alto, y un final de vuelta rápido cuesta abajo donde los límites de pista deciden muchas clasificaciones.']),
    'Silverstone': dict(slug='silverstone', short='Silverstone', tname='Circuito de Silverstone', loc='Silverstone', cc='GB', oficial=5.891, notas=[
        'Nació sobre las pistas de un aeródromo de la Segunda Guerra Mundial y acogió la primera carrera del campeonato del mundo, en 1950.',
        'Maggotts, Becketts y Chapel forman uno de los cambios de dirección más rápidos que existen: se entra por encima de 290 km/h y el coche cambia de apoyo varias veces casi sin levantar.']),
    'Budapest': dict(slug='hungaroring-budapest', short='Hungaroring', tname='Hungaroring (Budapest)', loc='Mogyoród', cc='HU', oficial=4.381, notas=[
        'Estrecho, revirado y casi sin rectas: se le suele comparar con un circuito de karting grande.',
        'Adelantar es muy difícil, así que la clasificación y la estrategia pesan más que en casi cualquier otro sitio, y el calor del verano húngaro castiga los neumáticos.']),
    'Spa': dict(slug='spa-francorchamps', short='Spa-Francorchamps', tname='Circuito de Spa-Francorchamps', loc='Stavelot', cc='BE', oficial=7.004, notas=[
        'Es el circuito más largo del calendario, entre los bosques de las Ardenas.',
        'Eau Rouge y Raidillon se suben a fondo antes de la larga recta de Kemmel, y el tiempo puede ser distinto en cada extremo de la pista: no es raro que llueva en un sector y esté seco en otro.']),
    'Zandvoort': dict(slug='zandvoort', short='Zandvoort', tname='Circuito de Zandvoort', loc='Zandvoort', cc='NL', oficial=4.259, notas=[
        'Está entre las dunas del mar del Norte, con el viento echando arena sobre la pista.',
        'Al volver al calendario en 2021 estrenó dos curvas peraltadas, la 3 (Hugenholtz) y la última (Arie Luyendyk), con inclinaciones de unos 18 grados (17 en el modelo del simulador), que permiten trazar por arriba o por abajo.']),
    'Monza': dict(slug='monza', short='Monza', tname='Circuito de Monza', loc='Monza', cc='IT', oficial=5.793, notas=[
        'El «Templo de la Velocidad», dentro del parque de Monza, se inauguró en 1922 y es el circuito que más veces ha recibido al campeonato.',
        'Se corre con la mínima carga aerodinámica del año: alrededor de tres cuartas partes de la vuelta se hacen con el acelerador a fondo, y las chicanes obligan a frenar desde las velocidades más altas de la temporada.']),
    'Austin': dict(slug='circuito-de-las-americas-austin', short='Austin', tname='Circuito de las Américas (Austin)', loc='Austin', cc='US', oficial=5.513, notas=[
        'Se inauguró en 2012 y la subida a ciegas hasta la curva 1 es su imagen más conocida.',
        'Varias de sus secuencias se inspiran en curvas famosas de otros circuitos, como las eses de Silverstone y de Suzuka; el asfalto, muy bacheado, complica la puesta a punto.']),
    'MexicoCity': dict(slug='hermanos-rodriguez-mexico', short='Hermanos Rodríguez', tname='Autódromo Hermanos Rodríguez (México)', loc='Ciudad de México', cc='MX', oficial=4.304, notas=[
        'Está a más de 2200 metros de altitud y el aire tiene en torno a una cuarta parte menos de densidad que a nivel del mar.',
        'Por eso los coches llevan los alerones de máxima carga y aun así alcanzan algunas de las velocidades punta más altas del año, mientras que frenos y motores sufren para refrigerarse. La vuelta termina cruzando el estadio del Foro Sol.']),
    'SaoPaulo': dict(slug='interlagos-sao-paulo', short='Interlagos', tname='Interlagos (São Paulo)', loc='São Paulo', cc='BR', oficial=4.309, notas=[
        'Se corre en sentido contrario a las agujas del reloj y con mucho desnivel para una vuelta tan corta.',
        'La «S de Senna» abre la vuelta en bajada y la larga subida a fondo desde Junção hasta la meta decide muchos adelantamientos. El tiempo cambia rápido y la lluvia es protagonista habitual.']),
    'YasMarina': dict(slug='yas-marina-abu-dabi', short='Yas Marina', tname='Yas Marina (Abu Dabi)', loc='Abu Dabi', cc='AE', oficial=5.281, notas=[
        'La carrera empieza al atardecer y acaba de noche, con un tramo que pasa por debajo de un hotel.',
        'En 2021 se rediseñó para ganar fluidez: desaparecieron varias chicanes y la curva 9 pasó a ser una curva larga y peraltada que se toma muy rápido.']),
    'Monaco': dict(slug='monaco', short='Mónaco', tname='Circuito de Mónaco', loc='Montecarlo', cc='MC', oficial=3.337, notas=[
        'El circuito urbano por excelencia, sin apenas escapatorias: Santa Devota, la subida al Casino, la horquilla más lenta del campeonato, el túnel y la piscina.',
        'Es la vuelta más corta y la de velocidad media más baja del calendario; aquí la clasificación lo es casi todo, porque adelantar en carrera es prácticamente imposible.']),
}
# nombre abreviado para el <title> donde el completo no cabe
TTL = {'Catalunya': 'Circuito de Montmeló (Barcelona)', 'Montreal': 'Gilles Villeneuve (Montreal)', 'Austin': 'Circuito de las Américas', 'MexicoCity': 'Hermanos Rodríguez (México)',
       'Sakhir': 'Circuito de Baréin', 'Spa': 'Spa-Francorchamps', 'Melbourne': 'Albert Park', 'Budapest': 'Hungaroring', 'SaoPaulo': 'Interlagos', 'YasMarina': 'Yas Marina', 'Spielberg': 'Red Bull Ring'}
PAIS = {'BH': 'Baréin', 'AU': 'Australia', 'JP': 'Japón', 'CN': 'China', 'CA': 'Canadá', 'ES': 'España', 'AT': 'Austria', 'GB': 'Reino Unido',
        'HU': 'Hungría', 'BE': 'Bélgica', 'NL': 'Países Bajos', 'IT': 'Italia', 'US': 'Estados Unidos', 'MX': 'México', 'BR': 'Brasil',
        'AE': 'Emiratos Árabes Unidos', 'MC': 'Mónaco'}

esc = html.escape


MASC = ('Circuito', 'Circuit ', 'Autódromo', 'Hungaroring', 'Red Bull Ring')


def de(name):
    """«del Circuito de Monza», «del Hungaroring», «de Albert Park»"""
    return ('del ' if name.startswith(MASC) else 'de ') + name


def en_(name):
    """«en el Circuito de Monza», «en Albert Park»"""
    return ('en el ' if name.startswith(MASC) else 'en ') + name


def art(name):
    """«El Circuito de Monza», «Albert Park» (para empezar una frase)"""
    return ('El ' if name.startswith(MASC) else '') + name


def n1(x):
    return ('%.1f' % x).replace('.', ',')


def n2(x):
    return ('%.2f' % x).replace('.', ',')


def km(m):
    return ('%.3f' % (m / 1000)).replace('.', ',')


def lap(t):
    m = int(t // 60)
    return ('%d:%06.3f' % (m, t - 60 * m)).replace('.', ',')


STOPS = [(60, (61, 139, 255)), (130, (47, 209, 108)), (200, (255, 210, 63)), (270, (255, 107, 26)), (340, (255, 59, 59))]


def vcol(v):
    if v <= STOPS[0][0]:
        return '#%02x%02x%02x' % STOPS[0][1]
    for (v0, c0), (v1, c1) in zip(STOPS, STOPS[1:]):
        if v <= v1:
            a = (v - v0) / (v1 - v0)
            return '#%02x%02x%02x' % tuple(round(c0[k] + (c1[k] - c0[k]) * a) for k in range(3))
    return '#%02x%02x%02x' % STOPS[-1][1]


def corners_of(c):
    """curvas numeradas sin repetidos (la telemetría trae algún punto auxiliar con el mismo número)"""
    seen, out = set(), []
    for k in c['corners']:
        if k['n'] in seen or k['real'] is None:
            continue
        seen.add(k['n'])
        out.append(k)
    return out


def analyse(c):
    """hechos de la vuelta real de referencia, a partir de la telemetría (velocidad, acelerador, freno y marcha, 500 muestras)"""
    raw, L = c['raw'], c['L']
    F, V, T, B, G = raw['f'], raw['v'], raw['thr'], raw['brk'], raw['g']
    n = len(F)
    seg = [((F[(i + 1) % n] - F[i - 1]) % 1) / 2 * L for i in range(n)]        # metros que representa cada muestra
    cs = corners_of(c)

    def nearest(s):
        return min(cs, key=lambda k: min(abs(k['s'] - s), L - abs(k['s'] - s)))

    def nxt(s):
        return min(cs, key=lambda k: (k['s'] - s) % L)

    def prev(s):
        return min(cs, key=lambda k: (s - k['s']) % L)

    def stretches(test):
        """tramos seguidos (en circular) donde test(i) se cumple: lista de (inicio, fin, metros)"""
        if all(test(i) for i in range(n)) or not any(test(i) for i in range(n)):
            return []
        i0 = next(i for i in range(n) if not test(i))
        out, a, d = [], None, 0
        for j in range(1, n + 1):
            i = (i0 + j) % n
            if test(i):
                if a is None:
                    a, d = i, 0
                d += seg[i]
            elif a is not None:
                out.append((a, (i - 1) % n, d))
                a = None
        return out

    full = stretches(lambda i: T[i] >= 95 and not B[i])
    brks = []
    for a, b, d in stretches(lambda i: B[i] or B[(i + 1) % n] and B[i - 1]):   # un hueco de una muestra no parte la frenada
        v1 = max(V[(a - k) % n] for k in range(0, 7))                             # la señal de freno llega una o dos muestras tarde
        v2 = min(V[(a + k) % n] for k in range(0, ((b - a) % n) + 4))
        if v1 - v2 >= 12:
            brks.append(dict(a=a, b=b, d=d, v1=v1, v2=v2))
    run = max(full, key=lambda r: r[2]) if full else None
    hard = max(brks, key=lambda z: z['v1'] - z['v2']) if brks else None
    slow = min(cs, key=lambda k: k['real'])
    fast = max(cs, key=lambda k: k['real'])
    ref = VALID[c['key']]['real']
    gears = [g for g in G if g > 0]
    out = dict(
        run=run and dict(d=round(run[2] / 10) * 10, a=prev(F[run[0]] * L + 60)['n'], b=nxt(F[run[1]] * L - 30)['n'], v=max(V[(run[0] + k) % n] for k in range(((run[1] - run[0]) % n) + 1))),
        brk=hard and dict(v1=hard['v1'], v2=hard['v2'], n=nxt(F[hard['a']] * L)['n']),
        slow=slow, fast=fast, heavy=sum(1 for z in brks if z['v1'] - z['v2'] >= 100), nbrk=len(brks),
        pfull=round(100 * sum(seg[i] for i in range(n) if T[i] >= 98) / L), pbrk=round(100 * sum(seg[i] for i in range(n) if B[i]) / L),
        p300=round(100 * sum(seg[i] for i in range(n) if V[i] > 300) / L), p120=round(100 * sum(seg[i] for i in range(n) if V[i] < 120) / L),
        gmin=min(gears) if gears else None, gmax=max(gears) if gears else None,
        vavg=c['L'] / ref * 3.6, cs=cs)
    return out


def project(c, W, H, pad):
    """planta en coordenadas de pantalla (norte arriba: la y de los datos crece hacia el norte), centrada en W×H"""
    P = [(x, -y) for x, y in c['xy']]
    x0, x1 = min(p[0] for p in P), max(p[0] for p in P)
    y0, y1 = min(p[1] for p in P), max(p[1] for p in P)
    k = min((W - 2 * pad) / (x1 - x0), (H - 2 * pad) / (y1 - y0))
    ox = (W - k * (x1 - x0)) / 2 - k * x0
    oy = (H - k * (y1 - y0)) / 2 - k * y0
    f = lambda x, y: (ox + k * x, oy + k * y)
    return [f(*p) for p in P], f


def path(pts, close=False):
    return 'M' + 'L'.join('%.1f %.1f' % p for p in pts) + ('Z' if close else '')


def map_svg(c, W=None, H=None, pad=64, stroke=9, labels=True, font=16, meta=True):
    P0 = [(x, -y) for x, y in c['xy']]
    ax = (max(p[0] for p in P0) - min(p[0] for p in P0)) or 1
    ay = (max(p[1] for p in P0) - min(p[1] for p in P0)) or 1
    if W is None:                                                       # el lienzo se ciñe al trazado: lado mayor de 1000
        k = (1000 - 2 * pad) / max(ax, ay)
        W, H = int(round(k * ax + 2 * pad)), int(round(k * ay + 2 * pad))
    P, f = project(c, W, H, pad)
    n = len(P)
    R = c['real']
    M = len(R)
    out = ['<svg class="map" viewBox="0 0 %d %d" style="min-width:%dpx;max-width:%dpx" role="img" aria-label="Mapa %s con la velocidad real en cada punto">' % (W, H, round(W * .62), round(W * 760 / max(H, 760)), esc(de(META[c['key']]['tname'])))]
    # zonas de DRS (halo), borde oscuro y tramos coloreados por la velocidad real
    for a, b in c.get('drs') or []:
        i0, i1 = int(a * n), int(math.ceil(b * n))
        seg = [P[i % n] for i in range(i0, i1 + 1)]
        if len(seg) > 1:
            out.append('<path d="%s" fill="none" stroke="#7ae2cf" stroke-width="%d" stroke-linecap="round" stroke-linejoin="round" opacity=".85"/>' % (path(seg), stroke + 11))
    out.append('<path d="%s" fill="none" stroke="#080a0d" stroke-width="%d" stroke-linejoin="round"/>' % (path(P, True), stroke + 5))
    for i in range(0, n, 2):
        seg = [P[i], P[(i + 1) % n], P[(i + 2) % n]]
        v = R[min(M - 1, int((i + 1) / n * M))]
        out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%d" stroke-linecap="round" stroke-linejoin="round"/>' % (path(seg), vcol(v), stroke))
    if meta:
        # línea de meta y sentido de la marcha
        (xa, ya), (xb, yb) = P[-2], P[2]
        tx, ty = xb - xa, yb - ya
        tl = math.hypot(tx, ty) or 1
        tx, ty = tx / tl, ty / tl
        nx, ny = -ty, tx
        x, y = P[0]
        out.append('<path d="M%.1f %.1fL%.1f %.1f" stroke="#fff" stroke-width="3.5"/>' % (x - nx * (stroke + 7), y - ny * (stroke + 7), x + nx * (stroke + 7), y + ny * (stroke + 7)))
        cx, cy = sum(p[0] for p in P) / n, sum(p[1] for p in P) / n
        sgn = 1 if (x - cx) * nx + (y - cy) * ny > 0 else -1          # la flecha, por fuera del trazado
        bx, by = x + nx * sgn * (stroke + 24), y + ny * sgn * (stroke + 24)
        ex, ey = bx + tx * 46, by + ty * 46
        out.append('<path d="M%.1f %.1fL%.1f %.1f" stroke="#e9eef3" stroke-width="2.5"/>' % (bx, by, ex, ey))
        out.append('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="#e9eef3"/>' % (ex + tx * 11, ey + ty * 11, ex + nx * 6, ey + ny * 6, ex - nx * 6, ey - ny * 6))
    if labels:
        cs = corners_of(c)
        L = c['L']
        lab = []
        for k in cs:
            i = int(round(k['s'] / L * n)) % n
            x, y = P[i]
            mx, my = (P[(i - 6) % n][0] + P[(i + 6) % n][0]) / 2, (P[(i - 6) % n][1] + P[(i + 6) % n][1]) / 2
            dx, dy = x - mx, y - my
            d = math.hypot(dx, dy)
            if d < 1.2:                                                 # casi recto: hacia fuera del centro del circuito
                cx, cy = sum(p[0] for p in P) / n, sum(p[1] for p in P) / n
                dx, dy = x - cx, y - cy
                d = math.hypot(dx, dy) or 1
            off = stroke + font + 12
            lab.append([x + dx / d * off, y + dy / d * off, x, y, k['n']])
        rr = font + 1
        for _ in range(60):                                             # separa las etiquetas que se pisan y las aleja de la pista
            for a in range(len(lab)):
                for b in range(a + 1, len(lab)):
                    dx, dy = lab[b][0] - lab[a][0], lab[b][1] - lab[a][1]
                    d = math.hypot(dx, dy) or .01
                    if d < 2 * rr + 2:
                        p = (2 * rr + 2 - d) / 2
                        lab[a][0] -= dx / d * p; lab[a][1] -= dy / d * p
                        lab[b][0] += dx / d * p; lab[b][1] += dy / d * p
            for l in lab:
                for i in range(0, n, 3):
                    dx, dy = l[0] - P[i][0], l[1] - P[i][1]
                    d = math.hypot(dx, dy) or .01
                    if d < rr + stroke / 2 + 5:
                        p = rr + stroke / 2 + 5 - d
                        l[0] += dx / d * p; l[1] += dy / d * p
                l[0] = min(W - rr - 2, max(rr + 2, l[0])); l[1] = min(H - rr - 2, max(rr + 2, l[1]))
        for x, y, px, py, num in lab:
            out.append('<path d="M%.1f %.1fL%.1f %.1f" stroke="#5b6672" stroke-width="1.2"/>' % (px, py, x, y))
        for x, y, px, py, num in lab:
            out.append('<circle cx="%.1f" cy="%.1f" r="%d" fill="#13171c" stroke="#3a424c" stroke-width="1.2"/><text x="%.1f" y="%.1f" font-size="%d" font-weight="600" fill="#e9eef3" text-anchor="middle" font-family="Barlow,system-ui,sans-serif">%s</text>' % (x, y, rr, x, y + font * .36, font, num))
    out.append('</svg>')
    return ''.join(out)


def thumb_svg(c, W=240, H=130):
    P, _ = project(c, W, H, 12)
    return '<svg viewBox="0 0 %d %d" aria-hidden="true"><path d="%s" fill="none" stroke="#e9eef3" stroke-width="3" stroke-linejoin="round"/><circle cx="%.1f" cy="%.1f" r="4.5" fill="#ff6b1a"/></svg>' % (
        W, H, path(P[::2], True), P[0][0], P[0][1])


def chart_svg(c):
    W, H, ml, mr, mt, mb = 1000, 400, 54, 14, 46, 38
    R, S, L = c['real'], c['sim'], c['L']
    M = len(R)
    top = math.ceil(max(max(R), max(S), c.get('vmaxReal') or 0) / 50) * 50
    X = lambda f: ml + f * (W - ml - mr)
    Y = lambda v: H - mb - v / top * (H - mt - mb)
    o = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Velocidad a lo largo de la vuelta %s: telemetría real frente al simulador" font-family="Barlow,system-ui,sans-serif">' % (W, H, esc(en_(META[c['key']]['tname'])))]
    for v in range(0, top + 1, 50):
        o.append('<path d="M%d %.1fH%d" stroke="%s" stroke-width="1"/>' % (ml, Y(v), W - mr, '#2c343d' if v % 100 == 0 else '#1b2128'))
        if v % 100 == 0:
            o.append('<text x="%d" y="%.1f" font-size="15" fill="#8b97a4" text-anchor="end">%d</text>' % (ml - 8, Y(v) + 5, v))
    o.append('<text x="%d" y="%d" font-size="13" fill="#8b97a4">km/h</text>' % (6, mt - 26))
    for d in range(0, int(L) + 1, 1000):
        o.append('<text x="%.1f" y="%d" font-size="15" fill="#8b97a4" text-anchor="middle">%s</text>' % (X(d / L), H - 12, '%d km' % (d // 1000) if d else 'Meta'))
    last = [-99, -99]
    for k in corners_of(c):
        x = X(k['s'] / L)
        row = 0 if x - last[0] >= 21 else 1
        if row == 1 and x - last[1] < 21:
            continue
        last[row] = x
        o.append('<path d="M%.1f %dV%d" stroke="#232a32" stroke-width="1"/><text x="%.1f" y="%d" font-size="13" fill="#b8c1ca" text-anchor="middle">%s</text>' % (x, mt - 4, H - mb, x, mt - 24 + 15 * row, k['n']))
    pl = lambda A: ' '.join('%.1f,%.1f' % (X((i + .5) / M), Y(v)) for i, v in enumerate(A))
    o.append('<polyline points="%s" fill="none" stroke="#ff6b1a" stroke-width="2.4" stroke-linejoin="round"/>' % pl(S))
    o.append('<polyline points="%s" fill="none" stroke="#e9eef3" stroke-width="2.2" stroke-linejoin="round"/>' % pl(R))
    o.append('</svg>')
    return ''.join(o)


def ref_label(c):
    s = (c.get('pole') or {}).get('sess')
    if s == 'Race':
        return 'la vuelta rápida de la carrera de 2024 (la clasificación se disputó en mojado)'
    if s == 'SprintQ':
        return 'la vuelta más rápida de la clasificación al sprint de 2024 (la clasificación del domingo fue en mojado)'
    return 'la vuelta más rápida de la clasificación de 2024'


def head(title, desc, url, img, ld, depth='../'):
    return ('<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            '<title>%s</title>\n<meta name="description" content="%s">\n<link rel="canonical" href="%s">\n<meta name="theme-color" content="#0c0f12">\n'
            '<meta property="og:type" content="article"><meta property="og:locale" content="es_ES"><meta property="og:site_name" content="Parrilla Neuronal">\n'
            '<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:url" content="%s">\n'
            '<meta property="og:image" content="%s"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">\n'
            '<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="%s"><meta name="twitter:description" content="%s"><meta name="twitter:image" content="%s">\n'
            '<link rel="icon" href="%sicon.svg" type="image/svg+xml">\n'
            '<link rel="preload" href="%sfonts/barlow-condensed-latin-800-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="%sfonts/fonts.css?v=1">\n'
            '<link rel="stylesheet" href="%scircuitos/c.css?v=%s">\n<script type="application/ld+json">%s</script>\n</head>\n') % (
        esc(title), esc(desc), url, esc(title), esc(desc), url, img, esc(title), esc(desc), img, depth, depth, depth, depth, CSSV, json.dumps(ld, ensure_ascii=False))


def top(play='../', here=''):
    return ('<header class="top"><a class="brand" href="../">Parrilla <span>Neuronal</span></a><nav aria-label="Secciones">'
            '<a href="./"%s>Circuitos</a><a class="hide" href="../lab.html">Laboratorio</a><a class="btn sm" href="%s">Jugar gratis</a></nav></header>\n') % (
        ' aria-current="page"' if here == 'hub' else '', play)


FOOT = ('<footer class="foot"><p>© 2026 Parrilla Neuronal · Proyecto independiente, sin afiliación con ningún campeonato, equipo ni organizador. Los nombres de los circuitos se usan solo para identificarlos.</p>'
        '<p>Trazados: <a href="https://github.com/TUMFTM/racetrack-database" rel="noopener">TUM racetrack-database</a> (LGPL-3.0) y © colaboradores de <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a> (ODbL). '
        'Telemetría de referencia de 2024 obtenida con <a href="https://github.com/theOehrly/Fast-F1" rel="noopener">FastF1</a>.</p>'
        '<p><a href="../">Simulador</a> · <a href="./">Circuitos</a> · <a href="../reglamento-2026">Reglamento 2026</a> · <a href="../lab.html">Laboratorio</a> · <a href="../en/">English</a> · <a href="../privacidad.html">Privacidad y cookies</a></p></footer>\n')


def page(c, order):
    m = META[c['key']]
    v = VALID[c['key']]
    a = analyse(c)
    cs = a['cs']
    url = '%s/circuitos/%s' % (BASE, m['slug'])
    img = '%s/circuitos/img/%s.jpg' % (BASE, m['slug'])
    ncur = len(cs)
    vmax = round(c['vmaxReal'])
    title = '%s: mapa, curvas y velocidades reales' % TTL.get(c['key'], m['tname'])
    if len(title) <= 53:
        title += ' | Parrilla Neuronal'
    desc = '%s: %s km, %d curvas y %d km/h de punta. Mapa de velocidades reales curva a curva y comparación con el simulador. Juégalo gratis online.' % (
        m['short'], km(m['oficial'] * 1000), ncur, vmax)
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Parrilla Neuronal', 'item': BASE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Circuitos', 'item': BASE + '/circuitos/'},
            {'@type': 'ListItem', 'position': 3, 'name': m['short'], 'item': url}]},
        {'@type': 'WebPage', '@id': url, 'url': url, 'name': title, 'description': desc, 'inLanguage': 'es', 'dateModified': TODAY,
         'isPartOf': {'@type': 'WebSite', '@id': BASE + '/#website', 'name': 'Parrilla Neuronal', 'url': BASE + '/'},
         'primaryImageOfPage': {'@type': 'ImageObject', 'url': img, 'width': 1200, 'height': 630},
         'about': {'@type': 'Place', 'name': c['name'], 'address': {'@type': 'PostalAddress', 'addressLocality': m['loc'], 'addressCountry': m['cc']}}}]}
    play = '../?circuito=%s' % c['key']
    err = v['err']
    slower = 'más lenta' if err > 0 else 'más rápida'
    diffs = [k['sim'] - k['real'] for k in cs if k['sim'] is not None]
    mad = sum(abs(d) for d in diffs) / max(1, len(diffs))
    madp = 100 * sum(abs(k['sim'] - k['real']) / k['real'] for k in cs if k['sim'] is not None) / max(1, len(diffs))
    sim_len = c['L']
    dlen = 100 * (sim_len - m['oficial'] * 1000) / (m['oficial'] * 1000)
    H = []
    H.append(head(title, desc, url, img, ld))
    H.append('<body>\n<div class="wrap">\n' + top(play))
    H.append('<main>\n<p class="crumbs"><a href="../">Parrilla Neuronal</a> › <a href="./">Circuitos</a> › %s</p>\n' % esc(m['short']))
    H.append('<h1>%s: mapa, curvas y velocidades reales</h1>\n' % esc(m['tname']))
    H.append('<p class="sub">%s (%s, %s) mide %s km y tiene %d curvas. En %s —%s— el coche pasa de %d km/h en el punto más rápido a %d km/h en la curva %s, con una media de %d km/h.</p>\n' % (
        esc(c['name']), esc(m['loc']), PAIS[m['cc']], km(m['oficial'] * 1000), ncur, ref_label(c), lap(v['real']), vmax, a['slow']['real'], a['slow']['n'], round(a['vavg'])))
    H.append('<p><a class="btn" href="%s">Correr en %s gratis</a></p>\n' % (play, esc(m['short'])))
    tiles = [('Longitud oficial', km(m['oficial'] * 1000) + ' km', None), ('Curvas', str(ncur), None),
             ('Velocidad punta', '%d km/h' % vmax, 'telemetría de 2024'), ('Vuelta de referencia', lap(v['real']), '2024'),
             ('Desnivel', n1(c['dz']) + ' m' if c.get('dz') else '—', 'entre el punto más alto y el más bajo')]
    if c.get('wMin'):
        tiles.append(('Anchura de pista', '%s–%s m' % (n1(c['wMin']), n1(c['wMax'])), None))
    H.append('<div class="tiles">' + ''.join('<div class="tile"><span>%s</span><b>%s</b>%s</div>' % (esc(t), esc(b), '<small>%s</small>' % esc(s) if s else '') for t, b, s in tiles) + '</div>\n')
    # mapa
    H.append('<h2>Mapa del circuito con la velocidad real</h2>\n')
    H.append('<p>Cada tramo está pintado con la velocidad que llevaba el coche en la vuelta de referencia. Los números son las curvas, con su numeración oficial; la raya blanca es la línea de meta y la flecha, el sentido de la marcha.</p>\n')
    H.append('<figure class="fig"><div class="scroll">%s</div><div class="legend"><span>%d km/h</span><span class="ramp" role="img" aria-label="De azul (lento) a rojo (rápido)"></span><span>%d km/h</span>%s</div></figure>\n' % (
        map_svg(c), 60, 340, '<span><i class="key" style="background:#7ae2cf"></i>Zonas de DRS de 2024</span>' if c.get('drs') else ''))
    # hechos
    H.append('<h2>Lo que dicen los datos de %s</h2>\n<ul class="facts">\n' % esc(m['short']))
    if a['run']:
        H.append('<li><b>Tramo más largo con el acelerador a fondo:</b> %d m, desde la salida de la curva %s hasta la curva %s; en él se alcanzan %d km/h.</li>\n' % (a['run']['d'], a['run']['a'], a['run']['b'], a['run']['v']))
    if a['brk']:
        H.append('<li><b>Frenada más fuerte:</b> de %d a %d km/h, al llegar a la curva %s.</li>\n' % (a['brk']['v1'], a['brk']['v2'], a['brk']['n']))
    H.append('<li><b>Acelerador y freno:</b> el %d %% de la distancia se hace con el acelerador a fondo; se frena en %d puntos, y en %d de ellos se pierden más de 100 km/h.</li>\n' % (a['pfull'], a['nbrk'], a['heavy']))
    H.append('<li><b>Curva más rápida y más lenta:</b> la %s se pasa a %d km/h%s; la %s, a %d km/h%s.</li>\n' % (
        a['fast']['n'], a['fast']['real'], ' en %s.ª' % a['fast']['gear'] if a['fast'].get('gear') else '', a['slow']['n'], a['slow']['real'], ' en %s.ª' % a['slow']['gear'] if a['slow'].get('gear') else ''))
    H.append('<li><b>Reparto de velocidades:</b> el %d %% de la vuelta se recorre a más de 300 km/h y el %d %% a menos de 120 km/h.</li>\n' % (a['p300'], a['p120']))
    if c.get('rho') and c['rho'] < 1.0:
        H.append('<li><b>Aire:</b> la densidad del aire durante la sesión fue de %s kg/m³, frente a unos 1,2 a nivel del mar.</li>\n' % n2(c['rho']))
    if c.get('airT') is not None:
        H.append('<li><b>Aquel día:</b> %s °C en el aire y %s °C en el asfalto durante la sesión de la vuelta de referencia.</li>\n' % (n1(c['airT']), n1(c['trackT'])))
    H.append('</ul>\n')
    H.append('<h2>Cómo es el circuito</h2>\n' + ''.join('<p>%s</p>\n' % esc(t) for t in m['notas']))
    # gráfica
    H.append('<h2>Velocidad a lo largo de la vuelta: real frente a simulador</h2>\n')
    H.append('<p>La línea blanca es la telemetría real; la naranja, la vuelta lanzada del simulador con el reglamento de 2014-2025, que es el de los coches de esa telemetría. Arriba, los números de curva.</p>\n')
    H.append('<figure class="fig"><div class="scroll">%s</div><div class="legend"><span><i class="key" style="background:#e9eef3"></i>Real (2024)</span><span><i class="key" style="background:#ff6b1a"></i>Simulador</span><span>Distancia desde la línea de meta</span></div></figure>\n' % chart_svg(c))
    if abs(err) > 4:
        H.append('<p>Este es uno de los circuitos donde el simulador más se aleja de la realidad: su vuelta sale en %s, un %s %% %s que la real (%s). Está en la lista de cosas por corregir.</p>\n' % (
            lap(v['sim']), n1(abs(err)), slower, lap(v['real'])))
    else:
        H.append('<p>La vuelta del simulador sale en <b>%s</b>, un %s %% %s que la real (%s), con %d km/h de punta frente a %d. En las %d curvas numeradas, la velocidad mínima del simulador se separa de la real %s km/h de media (un %s %%).</p>\n' % (
            lap(v['sim']), n1(abs(err)), slower, lap(v['real']), round(v['vmax']), round(v['rvmax']), ncur, n1(mad), n1(madp)))
    if c['key'] == 'Monaco':
        H.append('<p>En Mónaco el eje de la pista sale de la telemetría y está suavizado, y en las chicanes del puerto y de la Piscina, que se montan con vallas temporales sobre el muelle, el suavizado se comía el zigzag. Por eso aquí la trazada del simulador se ciñe a la que hicieron los coches reales, con un margen de 1,2 m a cada lado. Sin ese ajuste la vuelta salía un 7 %% más rápida, con la chicane del puerto a 140 km/h en vez de a 71. Las vallas de esas chicanes todavía no se dibujan en 3D.</p>\n')
    # tabla
    H.append('<h2>Curva a curva</h2>\n<p>Velocidad mínima (en km/h) y marcha más corta a menos de 70 m del punto oficial de cada curva, en la vuelta real y en la del simulador.</p>\n<div class="scroll"><table>\n<thead><tr><th>Curva</th><th>Distancia desde meta</th><th>Marcha</th><th>Real</th><th>Simulador</th><th>Diferencia</th></tr></thead>\n<tbody>\n')
    for k in cs:
        d = k['sim'] - k['real']
        r = abs(d) / k['real']
        H.append('<tr><td>Curva %s</td><td>%d m</td><td>%s</td><td>%d</td><td>%d</td><td class="%s">%s%d</td></tr>\n' % (k['n'], k['s'], '%d.ª' % k['gear'] if k.get('gear') else '—', k['real'], k['sim'], 'ok' if r < .06 else 'mid' if r < .12 else 'bad', '+' if d > 0 else '−' if d < 0 else '', abs(d)))
    H.append('</tbody></table></div>\n')
    # modelado
    H.append('<h2>Cómo está hecho en el simulador</h2>\n')
    src = ('El eje de la pista sale de la trazada de la telemetría de 2024' if c['key'] == 'Monaco' else
           'El eje y el ancho de la pista proceden de la base de datos de circuitos de la Universidad Técnica de Múnich (OpenStreetMap e imágenes de satélite), alineados con la telemetría de posición de 2024')
    H.append('<p>%s; de esa telemetría salen también el desnivel, la numeración de las curvas, las zonas de DRS y la vuelta de referencia. La longitud del modelo es de %s km, un %s %% %s que la oficial. Los muros y las escapatorias siguen, donde existen, las barreras cartografiadas en OpenStreetMap.</p>\n' % (
        src, km(sim_len), n1(abs(dlen)), 'más corta' if dlen < 0 else 'más larga'))
    H.append('<p>En carrera corren veinte pilotos de inteligencia artificial, cada uno con su red neuronal y su estilo, con estrategia de neumáticos, paradas, coche de seguridad y lluvia. Puedes verla como en la tele, dirigir un equipo desde el muro o ponerte al volante.</p>\n')
    H.append('<div class="cta"><p>%s está en el simulador, en 3D y con <a href="../reglamento-2026">el reglamento de 2026</a> o el de 2014-2025. Es gratis y no hay que instalar nada.</p><a class="btn" href="%s">Correr en %s</a></div>\n' % (esc(art(m['tname'])), play, esc(m['short'])))
    # imagen para compartir, visible: Google Imágenes indexa las imágenes que están en la página
    H.append('<h2>Para compartir</h2>\n<p>La imagen que sale al pegar el enlace de esta página en redes o en mensajería: el mapa con la velocidad real y las cifras de %s.</p>\n'
             '<figure class="fig"><img src="img/%s.jpg" alt="Mapa %s con la velocidad real en cada tramo: %s km, %d curvas y %d km/h de punta" width="1200" height="630" loading="lazy" decoding="async"></figure>\n' % (
                 esc(m['short']), m['slug'], esc(de(m['tname'])), km(m['oficial'] * 1000), ncur, vmax))
    # navegación
    i = order.index(c['key'])
    pv, nx = META[order[i - 1]], META[order[(i + 1) % len(order)]]
    H.append('<nav class="pn" aria-label="Otros circuitos"><a href="%s">← %s</a><a href="./">Los 17 circuitos</a><a href="%s">%s →</a></nav>\n' % (pv['slug'], esc(pv['short']), nx['slug'], esc(nx['short'])))
    H.append('</main>\n' + FOOT + '</div>\n</body>\n</html>\n')
    return ''.join(H), dict(url=url, title=title, desc=desc, a=a)


def hub(order):
    url = BASE + '/circuitos/'
    img = BASE + '/og.jpg'
    title = 'Los 17 circuitos reales: mapas, curvas y velocidades | Parrilla Neuronal'
    desc = 'Los 17 circuitos reales de Parrilla Neuronal: longitud, curvas, desnivel, velocidad punta y vuelta de referencia de 2024, comparadas con el simulador.'
    by = {c['key']: c for c in DATA}
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Parrilla Neuronal', 'item': BASE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Circuitos', 'item': url}]},
        {'@type': 'CollectionPage', '@id': url, 'url': url, 'name': title, 'description': desc, 'inLanguage': 'es', 'dateModified': TODAY,
         'isPartOf': {'@type': 'WebSite', '@id': BASE + '/#website', 'name': 'Parrilla Neuronal', 'url': BASE + '/'}},
        {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': META[k]['tname'], 'url': '%s/circuitos/%s' % (BASE, META[k]['slug'])} for i, k in enumerate(order)]}]}
    H = [head(title, desc, url, img, ld), '<body>\n<div class="wrap">\n' + top('../', 'hub')]
    H.append('<main>\n<p class="crumbs"><a href="../">Parrilla Neuronal</a> › Circuitos</p>\n<h1>Los 17 circuitos reales del simulador</h1>\n')
    ok = [VALID[k] for k in order]
    mean = sum(abs(v['err']) for v in ok) / len(ok)
    H.append('<p class="sub">Cada circuito está construido con datos públicos —planta, anchura, desnivel y la telemetría de una vuelta real de 2024— y comprobado contra esa vuelta: de media, el simulador se separa un %s %% del tiempo real. Elige uno para ver su mapa de velocidades y la comparación curva a curva.</p>\n' % n1(mean))
    H.append('<ul class="grid">\n')
    for k in order:
        c, m = by[k], META[k]
        H.append('<li><a href="%s">%s<b>%s</b><small>%s · %s km · %d curvas</small></a></li>\n' % (m['slug'], thumb_svg(c), esc(m['short']), esc(c['place']), km(m['oficial'] * 1000), len(corners_of(c))))
    H.append('</ul>\n<h2>Los 17 circuitos, en cifras</h2>\n<p>Vuelta de referencia de 2024 frente a la vuelta lanzada del simulador con el reglamento de aquellos coches.</p>\n')
    H.append('<div class="scroll"><table>\n<thead><tr><th>Circuito</th><th>Longitud</th><th>Curvas</th><th>Desnivel</th><th>Punta real</th><th>Vuelta real</th><th>Simulador</th><th>Diferencia</th></tr></thead>\n<tbody>\n')
    for k in order:
        c, m, v = by[k], META[k], VALID[k]
        e = v['err']
        H.append('<tr><td><a href="%s">%s</a></td><td>%s km</td><td>%d</td><td>%s m</td><td>%d km/h</td><td>%s</td><td>%s</td><td class="%s">%s%s %%</td></tr>\n' % (
            m['slug'], esc(m['short']), km(m['oficial'] * 1000), len(corners_of(c)), n1(c['dz']), round(c['vmaxReal']), lap(v['real']), lap(v['sim']),
            'ok' if abs(e) < 2 else 'mid' if abs(e) < 5 else 'bad', '' if abs(e) < .05 else '+' if e > 0 else '−', n1(abs(e))))
    H.append('</tbody></table></div>\n')
    H.append('<h2>De dónde salen los datos</h2>\n<p>La planta y la anchura de cada circuito proceden de la base de datos de circuitos de la Universidad Técnica de Múnich, hecha con OpenStreetMap e imágenes de satélite, y están alineadas con la telemetría de posición de 2024. De esa telemetría salen el desnivel, la numeración de las curvas, las zonas de DRS y la vuelta de referencia: la más rápida de la clasificación, salvo en Spa e Interlagos, donde llovió y se usa la vuelta rápida de la carrera y la de la clasificación al sprint.</p>\n')
    H.append('<p>La comparación se hace con el reglamento de 2014-2025, el de los coches que dieron esas vueltas. El simulador corre por defecto con el de 2026 —batería de 350 kW y aerodinámica activa—, para el que todavía no hay telemetría pública equivalente; lo que cambia con él está en <a href="../reglamento-2026">el reglamento 2026, explicado</a>.</p>\n')
    H.append('<div class="cta"><p>Veinte pilotos de inteligencia artificial, estrategia, lluvia y narrador en español. Gratis, en el navegador y sin instalar nada.</p><a class="btn" href="../">Jugar ahora</a></div>\n')
    H.append('</main>\n' + FOOT + '</div>\n</body>\n</html>\n')
    return ''.join(H)


CSS = """:root{--bg:#0c0f12;--panel:#13171c;--line:#262d35;--ink:#e9eef3;--mute:#8b97a4;--accent:#ff6b1a;--display:'Barlow Condensed','Arial Narrow',system-ui,sans-serif;--body:'Barlow',system-ui,-apple-system,'Segoe UI',sans-serif;color-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 var(--body)}
a{color:var(--accent)}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px}
.top{display:flex;align-items:center;gap:14px;padding:14px 0;border-bottom:1px solid var(--line);flex-wrap:wrap}
.brand{font:800 22px/1 var(--display);letter-spacing:.04em;text-transform:uppercase;color:var(--ink);text-decoration:none}
.brand span{color:var(--accent)}
.top nav{display:flex;gap:16px;margin-left:auto;align-items:center}
.top nav a{color:#b8c1ca;text-decoration:none;font-weight:500;font-size:15px}
.top nav a:hover,.top nav a[aria-current]{color:var(--ink)}
.btn{display:inline-block;background:var(--accent);color:#14100c!important;font:700 16px/1 var(--display);letter-spacing:.06em;text-transform:uppercase;padding:13px 18px;border-radius:6px;text-decoration:none}
.btn:hover{background:#ff7f38}
.btn.sm{padding:9px 13px;font-size:14px}
.crumbs{font-size:13px;color:var(--mute);margin:16px 0 6px}
.crumbs a{color:var(--mute)}
h1{font:800 clamp(30px,6vw,46px)/1.05 var(--display);letter-spacing:.02em;text-transform:uppercase;margin:6px 0 10px;text-wrap:balance}
h2{font:800 24px/1.15 var(--display);letter-spacing:.03em;text-transform:uppercase;margin:36px 0 10px;text-wrap:balance}
p{max-width:72ch;color:#c5cdd5;margin:0 0 12px}
p.sub{font-size:17px;color:#d3dae1}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:20px 0 8px}
.tile{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:12px 14px}
.tile span{font-size:12px;color:var(--mute);text-transform:uppercase;letter-spacing:.06em}
.tile b{display:block;font:700 26px/1.15 var(--display);letter-spacing:.02em;font-variant-numeric:tabular-nums}
.tile small{display:block;color:var(--mute);font-size:12.5px;line-height:1.3;margin-top:2px}
.fig{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px;margin:12px 0}
.fig svg{display:block;width:100%;height:auto}
.fig img{display:block;width:100%;height:auto;border-radius:6px}
.scroll{overflow-x:auto}
.fig .scroll svg{min-width:680px}
.fig .scroll svg.map{margin:0 auto}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center;font-size:13px;color:#b8c1ca;padding:8px 6px 2px}
.ramp{width:150px;height:10px;border-radius:5px;background:linear-gradient(90deg,#3d8bff,#2fd16c,#ffd23f,#ff6b1a,#ff3b3b)}
.key{display:inline-block;width:22px;height:4px;border-radius:2px;vertical-align:middle;margin-right:6px}
ul.facts{padding-left:20px;max-width:72ch;color:#c5cdd5;margin:0 0 12px}
ul.facts li{margin:0 0 7px}
ul.facts b{color:var(--ink);font-weight:600}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:right;font-size:14.5px;white-space:nowrap}
th{font:600 12px/1.2 var(--body);color:var(--mute);text-transform:uppercase;letter-spacing:.06em}
th:first-child,td:first-child{text-align:left}
td.ok{color:#2fd16c}td.mid{color:#ffd23f}td.bad{color:#ff8a66}
.cta{background:linear-gradient(135deg,#1c1510,#13171c);border:1px solid #3a2a1c;border-radius:8px;padding:20px;margin:30px 0;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.cta p{margin:0;flex:1 1 320px;color:var(--ink);font-size:17px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px;list-style:none;padding:0;margin:16px 0}
.grid a{display:block;height:100%;background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:10px 12px;color:var(--ink);text-decoration:none}
.grid a:hover{border-color:var(--accent)}
.grid b{display:block;font-weight:600}
.grid small{display:block;color:var(--mute);font-size:12.5px;line-height:1.35}
.grid svg{display:block;width:100%;height:112px;margin-bottom:6px}
.pn{display:flex;justify-content:space-between;gap:12px;margin:26px 0;flex-wrap:wrap}
.foot{border-top:1px solid var(--line);margin-top:40px;padding:18px 0 40px}
.foot p{color:var(--mute);font-size:13px;max-width:none;margin:0 0 6px}
.foot a{color:var(--mute)}
@media(max-width:560px){.top nav a.hide{display:none}th,td{padding:6px 7px;font-size:13.5px}}
"""


def notfound(order):
    """404.html: GitHub Pages la sirve para cualquier dirección que no exista; rutas absolutas porque puede salir a cualquier profundidad"""
    by = {c['key']: c for c in DATA}
    return ('<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>Página no encontrada | Parrilla Neuronal</title>\n'
            '<meta name="robots" content="noindex">\n<meta name="theme-color" content="#0c0f12">\n<link rel="icon" href="%s/icon.svg" type="image/svg+xml">\n'
            '<link rel="stylesheet" href="%s/fonts/fonts.css?v=1">\n'
            '<link rel="stylesheet" href="%s/circuitos/c.css?v=%s">\n</head>\n<body>\n<div class="wrap">\n'
            '<header class="top"><a class="brand" href="%s/">Parrilla <span>Neuronal</span></a><nav aria-label="Secciones"><a href="%s/circuitos/">Circuitos</a><a class="btn sm" href="%s/">Jugar gratis</a></nav></header>\n'
            '<main>\n<h1>Esta página se ha salido de la pista</h1>\n<p class="sub">La dirección no existe o ha cambiado. El simulador y los circuitos siguen donde estaban.</p>\n'
            '<p><a class="btn" href="%s/">Ir al simulador</a></p>\n<h2>Los 17 circuitos</h2>\n<ul class="grid">\n%s</ul>\n</main>\n</div>\n</body>\n</html>\n') % (
        BASE, BASE, BASE, CSSV, BASE, BASE, BASE, BASE,
        ''.join('<li><a href="%s/circuitos/%s"><b>%s</b><small>%s</small></a></li>\n' % (BASE, META[k]['slug'], esc(META[k]['short']), esc(by[k]['place'])) for k in order))


def main():
    order = [c['key'] for c in DATA]
    open(os.path.join(OUT, '404.html'), 'w', encoding='utf-8').write(notfound(order))
    os.makedirs(os.path.join(OUT, 'circuitos'), exist_ok=True)
    open(os.path.join(OUT, 'circuitos', 'c.css'), 'w', encoding='utf-8').write(CSS)
    info = {}
    for c in DATA:
        t, info[c['key']] = page(c, order)
        open(os.path.join(OUT, 'circuitos', META[c['key']]['slug'] + '.html'), 'w', encoding='utf-8').write(t)
    open(os.path.join(OUT, 'circuitos', 'index.html'), 'w', encoding='utf-8').write(hub(order))
    json.dump({k: dict(slug=META[k]['slug'], short=META[k]['short'], tname=META[k]['tname'], url=info[k]['url'], title=info[k]['title'], desc=info[k]['desc']) for k in order},
              open(os.path.join(HERE, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k in order:
        a = info[k]['a']
        print(k.ljust(11), 'fondo', a['run'], '| frenada', {q: (round(v, 2) if isinstance(v, float) else v) for q, v in (a['brk'] or {}).items()}, '| a fondo %', a['pfull'], 'freno %', a['pbrk'], 'frenadas', a['nbrk'], 'fuertes', a['heavy'], '| marchas', a['gmin'], a['gmax'], '| >300', a['p300'], '<120', a['p120'])


if __name__ == '__main__':
    main()
