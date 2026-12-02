#!/usr/bin/env python3
"""Mete las fachadas procedurales (fx_block.js) en app.js y engancha buildWorld: estilo por edificio, atributos por vértice,
relieve 3D (balcones, alféizares, toldos) alineado con las ventanas del sombreador y uniformes del sol por fotograma."""
import re, sys
P = '/home/claude/src/app.js'
s = open(P, encoding='utf-8').read()
blk = open('/home/claude/tools/fxlab/fx_block.js', encoding='utf-8').read()
n0 = len(s)


def R(a, b, cnt=1):
    global s
    c = s.count(a)
    if c != cnt:
        sys.exit('ancla %d veces (esperaba %d): %r' % (c, cnt, a[:90]))
    s = s.replace(a, b)


# 1. el bloque, antes de buildRelief (si ya estaba, se sustituye)
if '/*FX-BEGIN*/' in s:
    i, j = s.index(' /*FX-BEGIN*/'), s.index('/*FX-END*/') + len('/*FX-END*/\n')
    s = s[:i] + blk.rstrip('\n') + '\n' + s[j:]
else:
    R(' function buildRelief(group, REL) {', blk.rstrip('\n') + '\n\n function buildRelief(group, REL) {')

# 2. sin fotos de fachada cuando hay fachadas procedurales (no se descargan)
R('].filter(p => TEX.cc && TEX.cc(p[0] + "_color")),', '].filter(p => !FXON && TEX.cc && TEX.cc(p[0] + "_color")),')
R('const PHOTO = ["Facade018A", "Facade020A", "Facade019A", "Facade006"].map(k => TEX.cc && TEX.cc(k + "_color") ? k : null);',
  'const PHOTO = ["Facade018A", "Facade020A", "Facade019A", "Facade006"].map(k => !FXON && TEX.cc && TEX.cc(k + "_color") ? k : null);')
R('''  const rnd = S.rng(tr.seed * 91 + 3),
   facTex = (kind, lit) =>''', '''  const rnd = S.rng(tr.seed * 91 + 3),
   /* fachadas procedurales en cuanto hay edificios (R3D.__noFx = true vuelve a las texturas de antes, para comparar) */
   FXON = !R.__noFx,
   facTex = (kind, lit) =>''')

# 3. estilo, color y datos de fachada por edificio
R('''   const urban = wdLu(cx, cy) === 9 || wdLu(cx, cy) === 10,
    photoF = T === W2[7] || T === W2[8] || T === W2[9] || T === W2[10] || W2.indexOf(T) >= 17,''', '''   /* fachada procedural: estilo según la región, el tipo de edificio, su altura y, si los hay, los datos reales de material y color */
   let fx = -1,
    fxF = 0,
    fxSd = 0,
    fxFh = 3.1,
    fxTop = 0;
   if (FXON) {
    fx = fxStyle(kd, h, bxe, desert);
    const pal = fxPal(fx, h);
    pal && !(bxe && bxe.fc && fx !== 5) && (col = C.set(pal[rnd() * pal.length | 0]).clone().multiplyScalar(fx === 6 || fx === 9 ? .62 : .7));
    fx === 5 && (col = new THREE.Color(.9, .92, .95));
    fxSd = rnd() * 65536 | 0;
    const hf = Math.max(2.6, h - .3),
     nfl = Math.max(1, Math.round(hf / 3.1));
    fxFh = fx === 9 ? Math.max(4.5, hf) : Math.min(3.8, Math.max(2.7, hf / nfl)), fxTop = h - .15;
    gfl = null
   }
   const urban = wdLu(cx, cy) === 9 || wdLu(cx, cy) === 10,
    photoF = fx < 0 && (T === W2[7] || T === W2[8] || T === W2[9] || T === W2[10] || W2.indexOf(T) >= 17),''')
R('''    awn: [C.set("#b8262c").clone(), C.set("#1f5a9c").clone(), C.set("#2e7d4f").clone(), C.set("#e0a92a").clone(), C.set("#d9d4c7").clone()]
   };
   let per = 0;''', '''    awn: [C.set("#b8262c").clone(), C.set("#1f5a9c").clone(), C.set("#2e7d4f").clone(), C.set("#e0a92a").clone(), C.set("#d9d4c7").clone()]
   };
   /* balconeras: las decide el mismo hash que el sombreador (vano, planta y semilla del edificio) */
   fx >= 0 && rB.bal && [0, 1, 2, 3, 7, 11].includes(fx) && (fxF |= 2 | (rB.balEvery === 2 ? 4 : 0) | (rB.balAll ? 8 : 0));
   let per = 0;''')

