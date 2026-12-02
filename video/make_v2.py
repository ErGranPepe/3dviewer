#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Monta el segundo vídeo («El adelantamiento que se devuelve») a partir de lo que dejó film_hunt.py:
scenes/hunt_1.mp4, scenes/hunt_2.mp4 y work/hunt.json.

  python3 make_v2.py [preview]

Toma 1: 3,6 s antes del primer adelantamiento y 1,4 s después. Toma 2: lo mismo con la devolución. Luego la explicación
sobre una toma de recurso, el título y la tarjeta final. Música original de synth.py con los cortes en los cambios de plano.
Salida: entrega/parrilla-neuronal-adelantamiento-devuelto.mp4 (1080×1920, 30 fps, volumen normalizado a −15 LUFS)."""
import json
import os
import subprocess
import sys

T = '/home/claude/trailer'
H = json.load(open(T + '/work/hunt.json'))
FPS = 30


def dur(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())


def trim(clip, tpass, before=3.6, after=1.4):
    """ss y duración de la toma alrededor del instante del adelantamiento (tiempo de carrera)"""
    rows = H[clip]
    t0 = rows[0][0]
    k = next(i for i, r in enumerate(rows) if r[0] >= tpass - 1e-6)          # fotograma del adelantamiento
    D = dur(T + '/scenes/hunt_%s.mp4' % clip[-1])
    ss = max(0.0, k / FPS - before)
    d = min(D - ss - .05, before + after)
    return round(ss, 2), round(d * 2) / 2                                       # duraciones a medio pulso (120 ppm)


ss1, d1 = trim('clip1', H['pase1'])
ss2, d2 = trim('clip2', H['pase2'])
print('toma 1: ss %.2f dur %.1f · toma 2: ss %.2f dur %.1f · devuelto %.1f s después' % (ss1, d1, ss2, d2, H['pase2'] - H['pase1']))
EXP, TIT, END = 3.5, 2.5, 4.5
edl = [
    {'id': 'v2a', 'src': 'scenes/hunt_1.mp4', 'ss': ss1, 'dur': d1, 'titles': 'v2a', 'opt': {'clip': 'clip1', 'ss': ss1}, 'pv': min(d1 - .4, 3.0)},
    {'id': 'v2b', 'src': 'scenes/hunt_2.mp4', 'ss': ss2, 'dur': d2, 'titles': 'v2b', 'opt': {'clip': 'clip2', 'ss': ss2}, 'pv': min(d2 - .4, 3.0)},
    {'id': 'v2c', 'src': 'scenes/spa_start.mp4', 'ss': 0.0, 'dur': EXP, 'titles': 'v2c', 'pv': 2.6} if dur(T + '/scenes/spa_start.mp4') >= EXP else
    {'id': 'v2c', 'dur': EXP, 'titles': 'v2c', 'pv': 2.6},
    {'id': 'titulo', 'src': 'scenes/mz_hero.mp4', 'ss': 0.2, 'dur': TIT, 'titles': 'titulo', 'pv': 2.0},
    {'id': 'end', 'dur': END, 'titles': 'end', 'pv': 4.0},
]
json.dump(edl, open(T + '/edl_v2.json', 'w'), ensure_ascii=False, indent=1)
c1 = d1; c2 = c1 + d2; c3 = c2 + EXP; c4 = c3 + TIT; total = c4 + END
cortes = {'dur': total, 'main': [0.5, c3], 'cuts': [c1, c2], 'subcuts': [], 'title': c3, 'end': c4, 'ping': c4 + .87, 'pop': c4 + 1.8, 'hook': [0.10]}
json.dump(cortes, open(T + '/work/cortes_v2.json', 'w'))
env = dict(os.environ, EDL='edl_v2.json', TITLES='titles_v2.html', TAG='v2', DATA=T + '/work/hunt.json')
if len(sys.argv) > 1 and sys.argv[1] == 'preview':
    subprocess.check_call(['python3', T + '/compose.py', 'preview'], env=env, cwd=T)
    sys.exit(0)
subprocess.check_call(['python3', T + '/synth.py', T + '/work/cortes_v2.json', T + '/work/musica_v2.wav'])
subprocess.check_call(['python3', T + '/compose.py', 'build'], env=env, cwd=T)
subprocess.check_call(['python3', T + '/compose.py', 'join'], env=env, cwd=T)
# volumen: dos pasadas de loudnorm a −15 LUFS, como el tráiler
m = subprocess.run(['ffmpeg', '-nostats', '-i', T + '/work/musica_v2.wav', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                   capture_output=True, text=True).stderr
j = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
ln = 'loudnorm=I=-15:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true' % (
    j['input_i'], j['input_tp'], j['input_lra'], j['input_thresh'], j['target_offset'])
os.makedirs(T + '/entrega', exist_ok=True)
out = T + '/entrega/parrilla-neuronal-adelantamiento-devuelto.mp4'
subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', T + '/work/video_v2.mp4', '-i', T + '/work/musica_v2.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                       '-af', ln, '-c:a', 'aac', '-b:a', '212k', '-ar', '48000', '-ac', '2', '-shortest', '-movflags', '+faststart', out + '.part.mp4'])
os.replace(out + '.part.mp4', out)
print('listo', out, '%.1f s' % dur(out))
