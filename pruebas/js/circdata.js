// Datos por circuito para las páginas de circuitos: vuelta lanzada del simulador (reglamento 2014-2025) frente a la telemetría
// real de la pole, curva a curva (numeración oficial), trazado en planta, desnivel, anchos y rectas.
(() => {
  const w = __app.w, c = w.cars[0], e = { genome: c.genome, team: c.team, drv: c.drv, code: c.code }, out = [];
  __app.paused = true;
  window.REAL_TRACKS.forEach((def, i) => {
    const tr = Sim.makeTrackReal(Object.assign({ seed: 7000 + i }, def)), trace = [], t = Sim.qualifyOne(tr, e, { trace }), ref = def.ref || {};
    let k0 = 0; for (let q = 1; q < trace.length; q++) if (trace[q][0] < trace[q - 1][0] - tr.L / 2) { k0 = q; break }
    const lap = trace.slice(k0), N = tr.N, L = tr.L;
    const simMin = (s, win) => { let m = 1e9; for (const p of lap) { let d = Math.abs(p[0] - s); d = Math.min(d, L - d); d <= win && (m = Math.min(m, p[1])) } return m };
    const n = ref.f ? ref.f.length : 0, V = ref.v || [];
    const realMin = (s, win) => { let m = 1e9; for (let j = 0; j < n; j++) { let d = Math.abs(ref.f[j] * L - s); d = Math.min(d, L - d); d <= win && (m = Math.min(m, V[j])) } return m };
    // traza del simulador remuestreada a 300 puntos por distancia
    const M = 300, sim = new Array(M).fill(0), cnt = new Array(M).fill(0);
    for (const p of lap) { const b = Math.min(M - 1, Math.max(0, Math.floor(p[0] / L * M))); sim[b] += p[1]; cnt[b]++ }
    for (let b = 0; b < M; b++) sim[b] = cnt[b] ? sim[b] / cnt[b] : (b ? sim[b - 1] : 0);
    const real = new Array(M).fill(0); { let j = 0; for (let b = 0; b < M; b++) { const f = (b + .5) / M; while (j < n - 2 && ref.f[j + 1] < f) j++; const a = n > 1 ? Math.max(0, Math.min(1, (f - ref.f[j]) / Math.max(1e-6, ref.f[j + 1] - ref.f[j]))) : 0; real[b] = n > 1 ? V[j] + (V[j + 1] - V[j]) * a : 0 } }
    // planta: 360 puntos, y la curvatura para marcar curvas
    const P = 360, xy = []; for (let q = 0; q < P; q++) { const j = Math.round(q / P * N) % N; xy.push([+tr.x[j].toFixed(1), +tr.y[j].toFixed(1)]) }
    let zmin = 1e9, zmax = -1e9; if (tr.z) for (let j = 0; j < N; j++) { zmin = Math.min(zmin, tr.z[j]); zmax = Math.max(zmax, tr.z[j]) }
    let hmin = 1e9, hmax = 0; if (tr.hwv) for (let j = 0; j < N; j++) { hmin = Math.min(hmin, tr.hwv[j]); hmax = Math.max(hmax, tr.hwv[j]) }
    let stMax = 0; if (tr.stT) for (let j = 0; j < N; j++) stMax = Math.max(stMax, tr.stT[j]);
    const Z = tr.bz || []; let hard = null; for (const z of Z) if (!hard || z.vIn - z.vMin > hard.vIn - hard.vMin) hard = z;
    const G = ref.g || [], gearMin = (s, win) => { let m = 99; for (let j = 0; j < n; j++) { let d = Math.abs(ref.f[j] * L - s); d = Math.min(d, L - d); d <= win && G[j] > 0 && (m = Math.min(m, G[j])) } return m };
    const corners = (def.corners || []).map(([num, f]) => { const s = f * L, r = realMin(s, 70), m = simMin(s, 70), gg = gearMin(s, 70); return { n: num, s: Math.round(s), real: r < 1e8 ? Math.round(r) : null, sim: m < 1e8 ? Math.round(m) : null, gear: gg < 99 ? gg : null, x: +tr.x[Math.round(f * N) % N].toFixed(1), y: +tr.y[Math.round(f * N) % N].toFixed(1) } });
    out.push({ key: def.key, name: def.name, place: def.place, L: +L.toFixed(1), Lreal: def.L, t: isFinite(t) ? +t.toFixed(3) : null, pole: def.pole || null, vmaxSim: +Math.max(...lap.map(p => p[1])).toFixed(1), vmaxReal: n ? Math.max(...V) : null,
      dz: zmax > zmin ? +(zmax - zmin).toFixed(1) : null, wMin: hmin < 1e8 ? +(2 * hmin).toFixed(1) : null, wMax: hmax ? +(2 * hmax).toFixed(1) : null, stMax: Math.round(stMax), nBrake: Z.length,
      hard: hard ? { vIn: Math.round(hard.vIn * 3.6), vMin: Math.round(hard.vMin * 3.6), s: Math.round(hard.i0 * tr.ds) } : null, drs: def.drs || [], corners, xy, sim: sim.map(v => Math.round(v)), real: real.map(v => Math.round(v)),
      raw: { f: (ref.f || []).map(v => +v.toFixed(5)), v: (ref.v || []).map(v => Math.round(v)), thr: (ref.thr || []).map(v => Math.round(v)), brk: (ref.brk || []).map(v => v ? 1 : 0), g: ref.g || [] }, rho: def.rho || null, wet: def.wet || 0,
      airT: def.airT, trackT: def.trackT, bank: tr.bank ? +(Math.max(...Array.from(tr.bank, b => Math.abs(b))) * 57.3).toFixed(0) : 0, street: !!tr.street });
  });
  Sim.useTrack(w.track);
  return out;
})()