# 4. en cada paño: bajos comerciales como bandera del sombreador, sin franja de color ni textura vieja
R('''     if ((out1 === 10 || out2 === 10) && rnd() < .75) {
      const ru = rnd();
      quad(W2[6], a, c, y0, gmin + 3.6, white, ru, ru + L / 24, 0, 1), ys = gmin + 3.6
     }''', '''     if ((out1 === 10 || out2 === 10) && rnd() < .75) {
      const ru = rnd();
      fx >= 0 && fx !== 5 && fx !== 9 && fx !== 10 ? wShop = !0 : (quad(W2[6], a, c, y0, gmin + 3.6, white, ru, ru + L / 24, 0, 1), ys = gmin + 3.6)
     }''')
R('''    const top = pitched ? y1 : y1 + .9;
    let ys = y0;''', '''    const top = pitched ? y1 : y1 + .9;
    let ys = y0,
     wShop = !1;''')
R('''     quad(T, a, c, ys, top, col, per / ts, (per + L) / ts, (ys - gmin) / vs * kv, (top - gmin) / vs * kv)
    }''', '''     fx >= 0 ? fxq(a, c, ys, top, col, per, per + L, ys - gmin, top - gmin, [fx + 16 * (fxF | (wShop ? 1 : 0)), fxSd, fxFh, fxTop], [per, per + L]) : quad(T, a, c, ys, top, col, per / ts, (per + L) / ts, (ys - gmin) / vs * kv, (top - gmin) / vs * kv)
    }''')

# 5. relieve 3D de las fachadas procedurales (toldos por vano comercial, balcones, alféizares y aparatos de aire)
R('''       pitched ? .14 : .3, pitched ? .5 : .3, pitched ? rB.eave : rB.cor
      ]), ys > gmin + 3.3 && ys < gmin + 4 && rnd() < .65)''', '''       pitched ? .14 : .3, pitched ? .5 : .3, pitched ? rB.eave : rB.cor
      ]), fx >= 0) {
      const S2 = FX_STY[fx],
       bw = S2[0],
       ww0 = S2[1];
      if (wShop && rnd() < .7)
       for (let m = Math.ceil(per / bw);; m++) {
        const t = (m + .5) * bw - per;
        if (t + bw / 2 > L) break;
        t - bw / 2 >= 0 && rnd() < .55 && REL.awn.push([a[0] + ex * t + onx * .62, gmin + 2.62, a[1] + ez * t + onz * .62, ang, bw - .7, rB.awn[rnd() * rB.awn.length | 0]])
       }
      if (![4, 5, 9].includes(fx))
       for (let m = Math.ceil(per / bw - .5);; m++) {
        const cxw = (m + .5) * bw,
         t = cxw - per;
        if (t > L) break;
        if (cxw - per < ww0 / 2 + .45 || per + L - cxw < ww0 / 2 + .45) continue;
        for (let f = 0; f < 60; f++) {
         const door = (fxF & 2) > 0 && f >= 1 && m % ((fxF & 4) > 0 ? 2 : 1) === 0 && ((fxF & 8) > 0 || fxR(m, f, fxSd + 7) < .75),
          sl = door ? .03 : fx === 1 && f === 0 ? Math.max(S2[3], 1.05) : S2[3],
          wh = door ? Math.min(fxFh - .55, 2.25) : fx === 1 && f === 0 ? Math.min(S2[2], fxFh - 1.45) : S2[2],
          yf = gmin + f * fxFh;
         if (f * fxFh + sl + wh > fxTop + .01) break;
         if (f === 0 && wShop || yf + sl < ys + .12) continue;
         const px = a[0] + ex * t,
          pz = a[1] + ez * t;
         if (door) {
          REL.bal.push([px, yf + .04, pz, ang, ww0 + .6, rB.balC]);
          continue
         }
         rB.sill && fx !== 8 && REL.sill.push([px + onx * .06, yf + sl - .04, pz + onz * .06, ang, ww0 + .22]), rnd() < rB.ac && REL.ac.push([px + ex * (rnd() < .5 ? -.55 : .55) * Math.max(1, ww0 / 1.1) + onx * .17, yf + sl - .42, pz + ez * (rnd() < .5 ? -.55 : .55) + onz * .17, ang])
        }
       }
     } else if (ys > gmin + 3.3 && ys < gmin + 4 && rnd() < .65)''')
