"""Captura de la interfaz real en móvil (vertical) para elegir qué panel enseñar. uso: python3 uiprobe.py"""
import asyncio, subprocess, time, os
from playwright.async_api import async_playwright
A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
PORT = '8766'
async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', PORT], cwd='/home/claude/pages', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=A)
            pg = await b.new_page(viewport={'width': 540, 'height': 960}, device_scale_factor=2, is_mobile=True, has_touch=True)
            await pg.add_init_script("try{localStorage.setItem('pn3-q',JSON.stringify('low'));localStorage.setItem('pn3-view',JSON.stringify('3d'))}catch(e){}")
            await pg.goto('http://localhost:%s/index.html' % PORT, wait_until='domcontentloaded')
            await pg.wait_for_selector('#rTrack', state='visible', timeout=120000); await pg.wait_for_timeout(1500)
            await pg.select_option('#rTrack', index=12); await pg.select_option('#rWeather', 'seco'); await pg.select_option('#rTeam', '0')
            await pg.evaluate("document.getElementById('rGo').click()")
            for k in range(400):
                await pg.wait_for_timeout(1000)
                if await pg.evaluate('!!(window.__app&&__app.w&&__app.phase==="run")'): break
            await pg.evaluate("document.getElementById('titlecard')&&(document.getElementById('titlecard').hidden=true)")
            await pg.evaluate("(()=>{const w=__app.w;for(let i=0;i<60*230;i++)Sim.raceStep(w)})()")
            await pg.wait_for_timeout(4000)
            await pg.evaluate("(()=>{const w=__app.w,c=w.cars.find(q=>q.mgr)||w.order[2];__app.sel=c;document.querySelector('#mnav button[data-g=car]').click()})()")
            await pg.wait_for_timeout(5000)
            await pg.screenshot(path='/home/claude/trailer/ui/full.png', full_page=True, timeout=120000)
            print(await pg.evaluate("[document.documentElement.scrollHeight, [...document.querySelectorAll('section.card h2 .t')].map(e=>e.textContent+':'+Math.round(e.getBoundingClientRect().top+scrollY)+':'+(e.closest('section').offsetParent?1:0)).join(' | ')].join(' ## ')"))
            await b.close()
    finally: srv.kill()
asyncio.run(main())
