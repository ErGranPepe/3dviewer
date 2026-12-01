#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Imágenes para compartir (1200×630): una por circuito (circuitos/img/<slug>.jpg) y, con --home fotograma.jpg, la general (og.jpg).

  python3 ogimg.py [carpeta_de_salida]                 # las 17 de circuitos
  python3 ogimg.py [carpeta_de_salida] --home foto.jpg # solo og.jpg, sobre un fotograma real del juego
"""
import asyncio
import io
import os
import sys

from PIL import Image
from playwright.async_api import async_playwright

sys.argv, ARGS = sys.argv[:1], sys.argv[1:]          # gen.py lee sys.argv al importarse
import gen  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = ARGS[0] if ARGS and not ARGS[0].startswith('--') else '/home/claude/pages'
HOME = ARGS[ARGS.index('--home') + 1] if '--home' in ARGS else None
SIDE = ARGS[ARGS.index('--side') + 1] if '--side' in ARGS else 'left'
POS = ARGS[ARGS.index('--pos') + 1] if '--pos' in ARGS else 'center'
SIZE = ARGS[ARGS.index('--size') + 1] if '--size' in ARGS else 'cover'

FONTS = ''.join("@font-face{font-family:'%s';font-weight:%d;src:url('file://%s/fonts/%s-latin-%d-normal.woff2')}" % (n, w, HERE, f, w)
                for n, f, ws in (('Barlow Condensed', 'barlow-condensed', (600, 700, 800)), ('Barlow', 'barlow', (400, 500, 600))) for w in ws)

CSS = FONTS + """
*{box-sizing:border-box}
body{margin:0;width:1200px;height:630px;background:#0c0f12;color:#e9eef3;font-family:Barlow,sans-serif;overflow:hidden;position:relative}
.bg{position:absolute;inset:0;background:radial-gradient(820px 520px at 74% 46%,#1b222b 0,#0c0f12 72%)}
.brand{position:absolute;left:56px;top:46px;font:800 28px 'Barlow Condensed';letter-spacing:.06em;text-transform:uppercase;white-space:nowrap}
.brand span{color:#ff6b1a}
.t{position:absolute;left:56px;top:128px;width:540px}
h1{font:800 88px/.94 'Barlow Condensed';text-transform:uppercase;margin:0 0 14px;letter-spacing:.01em}
h1.l{font-size:70px}
.place{font:500 27px Barlow;color:#b8c1ca}
.stats{position:absolute;left:56px;bottom:118px;display:flex;gap:38px}
.stats b{display:block;font:700 46px/1 'Barlow Condensed';font-variant-numeric:tabular-nums}
.stats span{font:500 15px Barlow;color:#8b97a4;text-transform:uppercase;letter-spacing:.08em}
.tag{position:absolute;left:56px;bottom:48px;font:600 23px Barlow}
.tag i{color:#ff6b1a;font-style:normal}
.mapbox{position:absolute;right:22px;top:25px;width:590px;height:580px}
.mapbox svg{display:block;width:590px;height:580px;min-width:0!important;max-width:none!important}
.ph{position:absolute;inset:0;background-size:cover;background-position:center}
.sh{position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,10,13,.93) 0,rgba(8,10,13,.72) 36%,rgba(8,10,13,0) 68%),linear-gradient(0deg,rgba(8,10,13,.75) 0,rgba(8,10,13,0) 36%)}
.hb{position:absolute;left:56px;top:150px;width:640px}
.hb h1{font-size:112px;line-height:.88;margin-bottom:20px}
.hb h1 span{color:#ff6b1a}
.hb p{font:500 31px/1.22 Barlow;margin:0;color:#e9eef3}
.pills{position:absolute;left:56px;bottom:52px;display:flex;gap:12px}
.pills span{font:600 21px Barlow;background:rgba(19,23,28,.82);border:1px solid #3a424c;border-radius:6px;padding:9px 14px}
.pills span.o{background:#ff6b1a;border-color:#ff6b1a;color:#14100c;font:700 23px 'Barlow Condensed';letter-spacing:.06em;text-transform:uppercase;padding:10px 16px}
"""


def circuit_html(c):
    m = gen.META[c['key']]
    cs = gen.corners_of(c)
    return ('<!doctype html><meta charset="utf-8"><style>%s</style><div class="bg"></div><div class="brand">Parrilla <span>Neuronal</span></div>'
            '<div class="t"><h1 class="%s">%s</h1><div class="place">%s</div></div>'
            '<div class="stats"><div><b>%s km</b><span>Longitud</span></div><div><b>%d</b><span>Curvas</span></div><div><b>%d km/h</b><span>Punta real</span></div></div>'
            '<div class="tag">Mapa de velocidades reales <i>·</i> Córrelo gratis en el navegador</div>'
            '<div class="mapbox">%s</div>') % (
        CSS, 'l' if len(m['short']) > 11 else '', gen.esc(m['short']), gen.esc(c['place']), gen.km(m['oficial'] * 1000), len(cs), round(c['vmaxReal']),
        gen.map_svg(c, W=590, H=580, pad=46, stroke=8, labels=True, font=13, meta=True))


def home_html(photo, side='left', pos='center', size='cover'):
    r = side == 'right'
    sh = ('linear-gradient(%s,rgba(8,10,13,.92) 0,rgba(8,10,13,.74) 30%%,rgba(8,10,13,0) 58%%),linear-gradient(0deg,rgba(8,10,13,.8) 0,rgba(8,10,13,0) 30%%)' % ('270deg' if r else '90deg'))
    return ('<!doctype html><meta charset="utf-8"><style>%s</style><div class="ph" style="background-image:url(\'file://%s\');background-position:%s;background-size:%s"></div><div class="sh" style="background:%s"></div>'
            '<div class="brand" style="%s">Gratis <span>·</span> En el navegador <span>·</span> Sin descargas</div>'
            '<div class="hb" style="%s"><h1>Parrilla<br><span>Neuronal</span></h1><p>Simulador de carreras con pilotos de inteligencia artificial</p></div>'
            '<div class="pills" style="%s"><span class="o">Jugar gratis</span><span>17 circuitos reales</span><span>Reglamento 2026</span></div>') % (
        CSS, photo, pos, size, sh, 'left:auto;right:56px' if r else '', 'left:auto;right:56px;width:500px' if r else 'width:500px', 'left:auto;right:56px' if r else '')


def save(png, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.open(io.BytesIO(png)).convert('RGB').save(path, 'JPEG', quality=86, optimize=True, progressive=True)
    return os.path.getsize(path)


async def show(pg, doc):
    tmp = os.path.join(HERE, '_og.html')                 # desde un archivo: about:blank no puede cargar fuentes ni fotos locales
    open(tmp, 'w', encoding='utf-8').write(doc)
    await pg.goto('file://' + tmp)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1200, 'height': 630}, device_scale_factor=1)
        if HOME:
            await show(pg, home_html(os.path.abspath(HOME), SIDE, POS, SIZE))
            await pg.evaluate('document.fonts.ready')
            await pg.wait_for_timeout(500)
            print('og.jpg', save(await pg.screenshot(type='png'), os.path.join(OUT, 'og.jpg')))
        else:
            for c in gen.DATA:
                await show(pg, circuit_html(c))
                await pg.evaluate('document.fonts.ready')
                await pg.wait_for_timeout(120)
                dst = os.path.join(OUT, 'circuitos', 'img', gen.META[c['key']]['slug'] + '.jpg')
                print(os.path.basename(dst), save(await pg.screenshot(type='png'), dst))
        await b.close()

asyncio.run(main())