R('''     if (wi >= 0) {
      const [wc, ww, wh] = WIN[wi];''', '''     if (wi >= 0 && fx < 0) {
      const [wc, ww, wh] = WIN[wi];''')
R('''    if (latin && kd === 0 && L > 4 && mh < .1 && ys === y0) {''', '''    if (latin && kd === 0 && L > 4 && mh < .1 && ys === y0 && !wShop) {''')

# 6. el balde de las fachadas procedurales y su malla
R('''  const C = new THREE.Color,
   quad = (T, a, c, ya, yb, col, u0, u1, v0, v1, inward) => {''', '''  const C = new THREE.Color,
   FXB = {
    p: [],
    n: [],
    u: [],
    c: [],
    a: [],
    s: []
   },
   /* como quad, pero con la posición en metros (a lo largo del perímetro y en altura) y los datos del edificio para el sombreador */
   fxq = (a, c, ya, yb, col, u0, u1, v0, v1, A, Sg) => {
    const dx = c[0] - a[0],
     dy = c[1] - a[1],
     L = Math.hypot(dx, dy),
     nx = dy / L,
     ny = -dx / L;
    FXB.p.push(a[0], ya, a[1], c[0], ya, c[1], c[0], yb, c[1], a[0], ya, a[1], c[0], yb, c[1], a[0], yb, a[1]);
    for (let k = 0; k < 6; k++) FXB.n.push(nx, 0, ny), FXB.c.push(col.r, col.g, col.b), FXB.a.push(A[0], A[1], A[2], A[3]), FXB.s.push(Sg[0], Sg[1]);
    FXB.u.push(u0, v0, u1, v0, u1, v1, u0, v0, u1, v1, u0, v1)
   },
   quad = (T, a, c, ya, yb, col, u0, u1, v0, v1, inward) => {''')
R('''  if (W2.forEach((T, i) => {
    if (!T.p.length) return;''', '''  if (FXB.p.length) {
   const g = new THREE.BufferGeometry;
   g.setAttribute("position", new THREE.Float32BufferAttribute(FXB.p, 3)), g.setAttribute("normal", new THREE.Float32BufferAttribute(FXB.n, 3)), g.setAttribute("uv", new THREE.Float32BufferAttribute(FXB.u, 2)), g.setAttribute("color", new THREE.Float32BufferAttribute(FXB.c, 3)), g.setAttribute("aFxA", new THREE.Float32BufferAttribute(FXB.a, 4)), g.setAttribute("aFxS", new THREE.Float32BufferAttribute(FXB.s, 2));
   const m = new THREE.Mesh(g, fxMat(quality === "med"));
   m.castShadow = quality !== "med", m.receiveShadow = !0, m.userData.fx = 1, group.add(m), R.__fx = FXB.p.length / 18
  }
  if (W2.forEach((T, i) => {
    if (!T.p.length) return;''')

