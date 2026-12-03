#!/usr/bin/env python3
"""Crea refs/<C>/<n>.json (si no existe) para cada foto de refs/<C>/sel.json con geoetiqueta: posición = la de la foto,
rumbo 0 (se busca después con sweep.py «head=60» …).  python3 mkspec.py Melbourne "Albert Park" """
import json, os, sys
C = sys.argv[1]; NAME = sys.argv[2] if len(sys.argv) > 2 else C
D = '/home/claude/trailer/refs/' + C
for r in json.load(open(D + '/sel.json')):
    p = '%s/%s.json' % (D, r['n'])
    if os.path.exists(p) or not os.path.exists('%s/%s.jpg' % (D, r['n'])): continue
    d = {'key': C, 'circuit': NAME, 'name': r['t'].rsplit('.', 1)[0][:60], 'photo': 'refs/%s/%s.jpg' % (C, r['n']),
         'credit': 'Foto: %s · %s · Wikimedia Commons («%s»)' % (r.get('art', ''), r.get('lic', ''), r['t'].rsplit('.', 1)[0]),
         'page': 'https://commons.wikimedia.org/wiki/File:' + r['t'].replace(' ', '_'), 'eye': 1.7, 'head': 0, 'pitch': 0, 'hfov': 62}
    if r.get('lat') is not None: d['lat'] = r['lat']; d['lon'] = r['lon']
    json.dump(d, open(p, 'w'), ensure_ascii=False, indent=1); print(p)
