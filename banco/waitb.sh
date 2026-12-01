#!/bin/bash
# espera a que acaben las tandas (última línea «done»). uso: ./waitb.sh archivo1 [archivo2…]
for f in "$@"; do until [ "$(tail -n1 "$f" 2>/dev/null)" = "done" ]; do sleep 8; done; done
