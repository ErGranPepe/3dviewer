#!/usr/bin/env python3
"""Segunda tanda: refresca el bloque FX en app.js y añade azoteas (material procedural, albardilla del peto, jardineras y placas)."""
import sys
P = '/home/claude/src/app.js'
s = open(P, encoding='utf-8').read()
blk = open('/home/claude/tools/fxlab/fx_block.js', encoding='utf-8').read()


def R(a, b, cnt=1):
    global s
    c = s.count(a)
    if c != cnt:
        sys.exit('ancla %d veces (esperaba %d): %r' % (c, cnt, a[:90]))
    s = s.replace(a, b)


i, j = s.index(' /*FX-BEGIN*/'), s.index('/*FX-END*/') + len('/*FX-END*/\n')
s = s[:i] + blk.rstrip('\n') + '\n' + s[j:]

if 'FLATM = {' not in s:
    R('''   FLAT = ["#8d8f91", "#9a9c9e", "#7f8285", "#a4a29c"],''', '''   FLAT = ["#8d8f91", "#9a9c9e", "#7f8285", "#a4a29c"],
   /* cubiertas planas por región: grava, tela clara, betún, terraza de baldosa (mediterráneo) y aljibe verde (norte) */
   FLATM = {
    med: ["#b8694a", "#c47d5a", "#a85c40", "#cfcac0", "#d8d6cf", "#a39a88", "#bdb6a6", "#8d8f91"],
    north: ["#8d8f91", "#7f8285", "#4a4b4d", "#a39a88", "#6d7f4a", "#cfcfcb", "#5e6a48"],
    desert: ["#d8c8a8", "#cdbd9c", "#e2d6bf", "#bfb4a0", "#cfcac0"],
    other: ["#8d8f91", "#9a9c9e", "#cfcfcb", "#d8d8d4", "#4a4b4d", "#a39a88", "#7f8285"]
   },''')
    R('''    const rc = C.set(FLAT[rnd() * FLAT.length | 0]).clone(),''', '''    const FL = !FXON ? FLAT : desert ? FLATM.desert : MED || latin ? FLATM.med : NORTH || F_NORTH ? FLATM.north : FLATM.other,
     rc = C.set(FL[rnd() * FL.length | 0]).clone(),''')
    R('''    for (let q = 0; q < n; q++) quad(T, inn[q], inn[(q + 1) % n], y1, y1 + .9, col.clone().multiplyScalar(.8), 0, .01, 0, .01, !0);''',
      '''    for (let q = 0; q < n; q++) quad(T, inn[q], inn[(q + 1) % n], y1, y1 + .9, col.clone().multiplyScalar(.8), 0, .01, 0, .01, !0);
    if (FXON) {
     /* albardilla: la tapa del peto (antes se veía el canto de papel desde el helicóptero) */
     const cp = col.clone().multiplyScalar(1.12).lerp(new THREE.Color(.6, .58, .54), .5),
      yc = y1 + .9;
     for (let q = 0; q < n; q++) {
      const a = P[q],
       c = P[(q + 1) % n],
       a2 = inn[q],
       c2 = inn[(q + 1) % n];
      RF.p.push(a[0], yc, a[1], c2[0], yc, c2[1], c[0], yc, c[1], a[0], yc, a[1], a2[0], yc, a2[1], c2[0], yc, c2[1]);
      for (let k = 0; k < 6; k++) RF.n.push(0, 1, 0), RF.c.push(cp.r, cp.g, cp.b)
     }
     /* terrazas con jardineras (mediterráneo) y filas de placas solares (donde hay sol) */
     if (relOn && area > 90 && (MED || latin) && rnd() < .45) {
      const k2 = 2 + Math.floor(rnd() * Math.min(7, area / 60));
      for (let k = 0; k < k2; k++) {
       const q = rnd() * n | 0,
        a = inn[q],
        c = inn[(q + 1) % n],
        t = .1 + rnd() * .8;
       REL.plant.push([a[0] + (c[0] - a[0]) * t + (cx - a[0]) * .06, y1, a[1] + (c[1] - a[1]) * t + (cy - a[1]) * .06, Math.atan2(c[0] - a[0], c[1] - a[1]), .6 + rnd() * .9])
      }
     }
     if (relOn && area > 220 && (desert || MED || latin || F_AM) && rnd() < .3) {
      const sq = Math.sqrt(area) * .32,
       rows = Math.max(1, Math.min(5, Math.floor(sq / 2.2)));
      for (let r = 0; r < rows; r++)
       for (let k = 0; k < Math.min(8, Math.floor(sq * 2 / 1.1)); k++) REL.sol.push([cx - sq + k * 1.1, y1 + .55, cy - sq * .5 + r * 2.4, 0, .5])
     }
    }''')
    R('''   let rm = roofM;''', '''   let rm = FXON ? fxRoofMat() : roofM;''')
    R('''    dish: [],
    sol: [],''', '''    dish: [],
    sol: [],
    plant: [],''')
    # jardineras en buildRelief
    R('''  TEX.solar || (TEX.solar = canvasTex(64, 128, (g, w, h) => {''', '''  if (REL.plant && REL.plant.length) {
   /* jardineras con arbustos en las terrazas */
   const bx = new THREE.BoxGeometry(1, .45, .55);
   bx.translate(0, .225, 0), inst(bx, new THREE.MeshStandardMaterial({
    color: "#b8694a",
    roughness: .9
   }), REL.plant, r => setT(r, r[4], 1, 1), !1);
   const bu = new THREE.IcosahedronGeometry(.5, 1);
   bu.scale(1, .8, .7), bu.translate(0, .75, 0);
   const im = inst(bu, new THREE.MeshStandardMaterial({
    color: "#ffffff",
    roughness: .95
   }), REL.plant, r => setT(r, r[4], .9 + r[4] * .3, 1), !0);
   if (im) {
    const C2 = new THREE.Color;
    REL.plant.forEach((r, k) => im.setColorAt(k, C2.set(["#3f5f2e", "#4d6b35", "#2f4a26", "#5a7a3a", "#6b5a8a"][k * 7 % 5])))
   }
  }
  TEX.solar || (TEX.solar = canvasTex(64, 128, (g, w, h) => {''')
open(P, 'w', encoding='utf-8').write(s)
print('ok', len(s))
