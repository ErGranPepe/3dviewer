#!/bin/bash
# Traza de energía y rebufo de un coche (y del que lleva delante). uso: ./watche.sh TRK CODIGO t0 t1 [n] [run]
TRK=$1 PRE="window.__T=$(python3 -c "print(int($4)+3)");window.__runs=$((${6:-0}+1));window.__watch={code:'$2',t0:$3,t1:$4,n:${5:-6},run:${6:-0},e:1};${PREX}" node run.js ../tests/js/story.js 2>/dev/null > ../out/n_watch_$2.txt
python3 - "$2" <<'PY'
import json,sys
t=open('/home/claude/tools/out/n_watch_%s.txt'%sys.argv[1]).read()
j=json.loads(t[t.index('{'):t.rindex('}')+1])
print('     t     s    lat   kmh  vObj  tope   gas   fre modo delante marcas | rebuf drs mom  kW  batt clip  resS  advS | kmhD  kWD drsD battD clipD fin')
for r in j.get('watch',[]):
    a=[r[0],r[1],r[2],r[4],r[5],r[6],r[7],r[8],r[15],r[21],r[22]]
    print(' '.join(str('' if x is None else x).rjust(5) for x in a),'|',' '.join(str('' if x is None else x).rjust(5) for x in r[23:31]),'|',' '.join(str('' if x is None else x).rjust(5) for x in r[31:]))
PY
