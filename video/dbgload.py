import asyncio, sys, time, subprocess
from playwright.async_api import async_playwright
A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8792'], cwd='/home/claude/pages', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(.6)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=A)
            pg = await b.new_page(viewport={'width': 960, 'height': 540})
            t0 = time.time()
            pg.on('console', lambda m: m.type in ('error', 'warning') and 'GPU stall' not in m.text and print('%.0f' % (time.time() - t0), m.type, m.text[:1500], flush=True))
            pg.on('pageerror', lambda e: print('%.0f' % (time.time() - t0), 'PAGEERR', str(e)[:1500], flush=True))
            await pg.add_init_script("try{localStorage.setItem('pn3-q',JSON.stringify('high'));localStorage.setItem('pn3-view',JSON.stringify('3d'))}catch(e){}")
            await pg.goto('http://localhost:8792/index.html', wait_until='domcontentloaded')
            await pg.wait_for_selector('#rTrack', state='visible', timeout=300000)
            await pg.wait_for_timeout(1500)
            await pg.select_option('#rTrack', index=int(sys.argv[1]))
            await pg.evaluate("document.getElementById('rGo').click()")
            for k in range(400):
                await pg.wait_for_timeout(1000)
                st = await pg.evaluate('[window.__app&&__app.phase, window.R3D&&R3D.__fx].join(" ")')
                if k % 20 == 0: print('%.0f' % (time.time() - t0), 'estado', st, flush=True)
                if st.startswith('run'): print('RUN', st, '%.0f s' % (time.time() - t0)); break
            await b.close()
    finally:
        srv.kill()
asyncio.run(main())
