"""Rodaje del simulador publicado, fotograma a fotograma (reloj virtual: cada fotograma avanza 1/30 s de carrera
aunque el dibujo por software tarde segundos). Uso:
  python3 film.py plan.json            # rueda las tomas del plan y deja un .mp4 por toma en scenes/
  PROBE=1 python3 film.py plan.json    # solo saca un fotograma por toma (frames/<toma>.jpg) y mide tiempos
plan.json: {"track": 0, "weather": "seco", "regs": "2026", "laps": "8", "quality": "high", "w": 1080, "h": 1920,
            "shots": [{"name": "s1", "skip": 20, "cam": "tv", "car": 0, "dur": 3.0, "warm": 20, "director": false, "js": ""}]}
"""
import asyncio, base64, json, os, subprocess, sys, time
from playwright.async_api import async_playwright

A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
PORT = os.environ.get('PORT', '8765')
OUT = '/home/claude/trailer'
FPS = 30

INIT = r"""
(() => {
  const rRAF = window.requestAnimationFrame.bind(window), rCAF = window.cancelAnimationFrame.bind(window), rNow = performance.now.bind(performance);
  const V = window.__vt = { on: false, t: 0, q: [], id: 1e6 };
  window.requestAnimationFrame = cb => { if (!V.on) return rRAF(cb); const id = V.id++; V.q.push([id, cb]); return id };
  window.cancelAnimationFrame = id => { if (id >= 1e6) V.q = V.q.filter(e => e[0] !== id); else rCAF(id) };
  performance.now = () => V.on ? V.t : rNow();
  V.start = () => { V.t = rNow(); V.on = true };
  V.frame = ms => { V.t += ms; const q = V.q; V.q = []; for (const e of q) { try { e[1](V.t) } catch (err) { console.error('FRAME ' + err) } } };
  V.grab = (q) => {
    const c3 = document.getElementById('cv3'), ln = document.getElementById('lens');
    try { const gl = c3.getContext('webgl2') || c3.getContext('webgl'); if (gl && gl.isContextLost()) return 'LOST' } catch (e) {}
    // el juego enseña el lienzo 3D con transform: scaleX(-1) por CSS (el paso este-norte → X-Z refleja el mundo y ese
    // espejo lo endereza); toDataURL lee el lienzo sin el CSS, así que hay que aplicar el mismo espejo aquí o la toma sale
    // reflejada (curvas al revés y rótulos en espejo). La lente (gotas) va en pantalla, sin espejo.
    const tf = getComputedStyle(c3).transform, mir = !!tf && tf !== 'none' && new DOMMatrix(tf).a < 0;
    const lens = ln && !ln.hidden && ln.width > 0;
    if (!mir && !lens) return c3.toDataURL('image/jpeg', q || .92);
    const o = V.o || (V.o = document.createElement('canvas'));
    o.width = c3.width; o.height = c3.height;
    const g = o.getContext('2d');
    g.setTransform(mir ? -1 : 1, 0, 0, 1, mir ? o.width : 0, 0); g.drawImage(c3, 0, 0); g.setTransform(1, 0, 0, 1, 0, 0);
    lens && g.drawImage(ln, 0, 0, o.width, o.height);
    return o.toDataURL('image/jpeg', q || .92)
  };
})();
"""

CSS = """
html,body{overflow:hidden!important;background:#000!important}
#stage{position:fixed!important;left:0!important;top:0!important;width:100vw!important;height:100vh!important;z-index:99999!important;margin:0!important;border-radius:0!important;max-height:none!important;aspect-ratio:auto!important}
#stage>*:not(#cv3):not(#lens){visibility:hidden!important}
#cv3,#lens{position:absolute!important;left:0!important;top:0!important;width:100vw!important;height:100vh!important}
"""