# 7. estilos por región y paletas (dentro de buildWorld, junto a MED/ASIA)
R('''  const SHC = ["#efece6", "#d9d2c4", "#c9c3b8", "#8a8f94", "#5e6a5e", "#7b5a43", "#e6e0d2", "#b7b1a5"];''', '''  const SHC = ["#efece6", "#d9d2c4", "#c9c3b8", "#8a8f94", "#5e6a5e", "#7b5a43", "#e6e0d2", "#b7b1a5"],
   /* estilo de fachada: 0 mediterráneo, 1 piedra clásica, 2 arcos, 3 moderno, 4 oficinas, 5 muro cortina, 6 ladrillo, 7 paneles,
      8 casa del norte, 9 nave, 10 desierto, 11 Asia (ver FX_STY) */
   KEYF = tr.key,
   F_NORTH = ["Spa", "Zandvoort", "Silverstone", "Spielberg"].includes(KEYF),
   F_AM = ["Austin", "Montreal", "Melbourne"].includes(KEYF),
   F_ASIA = ["Suzuka", "Shanghai"].includes(KEYF),
   fxStyle = (kd, h, bxe, desert) => {
    if (kd === 1) return 9;
    if (bxe && bxe.fm) {
     if (bxe.fm === 2) return h >= 9 ? 5 : 3;
     if (bxe.fm === 5) return 1;
     if (bxe.fm === 3) return h > 20 ? 4 : 7
    }
    const u = rnd();
    if (desert) return h > 40 ? u < .6 ? 5 : 4 : 10;
    if (h > 48) return u < .5 ? 5 : u < .75 ? 4 : 3;
    if (KEYF === "Monaco") return kd === 0 ? u < .5 ? 0 : u < .75 ? 2 : 1 : h > 30 ? u < .45 ? 3 : u < .7 ? 0 : u < .82 ? 1 : 4 : u < .42 ? 0 : u < .76 ? 1 : u < .86 ? 2 : 3;
    if (KEYF === "Monza") return kd === 0 ? u < .55 ? 2 : 0 : u < .3 ? 2 : u < .55 ? 0 : u < .75 ? 3 : u < .88 ? 7 : 4;
    if (KEYF === "Catalunya") return kd === 0 ? u < .6 ? 0 : 2 : u < .35 ? 0 : u < .65 ? 3 : u < .85 ? 7 : 4;
    if (KEYF === "Budapest") return kd === 0 ? u < .6 ? 8 : 0 : u < .35 ? 1 : u < .65 ? 7 : u < .85 ? 3 : 4;
    if (latin) return kd === 0 ? u < .65 ? 0 : 3 : u < .5 ? 3 : u < .8 ? 0 : 7;
    if (F_ASIA) return kd === 0 ? 8 : u < .55 ? 11 : u < .8 ? 4 : 7;
    if (F_NORTH) return kd === 0 ? u < .5 ? 6 : 8 : u < .35 ? 6 : u < .6 ? 7 : u < .82 ? 4 : 3;
    if (F_AM) return kd === 0 ? u < .55 ? 8 : 6 : u < .3 ? 3 : u < .55 ? 4 : u < .7 ? 6 : u < .85 ? 7 : 5;
    return kd === 0 ? u < .5 ? 8 : 0 : u < .35 ? 3 : u < .6 ? 7 : u < .8 ? 4 : 0
   },
   FXP = {
    med: ["#efe0c0", "#e9c99a", "#eab49c", "#f1dc9c", "#d99a76", "#f3f0e8", "#f2cdb0", "#ecc4bc", "#e3cfae", "#f0e6d0"],
    stone: ["#e6dcc8", "#dccfb6", "#efe6d6", "#d8c8a8", "#e9e1d2"],
    north: ["#f3efe7", "#e4e0d8", "#d9d6cf", "#efe9dc", "#cfc9bc", "#e8e4dc"],
    brick: ["#9b5038", "#8a432f", "#a85c40", "#7d3d2b", "#b46a4c", "#c9a36a", "#8e5a3e"],
    grey: ["#d8d4cc", "#c9c6c0", "#e2ddd2", "#b9b2a6", "#cfd5da", "#a9b0b7", "#e5e5e0"],
    metal: ["#c9ccd0", "#8a9bb0", "#e6e6e2", "#4f6b5a", "#d6cdb8", "#a3a9ae"],
    sand: ["#e8dcc4", "#efe6d3", "#dccbab", "#f3eee4", "#d8c3a0"],
    asia: ["#e9e7e2", "#d8dadc", "#cfd2d0", "#e6dfd2", "#bfc4c8"],
    latin: ["#e8c547", "#7fbf6a", "#e98a8a", "#6fa8dc", "#f2efe6", "#f0a35e", "#b58fd6", "#d9d2c0"]
   },
   fxPal = (fx, hh) => fx === 1 ? FXP.stone : fx === 6 ? FXP.brick : fx === 9 ? FXP.metal : fx === 10 ? FXP.sand : fx === 11 ? FXP.asia : fx === 4 || fx === 7 ? FXP.grey : fx === 5 ? null : latin && (fx === 0 || fx === 3) ? hh < 20 ? FXP.latin : FXP.stone : F_NORTH || F_AM || fx === 8 ? FXP.north : FXP.med;''')

# 8. uniformes por fotograma: dirección del sol, noche y luz de los interiores
R('''  if (sun.position.set(tx + sd[0], ty + sd[1], tz + sd[2]), sun.target.position.set(tx, ty, tz),''', '''  if (FXU && (FXU.uFxSun.value.set(sd[0], sd[1], sd[2]).normalize(), FXU.uFxNight.value = tod === "night" ? 1 : tod === "dusk" ? .45 : 0, FXU.uFxInt.value = tod === "night" ? .012 : tod === "dusk" ? .06 : .12), sun.position.set(tx + sd[0], ty + sd[1], tz + sd[2]), sun.target.position.set(tx, ty, tz),''')

open(P, 'w', encoding='utf-8').write(s)
print('app.js', n0, '->', len(s))
