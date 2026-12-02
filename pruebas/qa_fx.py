import asyncio, json, subprocess, sys, time
from playwright.async_api import async_playwright
"""Todos los circuitos en calidad media o alta (las fachadas procedurales, azoteas, telón y grava solo existen ahí):
   python3 qa_fx.py high|med  → errores de página o de sombreador por circuito, nº de muros de fachada y si el telón mira al mar"""
Q = sys.argv[1] if len(sys.argv) > 1 else 'high'
PORT = 8789 if Q == 'high' else 8788
async def run():
    srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT)], cwd='/home/claude/pages', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.8)
    rep = {}
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
            pg = await b.new_page(viewport={'width': 960, 'height': 540}); errs = []
            pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:400]))
            pg.on('console', lambda m: m.type in ('error', 'warning') and ('Shader' in m.text or 'WebGL' in m.text and 'stall' not in m.text or m.type == 'error' and 'ERR_' not in m.text and 'TUNNEL' not in m.text) and errs.append(m.type + ' ' + m.text[:600]))
            await pg.add_init_script("try{localStorage.setItem('pn3-q',JSON.stringify('%s'));localStorage.setItem('pn3-view',JSON.stringify('3d'))}catch(e){}" % Q)
            await pg.goto('http://localhost:%d/index.html' % PORT, wait_until='domcontentloaded'); await pg.wait_for_timeout(2500)
            n = await pg.evaluate("document.getElementById('rTrack').options.length")
            for i in range(int(sys.argv[2]) if len(sys.argv) > 2 else 0, n):
                e0 = len(errs); t0 = time.time()
                await pg.select_option('#rTrack', index=i)
                await pg.evaluate("document.getElementById('rGo').click()")
                ok = False
                for k in range(500):
                    await pg.wait_for_timeout(700)
                    if await pg.evaluate('!!(window.__app&&__app.w&&__app.phase==="run")'): ok = True; break
                await pg.wait_for_timeout(4000)
                for c in ['heli', 'tv', 'low', 'onboard']:
                    await pg.evaluate("(()=>{const b=[...document.querySelectorAll('[data-c3]')].find(x=>x.dataset.c3==='%s');b&&b.click()})()" % c)
                    await pg.wait_for_timeout(1500)
                info = await pg.evaluate("[__app.w.track.key, R3D.__fx||0, R3D.__hland==null?'-':R3D.__hland, R3D.label?R3D.label():''].join(' | ')")
                rep['%02d %s' % (i, info)] = {'ok': ok, 'errs': errs[e0:], 's': round(time.time() - t0)}
                print(('ok   ' if ok and not errs[e0:] else 'FAIL ') + '%02d %s %ds' % (i, info, time.time() - t0), json.dumps(errs[e0:], ensure_ascii=False)[:800] if errs[e0:] else '', flush=True)
            await b.close()
    finally:
        srv.kill()
    json.dump(rep, open('qa/fx_%s.json' % Q, 'w'), indent=1, ensure_ascii=False)
asyncio.run(run())
