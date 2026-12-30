#!/bin/bash
# Compila el programa `corte` en el taller y corre sus pruebas. Uso: tools/orden.sh [rapido]
# `rapido` compila y corre solo las pruebas de `orden`; sin él van todas y los casos permanentes.
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p salida
timeout 3000 tools/en_taller.sh bash -c '
set -eo pipefail
cd orden
blood check --all-errors 2>&1 | grep -vE "^\s*$" | tail -'"${LINEAS:-60}"'
blood build -o /corte/salida/corte 2>&1 | tail -3
prueba() { blood test -k $1 --engine native 2>&1 | tail -${2:-2} | tee /tmp/dijo; ! grep -q "picked=0 " /tmp/dijo; }
prueba orden. 12
if [ "'"${1:-}"'" != rapido ]; then
  for k in corte. sonido. kilat.sound. kilat.gfx.HDR cola. mesa.; do echo "== $k"; prueba $k; done
  cd ..; tools/casos.sh | tail -40
fi'
