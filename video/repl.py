#!/usr/bin/env python3
"""Juego cargado una vez y a la espera de órdenes (para no esperar 3 minutos de carga en cada prueba).
  python3 repl.py serve TRACK [quality] [root]      (en segundo plano)
  python3 repl.py js "expresión"                    → imprime el resultado (JSON)
  python3 repl.py shot nombre '{"f":.1,"h":2.5,...}' → foto en studio/<nombre>.jpg (mismo formato de vistas que studio.py)
  python3 repl.py reload                            → vuelve a cargar la página y el circuito (tras ./deploy.sh)
  python3 repl.py quit"""
import asyncio, base64, json, os, subprocess, sys, time
# varias sesiones a la vez (p. ej. la versión de ayer y la actual): REPL=nombre → carpeta de órdenes propia
D = '/home/claude/trailer/repl' + ('_' + os.environ['REPL'] if os.environ.get('REPL') else '')
OUT = '/home/claude/trailer/studio'
os.makedirs(D, exist_ok=True); os.makedirs(OUT, exist_ok=True)


def client(cmd, arg=None, arg2=None, timeout=900):
    rid = '%d_%d' % (time.time() * 1000, os.getpid())
    req = {'id': rid, 'cmd': cmd, 'arg': arg, 'arg2': arg2}
    open(D + '/req_%s.tmp' % rid, 'w').write(json.dumps(req))
    os.replace(D + '/req_%s.tmp' % rid, D + '/req_%s.json' % rid)
    t0 = time.time()
    while time.time() - t0 < timeout:
        p = D + '/res_%s.json' % rid
        if os.path.exists(p):
            r = json.load(open(p)); os.remove(p)
            print(r.get('out') if isinstance(r.get('out'), str) else json.dumps(r.get('out'), ensure_ascii=False)[:20000])
            for e in r.get('errs', [])[:8]: print('ERR', e[:600])
            return
        time.sleep(.2)
    print('sin respuesta')


