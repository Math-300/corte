#!/bin/bash
# Compila el panel para navegador en el taller y arma salida/panel.html. Uso: tools/panel.sh
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p salida
timeout 3000 tools/en_taller.sh bash -c '
set -eo pipefail
prueba() { blood test -k $1 --engine native 2>&1 | tail -12 | tee /tmp/dijo; ! grep -q "picked=0 " /tmp/dijo; }
(cd cola && blood check --all-errors 2>&1 | tail -30 && prueba cola.)
cd panel
blood check --all-errors 2>&1 | grep -vE "^\s*$" | tail -${LINEAS:-70}
prueba panel.
blood build --target wasm32-unknown-unknown --emit cdylib -o /corte/salida/panel.wasm 2>&1 | tail -30'
python3 -I tools/pagina.py salida/panel.html
node tools/puente_prueba.mjs
node tools/panel_prueba.mjs salida/panel.wasm
