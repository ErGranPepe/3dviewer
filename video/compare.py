#!/usr/bin/env python3
"""Antes / ahora: python3 compare.py old fx4 vista1,vista2 [salida_dir]  → studio/cmp_<vista>.jpg (arriba antes, abajo ahora)"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/trailer/studio'
a, b, views = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
out = sys.argv[4] if len(sys.argv) > 4 else D
os.makedirs(out, exist_ok=True)
F = None
for p in ['/usr/share/fonts/truetype/google-fonts/BarlowCondensed-SemiBold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf']:
    if os.path.exists(p): F = p; break
fnt = ImageFont.truetype(F, 34)
for v in views:
    A = Image.open('%s/%s_%s.jpg' % (D, a, v)).convert('RGB'); B = Image.open('%s/%s_%s.jpg' % (D, b, v)).convert('RGB')
    w, h = A.size
    S = Image.new('RGB', (w, h * 2 + 6), (12, 13, 16))
    S.paste(A, (0, 0)); S.paste(B, (0, h + 6))
    d = ImageDraw.Draw(S)
    for y, t, c in ((0, 'ANTES', (230, 230, 230)), (h + 6, 'AHORA', (255, 210, 60))):
        tw = d.textlength(t, font=fnt)
        d.rectangle([18, y + 16, 18 + tw + 24, y + 16 + 48], fill=(12, 13, 16))
        d.text((30, y + 20), t, font=fnt, fill=c)
    S.save('%s/cmp_%s.jpg' % (out, v), quality=88)
    print('%s/cmp_%s.jpg' % (out, v))
