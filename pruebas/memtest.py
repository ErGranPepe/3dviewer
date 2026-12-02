import asyncio, subprocess, sys, time
from playwright.async_api import async_playwright
"""Memoria al cambiar de circuito varias veces en la misma página: python3 memtest.py raíz puerto"""
ROOT, PORT = sys.argv[1], sys.argv[2]
SEQ = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else '4,10,12,4,10,12,8,4').split(',')]
async def run():
    srv = subprocess.Popen(['python3', '-m', 'http.server', PORT], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-precise-memory-info'])
            pg = await b.new_page(viewport={'width': 960, 'height': 540}); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
            await pg.add_init_script("try{localStorage.setItem('pn3-q',JSON.stringify('high'));localStorage.setItem('pn3-view',JSON.stringify('3d'))}catch(e){}")
            await pg.goto('http://localhost:%s/index.html' % PORT, wait_until='domcontentloaded'); await pg.wait_for_timeout(2500)
            for i in SEQ:
                await pg.select_option('#rTrack', index=i)
                await pg.evaluate("document.getElementById('rGo').click()")
                for k in range(500):
                    await pg.wait_for_timeout(700)
                    if await pg.evaluate('!!(window.__app&&__app.w&&__app.phase==="run")'): break
                await pg.wait_for_timeout(5000)
                m = await pg.evaluate("""(() => { const g = new Set(); let inst = 0; R3D.__scene().traverse(o => { o.geometry && g.add(o.geometry); o.isInstancedMesh && inst++ }); return [R3D.__mem ? R3D.__mem() : null, g.size, inst] })()""")
                print(i, m, errs[-1:] if errs else '', flush=True)
            await b.close()
    finally:
        srv.kill()
asyncio.run(run())
