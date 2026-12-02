"""Capturas de pantalla (no de página entera) de la interfaz móvil real en las tres posiciones que se quieren rodar."""
import asyncio, subprocess, time
from playwright.async_api import async_playwright
A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
PORT = '8769'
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
            await pg.evaluate("(()=>{const w=__app.w;for(let i=0;i<60*150;i++)Sim.raceStep(w)})()")
            await pg.evaluate("(()=>{const w=__app.w,c=w.cars.find(q=>q.mgr)||w.order[2];__app.sel=c;__app.director=false;R3D.setCam('onboard');document.querySelector('#mnav button[data-g=car]').click()})()")
            await pg.wait_for_timeout(3000)
            print(await pg.evaluate("(()=>{const s=document.getElementById('stage').getBoundingClientRect(),w=document.querySelector('.stagewrap'),cs=getComputedStyle(w);return JSON.stringify({stage:[s.left,s.top,s.width,s.height],wrapPos:cs.position,wrapTop:cs.top,scrollY,cards:[...document.querySelectorAll('section.card')].filter(e=>e.offsetParent).map(e=>[e.id||e.querySelector('h2 .t')?.textContent,Math.round(e.getBoundingClientRect().top+scrollY),Math.round(e.getBoundingClientRect().height)])})})()"))
            for name, sel in (('wall', '#wallCard'), ('brain', 'brain'), ('trace', 'trace'), ('tele', 'tele')):
                await pg.evaluate("""(sel => { const cards = [...document.querySelectorAll('section.card')].filter(e => e.offsetParent);
                    const find = t => cards.find(e => (e.querySelector('h2 .t') || {}).textContent && e.querySelector('h2 .t').textContent.toLowerCase().includes(t));
                    const el = sel === '#wallCard' ? document.querySelector(sel) : find(sel === 'brain' ? 'cerebro' : sel === 'trace' ? 'traza' : 'telemetr');
                    if (!el) return; const st = document.getElementById('stage').getBoundingClientRect();
                    window.scrollTo(0, el.getBoundingClientRect().top + scrollY - (st.top < 5 || getComputedStyle(document.querySelector('.stagewrap')).position === 'sticky' ? st.bottom + 64 : 12)) })""", sel)
                await pg.wait_for_timeout(2500)
                await pg.screenshot(path='/home/claude/trailer/ui/v_%s.png' % name, timeout=120000)
            await b.close()
    finally: srv.kill()
asyncio.run(main())
