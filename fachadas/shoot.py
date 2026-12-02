#!/usr/bin/env python3
"""Fotografía la calle de prueba de fachadas: python3 shoot.py "street,tv,close" [tod=day] [extra=&set=med] [tag]"""
import asyncio, base64, os, subprocess, sys, time
from playwright.async_api import async_playwright
A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
PORT = 8799
D = os.path.dirname(os.path.abspath(__file__))
async def main():
    views = sys.argv[1].split(',')
    tod = sys.argv[2] if len(sys.argv) > 2 else 'day'
    extra = sys.argv[3] if len(sys.argv) > 3 else ''
    tag = sys.argv[4] if len(sys.argv) > 4 else 'a'
    srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT)], cwd=D, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(.6)
    os.makedirs(D + '/out', exist_ok=True)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=A)
            for v in views:
                pg = await b.new_page(viewport={'width': 1280, 'height': 720})
                errs = []
                pg.on('console', lambda m: m.type in ('error', 'warning') and errs.append(m.text[:2000]))
                pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:500]))
                t0 = time.time()
                await pg.goto('http://localhost:%d/lab.html?view=%s&tod=%s%s' % (PORT, v, tod, extra))
                for k in range(240):
                    await pg.wait_for_timeout(500)
                    if await pg.evaluate('window.__ready===true') or errs and any('Shader Error' in e or 'PAGEERR' in e for e in errs): break
                d = await pg.evaluate("document.querySelector('canvas').toDataURL('image/jpeg',.92)")
                fn = '%s/out/%s_%s_%s.jpg' % (D, tag, v, tod)
                open(fn, 'wb').write(base64.b64decode(d.split(',', 1)[1]))
                print(v, tod, '%.1f s' % (time.time() - t0), fn, flush=True)
                for e in errs[:3]: print('  ERR', e[:1500])
                await pg.close()
            await b.close()
    finally:
        srv.kill()
asyncio.run(main())
