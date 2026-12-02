"""Rodaje de la interfaz real en móvil (vertical, 540×960 a densidad 2 = 1080×1920), con el mismo reloj virtual que film.py.
Deja scenes/ui_<nombre>.mp4 por toma. uso: python3 uifilm.py   (PROBE=1: un fotograma por toma en frames/)
"""
import asyncio, json, os, subprocess, sys, time
from playwright.async_api import async_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
PORT = os.environ.get('PORT', '8771')
OUT = '/home/claude/trailer'
FPS = 30
INIT = open(OUT + '/film.py').read().split('INIT = r"""')[1].split('"""')[0]

SCROLL = """(sel => { const cards = [...document.querySelectorAll('section.card')].filter(e => e.offsetParent);
  const find = t => cards.find(e => { const h = e.querySelector('h2 .t'); return h && h.textContent.toLowerCase().includes(t) });
  const el = sel[0] === '#' ? document.querySelector(sel) : find(sel);
  if (!el) return 'no ' + sel; const st = document.getElementById('stage').getBoundingClientRect();
  window.scrollTo(0, el.getBoundingClientRect().top + scrollY - st.bottom - 64); return 'ok ' + Math.round(scrollY) })"""

SHOTS = [
    {'name': 'ui_cerebro', 'scroll': 'cerebro', 'dur': 3.4, 'skip': 150, 'cam': 'onboard'},
    {'name': 'ui_muro', 'scroll': '#wallCard', 'dur': 3.4, 'skip': 6, 'cam': 'onboard', 'tap': {'t': 1.25, 'text': 'Atacar'}},
    {'name': 'ui_traza', 'scroll': 'traza', 'dur': 3.4, 'skip': 5, 'cam': 'onboard'},
    {'name': 'ui_tele', 'scroll': 'telemetr', 'dur': 3.4, 'skip': 4, 'cam': 'chase'},
]


async def main():
    probe = bool(os.environ.get('PROBE'))
    srv = subprocess.Popen(['python3', '-m', 'http.server', PORT], cwd='/home/claude/pages', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=A)
            pg = await b.new_page(viewport={'width': 540, 'height': 960}, device_scale_factor=2, is_mobile=True, has_touch=True)
            errs = []
            pg.set_default_timeout(600000)
            pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:300]))
            await pg.add_init_script("try{localStorage.setItem('pn3-q',JSON.stringify('high'));localStorage.setItem('pn3-view',JSON.stringify('3d'))}catch(e){}")
            await pg.add_init_script(INIT)
            t0 = time.time()
            await pg.goto('http://localhost:%s/index.html' % PORT, wait_until='domcontentloaded')
            await pg.wait_for_selector('#rTrack', state='visible', timeout=300000)
            await pg.wait_for_timeout(1500)
            await pg.select_option('#rTrack', index=12, timeout=300000); await pg.select_option('#rWeather', 'seco', timeout=300000); await pg.select_option('#rTeam', '0', timeout=300000)
            await pg.evaluate("document.getElementById('rGo').click()")
            for k in range(900):
                await pg.wait_for_timeout(1000)
                if await pg.evaluate('!!(window.__app&&__app.w&&__app.phase==="run")'): break
            print('cargado en', round(time.time() - t0), 's', flush=True)
            await pg.evaluate("document.getElementById('titlecard')&&(document.getElementById('titlecard').hidden=true)")
            await pg.evaluate("(()=>{const w=__app.w,c=w.cars.find(q=>q.mgr)||w.order[2];__app.sel=c;__app.director=false;window.__car=c.code;document.querySelector('#mnav button[data-g=car]').click()})()")
            await pg.wait_for_timeout(1200)
            await pg.evaluate("R3D.__px(1.5)")
            await pg.evaluate("__vt.start()")
            await pg.wait_for_timeout(300)
            for k in range(3): await pg.evaluate("__vt.frame(1000/30)")
            print('lienzo', await pg.evaluate("[document.getElementById('cv3').width, document.getElementById('cv3').height, window.__car].join(' ')"), flush=True)
            for sh in SHOTS:
                t1 = time.time(); name = sh['name']
                left = int(sh.get('skip', 0) * 60)
                while left > 0:
                    n = min(left, 600)
                    await pg.evaluate("(()=>{const w=__app.w;for(let i=0;i<%d;i++)Sim.raceStep(w)})()" % n); left -= n
                await pg.evaluate("(cam => { const w = __app.w, c = w.cars.find(q => q.code === window.__car); __app.sel = c; __app.director = false; R3D.setCam(cam) })", sh['cam'])
                for k in range(8): await pg.evaluate("__vt.frame(1000/30)")
                print('  desplaza', await pg.evaluate(SCROLL, sh['scroll']), flush=True)
                await pg.wait_for_timeout(600)
                for k in range(6): await pg.evaluate("__vt.frame(1000/30)")
                if probe:
                    await pg.screenshot(path='%s/frames/%s.jpg' % (OUT, name), type='jpeg', quality=92)
                    print('PROBE', name, '%.0f s' % (time.time() - t1), flush=True); continue
                n = int(round(sh['dur'] * FPS)); tmp = '%s/scenes/%s.part.mp4' % (OUT, name)
                ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-vf', 'format=yuv420p',
                                       '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
                tap = sh.get('tap')
                for k in range(n):
                    if tap and k == int(round(tap['t'] * FPS)):
                        r = await pg.evaluate("""(txt => { const b = [...document.querySelectorAll('#wallCard button')].find(e => e.textContent.trim() === txt && e.offsetParent);
                            if (!b) return null; const q = b.getBoundingClientRect(); b.click(); return [q.left + q.width / 2, q.top + q.height / 2] })""", tap['text'])
                        print('  TOQUE', name, tap['text'], 'en', r, 'fotograma', k, flush=True)
                    await pg.evaluate("__vt.frame(1000/30)")
                    ff.stdin.write(await pg.screenshot(type='jpeg', quality=92))
                    if k % 30 == 0: print('  ', name, k, '/', n, '%.0f s' % (time.time() - t1), flush=True)
                ff.stdin.close()
                if ff.wait() == 0: os.replace(tmp, '%s/scenes/%s.mp4' % (OUT, name))
                print('TOMA', name, '| %d fotogramas en %.0f s' % (n, time.time() - t1), flush=True)
            print('\n'.join(errs[:8]) or 'sin errores de página')
            await b.close()
    finally:
        srv.kill()

asyncio.run(main())