async def main():
    plan = json.load(open(sys.argv[1]))
    probe = bool(os.environ.get('PROBE'))
    W, H = plan.get('w', 1080), plan.get('h', 1920)
    srv = subprocess.Popen(['python3', '-m', 'http.server', PORT], cwd='/home/claude/pages', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=A)
            pg = await b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
            errs = []
            pg.set_default_timeout(600000)
            pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:300]))
            pg.on('console', lambda m: m.type == 'error' and 'ERR_' not in m.text and errs.append('CONSOLE ' + m.text[:300]))
            await pg.add_init_script("try{localStorage.setItem('pn3-q',JSON.stringify('%s'));localStorage.setItem('pn3-view',JSON.stringify('3d'))}catch(e){}" % plan.get('quality', 'high'))
            await pg.add_init_script(INIT)
            t0 = time.time()
            await pg.goto('http://localhost:%s/index.html' % PORT, wait_until='domcontentloaded')
            await pg.wait_for_selector('#rTrack', state='visible', timeout=300000)
            await pg.wait_for_timeout(2000)
            await pg.select_option('#rTrack', index=int(plan['track']), timeout=300000)
            for sel, key in (('#rWeather', 'weather'), ('#rRegs', 'regs'), ('#rLaps', 'laps')):
                if plan.get(key) is not None:
                    try: await pg.select_option(sel, str(plan[key]), timeout=300000)
                    except Exception as e: print('sel', sel, str(e)[:120])
            if plan.get('pre'): await pg.evaluate(plan['pre'])
            await pg.evaluate("document.getElementById('rGo').click()")
            for k in range(600):
                await pg.wait_for_timeout(1000)
                if await pg.evaluate('!!(window.__app&&__app.w&&__app.phase==="run")'): break
            print('cargado en', round(time.time() - t0), 's', await pg.evaluate("[__app.w.track.key, __app.view, R3D.camMode(), document.getElementById('cv3').width, document.getElementById('cv3').height, window.devicePixelRatio].join(' ')"), flush=True)
            await pg.evaluate("document.getElementById('titlecard')&&(document.getElementById('titlecard').hidden=true)")
            await pg.add_style_tag(content=CSS)
            await pg.evaluate("window.dispatchEvent(new Event('resize'))")
            await pg.wait_for_timeout(1500)
            # resolución interna fija (sin el ajuste automático, que con el reloj virtual creería ir a 30 fps y la bajaría)
            await pg.evaluate("R3D.__px(%f)" % float(plan.get('px', 1)))
            await pg.wait_for_timeout(500)
            await pg.evaluate("__vt.start()")
            await pg.wait_for_timeout(300)
            # un par de fotogramas para que el bucle pase al reloj virtual
            for k in range(3): await pg.evaluate("__vt.frame(1000/30)")
            print('lienzo', await pg.evaluate("[document.getElementById('cv3').width, document.getElementById('cv3').height, __app.w.t.toFixed(1), __app.w.started].join(' ')"), flush=True)
            simT = 0.0
            for sh in plan['shots']:
                name = sh['name']
                t1 = time.time()
                # avance rápido de la carrera (solo física) hasta el momento de la toma
                # (con "until": una condición en JS sobre w que se mira cada 0,1 s de carrera; "skip" pasa a ser el máximo)
                skip = float(sh.get('skip', 0))
                hit = None
                if skip > 0:
                    left = int(skip * 60)
                    while left > 0:
                        n = min(left, 600)
                        r = await pg.evaluate("""(a => { const w = __app.w, f = a.until ? new Function('w', 'return (' + a.until + ')') : null; let n = 0;
                            for (; n < a.max; n++) { Sim.raceStep(w); if (f && n % 6 === 5 && f(w)) return { hit: true, n: n + 1 } } return { hit: false, n } })""", {'until': sh.get('until'), 'max': n})
                        left -= r['n']
                        if r['hit']: hit = True; break
                    if sh.get('until') and not hit: print('  AVISO', name, 'la condición no se cumplió en', skip, 's', flush=True)
                await pg.evaluate("""(sh => { const w = __app.w; __app.director = !!sh.director;
                    if (sh.car != null) { const code = sh.car === '__pick' ? window.__pick : sh.car, c = typeof code === 'string' ? w.cars.find(q => q.code === code) : w.order[code]; if (c) { __app.sel = c; window.__focus = c.code } }
                    if (sh.cam) R3D.setCam(sh.cam);
                    if (sh.js) (0, eval)(sh.js) })""", sh)
                warm = int(sh.get('warm', 12))
                for k in range(warm): await pg.evaluate("__vt.frame(1000/30)")
                info = await pg.evaluate("[__app.w.t.toFixed(1), R3D.camMode(), R3D.label ? R3D.label() : '', window.__focus || '', __app.w.rain != null ? __app.w.rain.toFixed(2) : ''].join(' | ')")
                if probe:
                    tA = time.time()
                    for k in range(2): await pg.evaluate("__vt.frame(1000/30)")
                    per = (time.time() - tA) / 2
                    d = await pg.evaluate("(()=>{__vt.frame(1000/30);return __vt.grab(.92)})()")
                    open('%s/frames/%s.jpg' % (OUT, name), 'wb').write(base64.b64decode(d.split(',', 1)[1]))
                    # con SSHOT=1, además la captura de pantalla normal (lo que ve quien juega), para comparar
                    if os.environ.get('SSHOT'): await pg.screenshot(path='%s/frames/%s_ss.jpg' % (OUT, name), type='jpeg', quality=90)
                    print('PROBE', name, info, '| %.2f s/fotograma' % per, '| prep %.0f s' % (tA - t1), flush=True)
                    continue
                n = int(round(float(sh['dur']) * FPS))
                tmp = '%s/scenes/%s.part.mp4' % (OUT, name)
                ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-vf', 'format=yuv420p',
                                       '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
                for k in range(n):
                    d = await pg.evaluate("(()=>{__vt.frame(1000/30);return __vt.grab(.92)})()")
                    if d == 'LOST': print('CONTEXTO WEBGL PERDIDO en', name, k, flush=True); ff.stdin.close(); ff.wait(); raise SystemExit(3)
                    ff.stdin.write(base64.b64decode(d.split(',', 1)[1]))
                    if k % 30 == 0: print('  ', name, k, '/', n, '%.0f s' % (time.time() - t1), flush=True)
                ff.stdin.close()
                if ff.wait() == 0: os.replace(tmp, '%s/scenes/%s.mp4' % (OUT, name))
                print('TOMA', name, info, '| %d fotogramas en %.0f s' % (n, time.time() - t1), flush=True)
            print('\n'.join(errs[:8]) or 'sin errores de página')
            await b.close()
    finally:
        srv.kill()

asyncio.run(main())