async def serve(track, quality, root):
    from playwright.async_api import async_playwright
    SRC = open('/home/claude/trailer/film.py', encoding='utf-8').read()
    INIT = SRC.split('INIT = r"""')[1].split('"""')[0]
    CSS = SRC.split('CSS = """')[1].split('"""')[0]
    A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
    port = os.environ.get('PORT', '8787' if not os.environ.get('REPL') else str(8780 + sum(map(ord, os.environ['REPL'])) % 6))
    srv = subprocess.Popen(['python3', '-m', 'http.server', port], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(.8)
    errs = []
    TRK = [int(track)]
    VW = [1280, 720]
    async with async_playwright() as p:
        b = await p.chromium.launch(args=A)
        pg = None

        async def load():
            nonlocal pg
            if pg: await pg.close()
            pg = await b.new_page(viewport={'width': VW[0], 'height': VW[1]}, device_scale_factor=1)
            pg.set_default_timeout(600000)
            pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:400]))
            pg.on('console', lambda m: m.type in ('error', 'warning') and 'GPU stall' not in m.text and 'willReadFrequently' not in m.text and errs.append(m.type + ' ' + m.text[:600]))
            await pg.add_init_script("try{localStorage.setItem('pn3-q',JSON.stringify('%s'));localStorage.setItem('pn3-view',JSON.stringify('3d'))}catch(e){}" % quality)
            await pg.add_init_script(INIT)
            await pg.goto('http://localhost:%s/index.html?t=%d' % (port, time.time()), wait_until='domcontentloaded')
            await pg.wait_for_selector('#rTrack', state='visible', timeout=300000)
            await pg.wait_for_timeout(1500)
            await pg.select_option('#rTrack', index=int(TRK[0]))
            await pg.evaluate("document.getElementById('rGo').click()")
            for k in range(600):
                await pg.wait_for_timeout(1000)
                if await pg.evaluate('!!(window.__app&&__app.w&&__app.phase==="run")'): break
            await pg.evaluate("document.getElementById('titlecard')&&(document.getElementById('titlecard').hidden=true)")
            await pg.add_style_tag(content=CSS)
            await pg.evaluate("window.dispatchEvent(new Event('resize'))")
            await pg.wait_for_timeout(1200)
            await pg.evaluate("R3D.__px(1)")
            await pg.evaluate("__vt.start()")
            for k in range(3): await pg.evaluate("__vt.frame(1000/30)")
            await pg.evaluate("(n => { const w = __app.w; for (let k = 0; k < n; k++) Sim.raceStep(w) })(60)")
        t0 = time.time(); await load(); print('cargado', round(time.time() - t0), 's', flush=True)
        open(D + '/ready', 'w').write(str(time.time()))
        while True:
            reqs = sorted(f for f in os.listdir(D) if f.startswith('req_') and f.endswith('.json'))
            if not reqs:
                await asyncio.sleep(.25); continue
            f = reqs[0]; r = json.load(open(D + '/' + f)); os.remove(D + '/' + f)
            e0 = len(errs); out = None
            try:
                if r['cmd'] == 'quit':
                    open(D + '/res_%s.json' % r['id'], 'w').write(json.dumps({'out': 'adiós'})); break
                elif r['cmd'] == 'reload':
                    t0 = time.time(); await load(); out = 'recargado en %d s' % (time.time() - t0)
                elif r['cmd'] == 'load':
                    # otro circuito: página nueva (cambiar de circuito en la misma página va acumulando memoria)
                    TRK[0] = int(r['arg']); t0 = time.time(); await load(); out = 'circuito %d cargado en %d s' % (TRK[0], time.time() - t0)
                elif r['cmd'] == 'size':
                    VW[0], VW[1] = int(r['arg']), int(r['arg2'])
                    await pg.set_viewport_size({'width': VW[0], 'height': VW[1]})
                    await pg.evaluate("window.dispatchEvent(new Event('resize'))")
                    await pg.wait_for_timeout(600)
                    await pg.evaluate("R3D.__px(1)")
                    for k in range(2): await pg.evaluate("__vt.frame(1000/30)")
                    out = await pg.evaluate("[document.getElementById('cv3').width, document.getElementById('cv3').height]")
                elif r['cmd'] == 'js':
                    out = await pg.evaluate(r['arg'])
                elif r['cmd'] == 'shot':
                    v = json.loads(r['arg2'] or '{}')
                    if v.get('skip'): await pg.evaluate("(n => { const w = __app.w; for (let k = 0; k < n; k++) Sim.raceStep(w) })(%d)" % int(float(v['skip']) * 60))
                    if v.get('js'): out = await pg.evaluate(v['js'])
                    if 'f' in v:
                        await pg.evaluate("R3D.__camW(null)")
                        await pg.evaluate("""(v => { const tr = __app.w.track, N = tr.N, i = Math.round(v.f * N) % N, j = (i + Math.round((v.ahead || 40) / tr.ds) + N) % N;
                            R3D.__look(i, v.lat || 0, v.h || 1.1, j, v.lat2 || 0, v.h2 || 1.5, v.fov || 70) })""", v)
                    elif 'camW' in v:
                        await pg.evaluate("R3D.__look(null)")
                        await pg.evaluate("(a => R3D.__camW(a))", v['camW'])
                    elif not v.get('keep'):
                        await pg.evaluate("R3D.__look(null); R3D.__camW(null)")
                        await pg.evaluate("""(sh => { const w = __app.w; __app.director = false;
                            if (sh.car != null) { const c = typeof sh.car === 'string' ? w.cars.find(q => q.code === sh.car) : w.order[sh.car]; if (c) { __app.sel = c; window.__focus = c.code } }
                            if (sh.cam) R3D.setCam(sh.cam) })""", v)
                    for k in range(int(v.get('warm', 4))): await pg.evaluate("__vt.frame(1000/30)")
                    d = await pg.evaluate("(()=>{__vt.frame(1000/30);return __vt.grab(.92)})()")
                    fn = '%s/%s.jpg' % (OUT, r['arg'])
                    open(fn, 'wb').write(base64.b64decode(d.split(',', 1)[1]))
                    if v.get('ray'): out = {'out': out, 'ray': await pg.evaluate("(p => R3D.__ray(p))", v['ray'])}
                    out = {'foto': fn, 'label': await pg.evaluate("R3D.label ? R3D.label() : ''"), 'js': out}
            except Exception as ex:
                out = 'EXC ' + str(ex)[:800]
            open(D + '/res_%s.tmp' % r['id'], 'w').write(json.dumps({'out': out, 'errs': errs[e0:]}, ensure_ascii=False, default=str))
            os.replace(D + '/res_%s.tmp' % r['id'], D + '/res_%s.json' % r['id'])
        await b.close()
    srv.kill()

if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'serve':
        for f in os.listdir(D): os.remove(D + '/' + f)
        asyncio.run(serve(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'high', sys.argv[4] if len(sys.argv) > 4 else '/home/claude/pages'))
    else:
        client(c, sys.argv[2] if len(sys.argv) > 2 else None, sys.argv[3] if len(sys.argv) > 3 else None)
