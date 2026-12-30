#!/bin/bash
# Corre un comando en el taller. Si existe tools/lejos.sh (no se versiona), él decide en qué máquina.
cd "$(dirname "$0")/.." || exit 1
if [ -x tools/lejos.sh ]; then exec tools/lejos.sh "$@"; fi
# El taller va fuera del repo: Blood no acepta su caché adentro.
export TALLER=${TALLER:-$HOME/.cache/corte-taller}
[ -x "$TALLER/blood/blood" ] || tools/blood.sh "$TALLER" || exit 1
exec tools/taller.sh "$@"
