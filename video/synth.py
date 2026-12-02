"""Banda sonora original del tráiler, sintetizada (sin muestras ni música de terceros). 120 pulsos por minuto: un pulso
cada 0,5 s, así que todos los cortes del montaje caen a tiempo. uso: python3 synth.py cortes.json salida.wav
cortes.json: {"dur": 27.0, "main": [2.0, 20.0], "cuts": [5, 8, 11, 14, 17], "title": 20.0, "end": 22.5, "ping": 23.37, "pop": 24.3, "hook": [0.10, 1.0]}
"""
import json, sys, wave
import numpy as np

SR = 48000
C = json.load(open(sys.argv[1]))
T = float(C['dur']); N = int(SR * T)
rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)


def add(buf, t0, x, g=1.0):
    i = int(round(t0 * SR))
    if i >= N: return
    if i < 0: x = x[-i:]; i = 0
    m = min(len(x), N - i)
    buf[i:i + m] += g * x[:m]


def both(t0, x, g=1.0, pan=0.0):
    add(L, t0, x, g * (1 - max(0, pan))); add(R, t0, x, g * (1 + min(0, pan)))


def tt(d): return np.arange(int(SR * d)) / SR


def lpf(x, fc):                      # paso bajo rápido (FFT), fc fijo
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (f / fc) ** 4), len(x))


def hpf(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * (f / fc) ** 4 / (1 + (f / fc) ** 4), len(x))


def bpf(x, f0, q=2.0):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-9
    return np.fft.irfft(X / (1 + (q * (f / f0 - f0 / f)) ** 2), len(x))


def saw(f, d, det=0.0):
    t = tt(d); ph = (f * (1 + det)) * t
    return 2 * (ph - np.floor(ph + .5))


def kick(g=1.0):
    t = tt(.42); f = 44 + 120 * np.exp(-t / .028)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .16)
    x += .5 * hpf(rng.standard_normal(len(t)), 2500) * np.exp(-t / .004)
    return g * np.tanh(1.6 * x)


def hat(d=.05, g=1.0):
    t = tt(d * 4)
    return g * hpf(rng.standard_normal(len(t)), 7000) * np.exp(-t / d)


def clap(g=1.0):
    t = tt(.3); x = np.zeros(len(t))
    for o in (0, .011, .023):
        e = np.exp(-np.maximum(0, t - o) / .05) * (t >= o); x += rng.standard_normal(len(t)) * e
    return g * bpf(x, 1500, 1.2) * .5


def boom(d=1.6, g=1.0):
    t = tt(d); f = 38 + 60 * np.exp(-t / .09)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (d * .32))
    x += .7 * lpf(rng.standard_normal(len(t)), 240) * np.exp(-t / .22)
    return g * np.tanh(1.4 * x)


def whoosh(d=.9, up=True):
    t = tt(d); n = rng.standard_normal(len(t)); out = np.zeros(len(t))
    # barrido de filtro por tramos
    seg = 24; m = len(t) // seg
    for s in range(seg):
        a, b = s * m, (s + 1) * m if s < seg - 1 else len(t)
        p = (s + .5) / seg; p = p if up else 1 - p
        out[a:b] = bpf(np.pad(n[a:b], 256), 300 * (2 ** (p * 4.2)), 1.0)[256:256 + b - a]
    e = np.sin(np.pi * np.minimum(1, t / d)) ** 2 * (t / d if up else 1 - t / d) ** 1.5
    return out * e


def riser(d=2.0):
    t = tt(d); f = 180 * (2 ** (2.2 * (t / d) ** 2))
    x = .5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * (t / d) ** 2
    return x + 1.6 * whoosh(d, True)


def pluck(f, d=.22, g=1.0):
    t = tt(d * 3); x = saw(f, d * 3) + .6 * saw(f * 2, d * 3, .003)
    return g * lpf(x, 900 + f * 3) * np.exp(-t / d)


def bell(f, d=1.6, g=1.0):
    t = tt(d * 2.2)
    return g * (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t / (d * .3)) + .15 * np.sin(2 * np.pi * f * 3.02 * t) * np.exp(-t / (d * .15))) * np.exp(-t / d)


A1, C2, F1, G1, E1 = 55.0, 65.41, 43.65, 49.0, 41.2
BEAT = .5
t = np.arange(N) / SR
m0, m1 = C['main']                  # tramo con base rítmica
title, end = C['title'], C['end']

# 1) zumbido grave de fondo, con una apertura lenta
dr = lpf(saw(A1, T) * .5 + saw(A1 * 1.5, T, .002) * .18 + saw(A1 / 2 * 1.002, T) * .4, 150)
env = np.clip(t / .4, 0, 1) * np.clip((T - t) / 1.2, 0, 1)
env *= .55 + .45 * np.clip((t - m0 + .2) / .2, 0, 1) * np.clip((title - t) / .1 + 1, .55, 1)
L += .30 * dr * env; R += .30 * np.roll(dr, 180) * env

# 2) gancho: un golpe grave por cada frase y una subida hacia el primer corte
for h in C['hook']: both(h, boom(1.7), .95)
both(m0 - 1.0, riser(1.0), .28)

