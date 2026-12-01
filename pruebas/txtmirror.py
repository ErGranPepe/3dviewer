#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rótulos en espejo: recorre todas las piezas con texto de un circuito y dice cuáles se leen al revés EN PANTALLA vista
desde la pista.

  python3 txtmirror.py "0,12" [salida.json]      (índices del desplegable de circuitos)

Cómo: antes de que cargue el juego se interceptan fillText/strokeText/drawImage de los lienzos 2D para saber qué lienzos
llevan texto y si ese texto quedó guardado invertido (canvasTex invierte todas sus texturas a propósito). Con el mundo
cargado se recorre la escena: para cada triángulo de cada malla con una de esas texturas se busca el punto de la pista más
cercano (el espectador), se mira qué cara ve (delantera o trasera) y con qué orientación quedan los ejes u, v de la textura
en su pantalla. El lienzo 3D se enseña con transform: scaleX(-1), así que en pantalla el rótulo se lee bien si en el
lienzo en bruto sale invertido."""
import asyncio
import json
import sys

from playwright.async_api import async_playwright

A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
PORT = 8797

INIT = r"""
(() => {
  const P = CanvasRenderingContext2D.prototype, det = g => { const m = g.getTransform(); return m.a * m.d - m.b * m.c };
  for (const fn of ['fillText', 'strokeText']) {
    const o = P[fn];
    P[fn] = function (t, ...a) {
      const c = this.canvas; if (c && String(t).trim().length > 0) {
        c.__txt = 1; (det(this) < 0 ? (c.__mirN = (c.__mirN || 0) + 1) : (c.__norN = (c.__norN || 0) + 1));
        if (!c.__s) c.__s = String(t).slice(0, 24) } return o.call(this, t, ...a) } }
  const di = P.drawImage;
  P.drawImage = function (src, ...a) {
    const c = this.canvas;
    if (src && src.__txt && c) {
      c.__txt = 1; c.__s = c.__s || src.__s;
      const flip = det(this) < 0;
      c.__mirN = (c.__mirN || 0) + (flip ? (src.__norN || 0) : (src.__mirN || 0));
      c.__norN = (c.__norN || 0) + (flip ? (src.__mirN || 0) : (src.__norN || 0)) }
    return di.call(this, src, ...a) };
})();
"""

SCAN = r"""
(() => {
  const T = window.THREE, sc = R3D.__scene(), w = __app.w, tr = w.track;
  // centro de la pista en coordenadas de la escena: pt(i, 0, 0) = [x, z, y]
  const N = tr.N, step = Math.max(1, Math.round(6 / tr.ds)), CX = [], CY = [], CZ = [], CI = [];
  for (let i = 0; i < N; i += step) CX.push(tr.x[i]), CY.push((tr.z ? tr.z[i] : 0) + 1.3), CZ.push(tr.y[i]), CI.push(i);
  const near = (x, z) => { let b = 0, bd = 1e18; for (let k = 0; k < CX.length; k++) { const dx = CX[k] - x, dz = CZ[k] - z, d = dx * dx + dz * dz; if (d < bd) bd = d, b = k } return [b, Math.sqrt(bd)] };
  const out = {}, up = new T.Vector3(0, 1, 0), mw = new T.Matrix4(), p = [new T.Vector3(), new T.Vector3(), new T.Vector3()],
    e1 = new T.Vector3(), e2 = new T.Vector3(), Tu = new T.Vector3(), Bv = new T.Vector3(), Nf = new T.Vector3(), ctr = new T.Vector3(),
    f = new T.Vector3(), r = new T.Vector3(), u2 = new T.Vector3(), V = new T.Vector3();
  let meshes = 0, tris = 0;
  sc.updateMatrixWorld(true);
  sc.traverse(o => {
    if (!o.isMesh || !o.geometry || !o.geometry.attributes.uv || !o.visible) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    const mat = mats.find(m => m && m.map && m.map.image && m.map.image.__txt);
    if (!mat) return;
    let vis = true; for (let q = o; q; q = q.parent) if (q.visible === false) vis = false;
    if (!vis) return;
    const img = mat.map.image, stored = (img.__mirN || 0) > (img.__norN || 0) ? 1 : -1;   // 1 = texto guardado invertido
    const rep = mat.map.repeat ? Math.sign(mat.map.repeat.x || 1) * Math.sign(mat.map.repeat.y || 1) : 1;
    const g = o.geometry, pos = g.attributes.position, uv = g.attributes.uv, idx = g.index;
    const nT = idx ? idx.count / 3 : pos.count / 3, stride = Math.max(1, Math.floor(nT / 40));
    const det = o.matrixWorld.determinant() < 0 ? -1 : 1;
    const inst = o.isInstancedMesh ? Math.min(o.count, 30) : 1;
    meshes++;
    for (let k = 0; k < inst; k++) {
      if (o.isInstancedMesh) { o.getMatrixAt(k, mw); mw.premultiply(o.matrixWorld) } else mw.copy(o.matrixWorld);
      const dI = mw.determinant() < 0 ? -1 : 1;
      for (let t = 0; t < nT; t += stride) {
        const ia = idx ? [idx.getX(3 * t), idx.getX(3 * t + 1), idx.getX(3 * t + 2)] : [3 * t, 3 * t + 1, 3 * t + 2];
        for (let j = 0; j < 3; j++) p[j].fromBufferAttribute(pos, ia[j]).applyMatrix4(mw);
        const u0 = uv.getX(ia[0]), v0 = uv.getY(ia[0]), du1 = uv.getX(ia[1]) - u0, dv1 = uv.getY(ia[1]) - v0, du2 = uv.getX(ia[2]) - u0, dv2 = uv.getY(ia[2]) - v0;
        const den = du1 * dv2 - du2 * dv1; if (Math.abs(den) < 1e-9) continue;
        e1.subVectors(p[1], p[0]), e2.subVectors(p[2], p[0]);
        Tu.copy(e1).multiplyScalar(dv2).addScaledVector(e2, -dv1).multiplyScalar(1 / den);
        Bv.copy(e2).multiplyScalar(du1).addScaledVector(e1, -du2).multiplyScalar(1 / den);
        Nf.crossVectors(e1, e2).multiplyScalar(dI); if (Nf.lengthSq() < 1e-12) continue; Nf.normalize();
        ctr.copy(p[0]).add(p[1]).add(p[2]).multiplyScalar(1 / 3);
        const [kc, dist] = near(ctr.x, ctr.z); if (dist > 160) continue;
        V.set(CX[kc], CY[kc], CZ[kc]);
        f.subVectors(ctr, V); if (f.lengthSq() < 1) continue; f.normalize();
        const front = Nf.dot(f) < 0;                       // la normal apunta hacia el espectador
        const side = mat.side === T.DoubleSide ? 2 : mat.side === T.BackSide ? 1 : 0;
        if ((front && side === 1) || (!front && side === 0)) continue;   // esa cara no se dibuja
        r.crossVectors(f, up); if (r.lengthSq() < 1e-6) continue; r.normalize();
        u2.crossVectors(r, f).normalize();
        const det2 = (Tu.dot(r) * Bv.dot(u2) - Tu.dot(u2) * Bv.dot(r)) * rep;  // > 0: en bruto se ve tal cual está guardada
        if (Math.abs(det2) < 1e-9) continue;
        // en bruto el rótulo sale invertido si (se ve tal cual y está guardado invertido) o (se ve reflejada y está guardado bien)
        const rawMir = (det2 > 0 ? 1 : -1) * stored > 0;
        const okScreen = rawMir;                           // el CSS lo vuelve a invertir
        const key = (img.__s || '?') + ' | ' + img.width + 'x' + img.height + ' | ' + (o.name || o.parent && o.parent.name || '') + ' | ' + (side === 2 ? 'doble' : side === 1 ? 'trasera' : 'delantera');
        const e = out[key] || (out[key] = { ok: 0, mal: 0, cara: {}, lados: {}, s: [] });
        okScreen ? e.ok++ : e.mal++; e.cara[front ? 'delantera' : 'trasera'] = (e.cara[front ? 'delantera' : 'trasera'] || 0) + 1;
        // lado de la pista (lat > 0 = izquierda en la realidad, que en la escena es +n)
        const i = CI[kc], h = tr.hd[i], lat = -(ctr.x - CX[kc]) * Math.sin(h) + (ctr.z - CZ[kc]) * Math.cos(h);
        const ls = lat > 0 ? 'izq' : 'der'; e.lados[ls] = (e.lados[ls] || 0) + (okScreen ? 0 : 1);
        if (!okScreen && e.s.length < 4) e.s.push(Math.round(i * tr.ds));
        tris++
      }
    }
  });
  return { pista: tr.key, mallas: meshes, triangulos: tris, piezas: out }
})()
"""


async def main():
    idxs = [int(x) for x in sys.argv[1].split(',')]
    outp = sys.argv[2] if len(sys.argv) > 2 else None
    import subprocess, time
    srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT)], cwd='/home/claude/pages', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(.8)
    res = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=A)
            for ti in idxs:
                pg = await b.new_page(viewport={'width': 800, 'height': 450})
                pg.set_default_timeout(600000)
                await pg.add_init_script("try{localStorage.setItem('pn3-q',JSON.stringify('high'));localStorage.setItem('pn3-view',JSON.stringify('3d'))}catch(e){}")
                await pg.add_init_script(INIT)
                await pg.goto('http://localhost:%d/index.html' % PORT, wait_until='domcontentloaded')
                await pg.wait_for_selector('#rTrack', state='visible', timeout=300000)
                await pg.wait_for_timeout(1500)
                await pg.select_option('#rTrack', index=ti)
                await pg.evaluate("document.getElementById('rGo').click()")
                for k in range(600):
                    await pg.wait_for_timeout(1000)
                    if await pg.evaluate('!!(window.__app&&__app.w&&__app.phase==="run"&&window.R3D&&R3D.__scene&&R3D.__scene())'): break
                await pg.wait_for_timeout(4000)                   # modelos y decorado que cargan después
                r = await pg.evaluate(SCAN)
                mal = {k: v for k, v in r['piezas'].items() if v['mal'] > v['ok']}
                print('%-11s mallas con texto %d, triángulos %d, piezas %d, en espejo %d' % (r['pista'], r['mallas'], r['triangulos'], len(r['piezas']), len(mal)), flush=True)
                for k, v in sorted(r['piezas'].items(), key=lambda kv: -kv[1]['mal']):
                    print('   %s %-70s ok %4d  mal %4d  cara %s  lados-mal %s  s %s' % ('MAL' if v['mal'] > v['ok'] else 'ok ', k[:70], v['ok'], v['mal'], v['cara'], v['lados'], v['s']), flush=True)
                res.append(r)
                await pg.close()
            await b.close()
    finally:
        srv.kill()
    if outp: json.dump(res, open(outp, 'w'), ensure_ascii=False)

asyncio.run(main())
