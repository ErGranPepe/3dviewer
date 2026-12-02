"""Fotos fijas del juego desde cámaras de prueba (para comparar antes y después). Uso:
  python3 studio.py plan.json [etiqueta]
plan.json: {"track": 13, "quality": "high", "w": 1280, "h": 720, "noFx": false, "tod": "day", "skip": 4,
            "views": [{"name": "casino", "f": .22, "ahead": 40, "lat": 0, "h": 1.1, "lat2": 0, "h2": 1.6, "fov": 72},
                      {"name": "tv1", "cam": "tv", "car": 0, "skip": 30}]}
Cada vista con "f" pone la cámara de prueba en el punto f de la vuelta (0..1), a "lat" m del eje (positivo = izquierda)
y "h" m de altura, mirando al punto "ahead" m más adelante (lat2, h2). Con "cam" usa la cámara del juego sobre el coche."""
import asyncio, base64, json, os, subprocess, sys, time
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'film.py'), encoding='utf-8').read()
INIT = SRC.split('INIT = r"""')[1].split('"""')[0]
CSS = SRC.split('CSS = """')[1].split('"""')[0]
A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
PORT = os.environ.get('PORT', '8793')
ROOT = os.environ.get('ROOT', '/home/claude/pages')
OUT = '/home/claude/trailer/studio'


async def main():
    plan = json.load(open(sys.argv[1]))
    tag = sys.argv[2] if len(sys.argv) > 2 else 'x'
    os.makedirs(OUT, exist_ok=True)
    W, H = plan.get('w', 1280), plan.get('h', 720)
    srv = subprocess.Popen(['python3', '-m', 'http.server', PORT], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=A)
            pg = await b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
            errs = []
            pg.set_default_timeout(600000)
            pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:300]))
            pg.on('console', lambda m: m.type in ('error', 'warning') and 'GPU stall' not in m.text and 'ERR_' not in m.text and errs.append(m.type.upper() + ' ' + m.text[:600]))
            await pg.add_init_script("try{localStorage.setItem('pn3-q',JSON.stringify('%s'));localStorage.setItem('pn3-view',JSON.stringify('3d'))}catch(e){}" % plan.get('quality', 'high'))
            await pg.add_init_script(INIT)
            if plan.get('noFx'): await pg.add_init_script("window.__noFx=1")
            t0 = time.time()
            await pg.goto('http://localhost:%s/index.html' % PORT, wait_until='domcontentloaded')
            await pg.wait_for_selector('#rTrack', state='visible', timeout=300000)
            await pg.wait_for_timeout(1500)
            if plan.get('noFx'): await pg.evaluate("window.R3D && (R3D.__noFx = true)")
            await pg.select_option('#rTrack', index=int(plan['track']), timeout=300000)
            if plan.get('tod'):
                try: await pg.select_option('#rTime', plan['tod'])
                except Exception as e: print('tod', str(e)[:100])
            await pg.evaluate("document.getElementById('rGo').click()")
            for k in range(600):
                await pg.wait_for_timeout(1000)
                if await pg.evaluate('!!(window.__app&&__app.w&&__app.phase==="run")'): break
            await pg.evaluate("document.getElementById('titlecard')&&(document.getElementById('titlecard').hidden=true)")
            await pg.add_style_tag(content=CSS)
            await pg.evaluate("window.dispatchEvent(new Event('resize'))")
            await pg.wait_for_timeout(1500)
            await pg.evaluate("R3D.__px(%f)" % float(plan.get('px', 1)))
            await pg.evaluate("__vt.start()")
            for k in range(3): await pg.evaluate("__vt.frame(1000/30)")
            info = await pg.evaluate("[__app.w.track.key, __app.w.track.N, __app.w.track.ds.toFixed(2), R3D.__fx||0].join(' ')")
            print('cargado en', round(time.time() - t0), 's', info, flush=True)
            sk = float(plan.get('skip', 0))
            if sk > 0: await pg.evaluate("(n => { const w = __app.w; for (let k = 0; k < n; k++) Sim.raceStep(w) })(%d)" % int(sk * 60))
            for v in plan['views']:
                t1 = time.time()
                if v.get('skip'): await pg.evaluate("(n => { const w = __app.w; for (let k = 0; k < n; k++) Sim.raceStep(w) })(%d)" % int(float(v['skip']) * 60))
                if v.get('js'): print('   JS', json.dumps(await pg.evaluate(v['js']), ensure_ascii=False)[:1500], flush=True)
                if 'f' in v:
                    await pg.evaluate("""(v => { const tr = __app.w.track, N = tr.N, i = Math.round(v.f * N) % N, j = (i + Math.round((v.ahead || 40) / tr.ds) + N) % N;
                        R3D.__look(i, v.lat || 0, v.h || 1.1, j, v.lat2 || 0, v.h2 || 1.5, v.fov || 70) })""", v)
                elif v.get('keep'):
                    pass
                elif 'camW' in v:
                    await pg.evaluate("(a => R3D.__camW(a))", v['camW'])
                else:
                    await pg.evaluate("R3D.__look(null); R3D.__camW(null)")
                    await pg.evaluate("""(sh => { const w = __app.w; __app.director = false;
                        if (sh.car != null) { const c = typeof sh.car === 'string' ? w.cars.find(q => q.code === sh.car) : w.order[sh.car]; if (c) { __app.sel = c; window.__focus = c.code } }
                        if (sh.cam) R3D.setCam(sh.cam) })""", v)
                for k in range(int(v.get('warm', 6))): await pg.evaluate("__vt.frame(1000/30)")
                d = await pg.evaluate("(()=>{__vt.frame(1000/30);return __vt.grab(.92)})()")
                fn = '%s/%s_%s.jpg' % (OUT, tag, v['name'])
                open(fn, 'wb').write(base64.b64decode(d.split(',', 1)[1]))
                if v.get('ray'): print('   RAY', json.dumps(await pg.evaluate("(p => R3D.__ray(p))", v['ray']), ensure_ascii=False)[:1500], flush=True)
                lab = await pg.evaluate("R3D.label ? R3D.label() : ''")
                print('FOTO', v['name'], lab, '%.0f s' % (time.time() - t1), fn, flush=True)
            await pg.evaluate("R3D.__look(null); R3D.__camW(null)")
            print('\n'.join(errs[:10]) or 'sin errores de página')
            await b.close()
    finally:
        srv.kill()

asyncio.run(main())