# 3) base: bombo a negras, palmada en 2 y 4, platos al contratiempo, bajo y arpegio. Acordes: La m | Fa | Do | Sol (2 s cada uno)
prog = [(A1, [220.0, 261.63, 329.63, 440.0]), (F1, [174.61, 220.0, 261.63, 349.23]), (C2, [196.0, 261.63, 329.63, 392.0]), (G1, [196.0, 246.94, 293.66, 392.0])]
duck = np.ones(N)
nb = int(round((m1 - m0) / BEAT))
for b in range(nb):
    tb = m0 + b * BEAT
    last = tb >= m1 - 1.0 - 1e-6        # último compás: se vacía para dejar sitio al golpe del título
    both(tb, kick(), .95)
    i = int(tb * SR); k = np.arange(min(N - i, int(.26 * SR))) / SR
    duck[i:i + len(k)] = np.minimum(duck[i:i + len(k)], .25 + .75 * np.clip(k / .22, 0, 1) ** 1.5)
    if b % 2 == 1: both(tb, clap(), .55)
    both(tb + BEAT / 2, hat(.035), .22, pan=.25)
    if not last:
        both(tb + BEAT / 4, hat(.018), .10, pan=-.3); both(tb + 3 * BEAT / 4, hat(.018), .10, pan=-.3)
bass = np.zeros(N); arp = np.zeros(N); pad = np.zeros(N)
for b in range(nb * 2):                  # corcheas
    tb = m0 + b * BEAT / 2; root, ch = prog[int((tb - m0) // 2.0) % 4]
    f = root * (2 if b % 4 == 3 else 1)
    x = lpf(saw(f, .24) + .5 * saw(f * 1.004, .24), 320) * np.exp(-tt(.24) / .16)
    add(bass, tb, x, .9)
for b in range(nb * 4):                  # semicorcheas
    tb = m0 + b * BEAT / 4; root, ch = prog[int((tb - m0) // 2.0) % 4]
    seq = [0, 2, 1, 3, 2, 1, 3, 2]
    add(arp, tb, pluck(ch[seq[b % 8]] * (2 if (b // 8) % 2 else 1), .11), .20 * (1 if b % 2 == 0 else .7))
for c in range(int(np.ceil((m1 - m0) / 2.0))):
    tb = m0 + c * 2.0; root, ch = prog[c % 4]; d = min(2.0, m1 - tb) + .25
    x = sum(saw(f, d, det) for f in ch for det in (-.004, .004))
    e = np.clip(tt(d) / .35, 0, 1) * np.clip((d - tt(d)) / .3, 0, 1)
    add(pad, tb, lpf(x, 1100) * e, .035)
# el arpegio entra a mitad del primer tercio para que la música crezca
grow = np.clip((t - m0) / 6.0, .35, 1)
L += (bass * .55 + arp * grow + pad) * duck; R += (bass * .55 + np.roll(arp, 290) * grow + np.roll(pad, 130)) * duck

# 4) cada corte de plano: soplido de paso y golpe corto
for c in C['cuts']:
    w = whoosh(.6, True); both(c - .6, w, .30, pan=-.5); both(c, whoosh(.5, False), .22, pan=.5); both(c, boom(.7), .38)
both(m0, boom(1.2), .7)
for c in C.get('subcuts', []):
    both(c - .3, whoosh(.3, True), .16, pan=.4); both(c, boom(.35), .2)

# 5) título: subida y golpe grande; después solo queda un acorde que se apaga
both(title - 1.5, riser(1.5), .34)
both(title, boom(2.4), 1.0)
d = end - title + 1.5
ch = [110.0, 220.0, 261.63, 329.63, 440.0]
x = sum(saw(f, d, det) for f in ch for det in (-.003, .003)); e = np.clip(tt(d) / .05, 0, 1) * np.exp(-tt(d) / 1.3)
both(title, lpf(x, 1400) * e, .05)

# 6) tarjeta final: campana cuando cae el punto naranja, toque cuando aparece el botón, acorde final
both(end, boom(1.4), .5)
both(C['ping'], bell(880.0, 1.1), .16); both(C['ping'] + .01, bell(1318.5, .8), .07, pan=.4)
tp = tt(.14); both(C['pop'], np.sin(2 * np.pi * np.cumsum(520 + 700 * tp / .14) / SR) * np.exp(-tp / .05), .14)
d = T - end
x = sum(saw(f, d, det) for f in [110.0, 164.81, 220.0, 329.63] for det in (-.003, .003)); e = np.clip(tt(d) / .6, 0, 1) * np.clip((d - tt(d)) / 1.5, 0, 1)
both(end, lpf(x, 900) * e, .03)

# mezcla: limitador suave y fundido final
mix = np.stack([L, R], 1)
mix = np.tanh(mix * 1.15) / np.tanh(1.15)
mix *= np.clip((T - t) / .5, 0, 1)[:, None]
mix = mix / max(1e-9, np.abs(mix).max()) * .89
w = wave.open(sys.argv[2], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((mix * 32767).astype('<i2').tobytes()); w.close()
print('ok', sys.argv[2], round(T, 2), 's pico', round(float(np.abs(mix).max()), 3), 'rms', round(float(np.sqrt((mix ** 2).mean())), 3))
