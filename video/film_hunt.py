#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Caza de un adelantamiento que se devuelve (reglamento 2026), grabado del juego con el reloj virtual de film.py.

  python3 film_hunt.py hunt.json

hunt.json: {"track": 12, "laps": "20", "w": 808, "h": 1438, "px": 1, "quality": "high", "cam": "chase", "out": "hunt", "maxTries": 6}

1. Avanza solo la física hasta que un piloto A lanza un ataque con batería (eTac = 1) sobre el de delante B, a menos de
   0,35 s, con recta por delante y más batería que B.
2. Graba hasta 2 s después de que A pase a B (máximo 8 s). Si no pasa, descarta y vuelve al paso 1.
3. Avanza solo la física (máximo 120 s de carrera) hasta que B ataca a A con batería; graba hasta 2 s después de que B lo
   repase (máximo 9 s). Si B no lo repasa, descarta todo y vuelve al paso 1.
Deja scenes/<out>_1.mp4, scenes/<out>_2.mp4 y work/<out>.json (por fotograma: tiempo, batería y velocidad de A y B, distancia).
"""
import asyncio
import base64
import json
import os
import subprocess
import sys
import time

from playwright.async_api import async_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'film.py'), encoding='utf-8').read()
INIT = SRC.split('INIT = r"""')[1].split('"""')[0]
CSS = SRC.split('CSS = """')[1].split('"""')[0]
A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
OUT = '/home/claude/trailer'
FPS = 30
PORT = os.environ.get('PORT', '8794')

JS = r"""
window.__H = {
  // primer paso: ataque con batería a punto de empezar
  find() {
    const w = __app.w, tr = w.track;
    if (!w.started || w.sc && w.sc.on || w.vsc > 0) return null;
    for (const a of w.cars) {
      // ataque con batería ya lanzado: ha salido del rebufo (atkSide) hacia el de delante
      if (a.eTac !== 1 || !a.atkSide || a.inPit || a.retired || a.finished || (a.laps || 0) < 1) continue;
      const b = a.atkTgt; if (!b || b.inPit || b.retired || b.finished || b.blue || a.ahead !== b) continue;
      const gap = a.aheadD / Math.max(20, a.u);
      if (gap > .3) continue;
      const left = tr.stL ? tr.stL[a.idx] : 0;
      if (left < 250) continue;
      return { a: a.code, b: b.code, gap: +gap.toFixed(2), left: Math.round(left), ba: +a.batt.toFixed(2), bb: +b.batt.toFixed(2), t: +w.t.toFixed(1) };
    }
    return null;
  },
  car(code) { return __app.w.cars.find(c => c.code === code) },
  passed(x, y, since) { const o = __app.w.ovBack || {}, cx = this.car(x), cy = this.car(y); const t = o[cx.id + '-' + cy.id]; return t != null && t > since ? t : null },
  counter(x, y) { // y (el adelantado) ataca a x con batería
    const w = __app.w, cx = this.car(x), cy = this.car(y);
    if (!cx || !cy || cx.inPit || cy.inPit || cx.retired || cy.retired) return 'fuera';
    // la devolución casi nunca es con batería (en frenada o al rebufo): basta con que salga del rebufo a por él
    if (cy.atkSide && cy.atkTgt === cx && cy.ahead === cx && cy.aheadD / Math.max(20, cy.u) < .3) return 'ataca';
    return null;
  },
  sample(x, y) { const w = __app.w, a = this.car(x), b = this.car(y), L = w.track.L; let d = ((a.prog || a.s) - (b.prog || b.s)); return [+w.t.toFixed(2), +a.batt.toFixed(3), +b.batt.toFixed(3), Math.round(a.u * 3.6), Math.round(b.u * 3.6), +d.toFixed(1), w.order.indexOf(a) + 1, w.order.indexOf(b) + 1] },
  step(n, until) { const w = __app.w; let k = 0; for (; k < n; k++) { Sim.raceStep(w); if (until && k % 6 === 5) { const r = until(); if (r) return { hit: r, n: k + 1 } } } return { hit: null, n: k } }
};
"""


async def main():
    cfg = json.load(open(sys.argv[1]))
    W, H, name = cfg.get('w', 808), cfg.get('h', 1438), cfg.get('out', 'hunt')
    srv = subprocess.Popen(['python3', '-m', 'http.server', PORT], cwd='/home/claude/pages', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=A)
            pg = await b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
            pg.set_default_timeout(600000)
            errs = []
            pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:300]))
            await pg.add_init_script("try{localStorage.setItem('pn3-q',JSON.stringify('%s'));localStorage.setItem('pn3-view',JSON.stringify('3d'))}catch(e){}" % cfg.get('quality', 'high'))
            await pg.add_init_script(INIT)
            await pg.goto('http://localhost:%s/index.html' % PORT, wait_until='domcontentloaded')
            await pg.wait_for_selector('#rTrack', state='visible', timeout=300000)
            await pg.wait_for_timeout(2000)
            await pg.select_option('#rTrack', index=int(cfg['track']))
            for sel, key in (('#rWeather', 'weather'), ('#rRegs', 'regs'), ('#rLaps', 'laps')):
                if cfg.get(key) is not None:
                    try: await pg.select_option(sel, str(cfg[key]))
                    except Exception as e: print('sel', sel, str(e)[:100])
            await pg.evaluate("document.getElementById('rGo').click()")
            for k in range(600):
                await pg.wait_for_timeout(1000)
                if await pg.evaluate('!!(window.__app&&__app.w&&__app.phase==="run")'): break
            await pg.evaluate("document.getElementById('titlecard')&&(document.getElementById('titlecard').hidden=true)")
            await pg.add_style_tag(content=CSS)
            await pg.evaluate("window.dispatchEvent(new Event('resize'))")
            await pg.wait_for_timeout(1500)
            await pg.evaluate("R3D.__px(%f)" % float(cfg.get('px', 1)))
            await pg.evaluate(JS)
            await pg.evaluate("__vt.start()")
            for k in range(3): await pg.evaluate("__vt.frame(1000/30)")
            print('listo', await pg.evaluate("[__app.w.track.key, document.getElementById('cv3').width, document.getElementById('cv3').height].join(' ')"), flush=True)

            async def film(tag, code, stop, maxs, data, pair):
                """graba con la cámara sobre code hasta que stop() devuelva un tiempo y pasen 2 s más (o maxs segundos)"""
                await pg.evaluate("(c => { const w = __app.w, car = w.cars.find(q => q.code === c); __app.director = false; __app.sel = car; window.__focus = c; R3D.setCam(%s) })" % json.dumps(cfg.get('cam', 'chase')), code)
                for k in range(4): await pg.evaluate("__vt.frame(1000/30)")
                tmp = '%s/scenes/%s.part.mp4' % (OUT, tag)
                ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-vf', 'format=yuv420p',
                                       '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
                t0 = await pg.evaluate("__app.w.t")
                hit, n, t1 = None, int(maxs * FPS), time.time()
                for k in range(n):
                    d = await pg.evaluate("(()=>{__vt.frame(1000/30);return __vt.grab(.92)})()")
                    if d == 'LOST': ff.stdin.close(); ff.wait(); raise SystemExit('contexto WebGL perdido')
                    ff.stdin.write(base64.b64decode(d.split(',', 1)[1]))
                    data.append(await pg.evaluate("__H.sample(%s, %s)" % (json.dumps(pair[0]), json.dumps(pair[1]))))
                    if hit is None:
                        hit = await pg.evaluate(stop)
                        if hit is not None: n = min(n, k + 1 + 2 * FPS); print('   ', tag, 'adelantamiento en', hit, 'fotograma', k, flush=True)
                    if k + 1 >= n: break
                    if k % 30 == 0: print('   ', tag, k, '%.0f s' % (time.time() - t1), flush=True)
                ff.stdin.close(); ff.wait()
                if hit is not None: os.replace(tmp, '%s/scenes/%s.mp4' % (OUT, tag))
                else: os.remove(tmp)
                return hit, t0

            for tri in range(int(cfg.get('maxTries', 6))):
                r = await pg.evaluate("__H.step(%d, () => __H.find())" % (60 * 600))   # hasta 10 min de carrera
                if not r['hit']:
                    print('sin ataque en 10 min de carrera'); break
                at = r['hit']; A_, B_ = at['a'], at['b']
                print('intento', tri + 1, 'ataque', at, flush=True)
                d1 = []
                hit1, t0 = await film(name + "_1", A_, "__H.passed(%s, %s, %f)" % (json.dumps(A_), json.dumps(B_), at["t"] - 1), 8.0, d1, (A_, B_))
                if hit1 is None:
                    print('   no llegó a pasar; sigo buscando', flush=True); continue
                # tras el adelantamiento: solo física hasta que B contraataca (como mucho 120 s)
                r2 = await pg.evaluate("__H.step(%d, () => __H.counter(%s, %s))" % (60 * 120, json.dumps(A_), json.dumps(B_)))
                if r2['hit'] != 'ataca':
                    print('   sin contraataque (%s); sigo buscando' % r2['hit'], flush=True); continue
                print('   contraataque de', B_, 'a los', await pg.evaluate("__app.w.t.toFixed(1)"), 's', flush=True)
                d2 = []
                hit2, t2 = await film(name + '_2', B_, "__H.passed(%s, %s, %f)" % (json.dumps(B_), json.dumps(A_), hit1), 9.0, d2, (A_, B_))
                if hit2 is None:
                    print('   no lo repasó; sigo buscando', flush=True); continue
                json.dump({'a': A_, 'b': B_, 'pase1': hit1, 'pase2': hit2, 'clip1': d1, 'clip2': d2, 'campos': ['t', 'battA', 'battB', 'kmhA', 'kmhB', 'dA-B', 'posA', 'posB'],
                           'pista': cfg['track']}, open('%s/work/%s.json' % (OUT, name), 'w'), ensure_ascii=False)
                print('CONSEGUIDO', A_, 'pasa a', B_, 'y', B_, 'se lo devuelve', round(hit2 - hit1, 1), 's después', flush=True)
                break
            print('\n'.join(errs[:6]) or 'sin errores de página')
            await b.close()
    finally:
        srv.kill()

asyncio.run(main())
