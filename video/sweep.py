#!/usr/bin/env python3
"""Prueba varios encuadres de una misma foto y los pone en una hoja junto a la foto real.
  python3 sweep.py refs/Monaco/177.json "hrel=-20" "hrel=-30,f=-.003" ...   (sesión REPL=new)
Salida: studio/sweep_<id>.jpg (foto + una vista por variante, con su ajuste escrito encima)"""
import os, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
T = '/home/claude/trailer'
import json
spec = sys.argv[1]; rid = json.load(open(spec))['key'] + '_' + os.path.splitext(os.path.basename(spec))[0]
vs = sys.argv[2:] or ['']
ims = []
for k, v in enumerate(vs):
    r = subprocess.run(['python3', T + '/refcam.py', spec, 'new', v, '--try'], capture_output=True, text=True, env=dict(os.environ, REPL='new'))
    line = (r.stdout.strip().splitlines() or [''])[0]
    shutil.copy('%s/studio/ref_%s_try.jpg' % (T, rid), '%s/studio/sw_%s_%d.jpg' % (T, rid, k))
    ims.append((v or 'tal cual', line.split('{')[0][4:90]))
import json
ph = Image.open(json.load(open(spec))['photo']).convert('RGB')
H = 300; fit = lambda im: im.resize((round(im.width * H / im.height), H))
P = [(fit(ph), 'FOTO', '')] + [(fit(Image.open('%s/studio/sw_%s_%d.jpg' % (T, rid, k)).convert('RGB')), v, l) for k, (v, l) in enumerate(ims)]
cols = 3; w = P[0][0].width; rows = (len(P) + cols - 1) // cols
S = Image.new('RGB', (cols * (w + 6), rows * (H + 6)), (0, 0, 0)); d = ImageDraw.Draw(S)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', 15)
for q, (im, v, l) in enumerate(P):
    x, y = q % cols * (w + 6), q // cols * (H + 6); S.paste(im.resize((w, H)), (x, y))
    d.rectangle([x, y, x + w, y + 20], fill=(0, 0, 0)); d.text((x + 4, y + 2), '%d %s' % (q - 1, v) if q else v, fill=(255, 220, 0), font=F)
    l and d.text((x + 4, y + H - 18), l[:70], fill=(255, 255, 255), font=F)
S.save('%s/studio/sweep_%s.jpg' % (T, rid), quality=85)
print('%s/studio/sweep_%s.jpg' % (T, rid))
