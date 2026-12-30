#!/bin/bash
# Corre planes/casos.txt contra las reglas, en los cinco estilos. Va dentro del taller:
#   tools/en_taller.sh tools/casos.sh [estilo...]
set -uo pipefail
estilos=("$@"); [ $# -gt 0 ] || estilos=(imprenta cobalto ciruela menta revista)
# Una grabación de 3 s hecha por el propio programa, y la misma cortada a medias.
printf '{"estilo":"cobalto","escenas":[{"pieza":"golpe","dura":3.0,"texto":"Toma de prueba"}]}' > /tmp/caso.json
salida/corte hacer /tmp/caso.json /tmp/toma.mp4 2>/dev/null || { echo "no se pudo fabricar la toma de prueba"; exit 1; }
head -c 30000 /tmp/toma.mp4 > /tmp/cortada.mp4
bien=0; malos=0; n=0
while IFS= read -r fila; do
  n=$((n + 1))
  case "$fila" in
    bien\|*) espera=0; aviso=""; plan=${fila#bien|} ;;
    mal\|*) espera=1; resto=${fila#mal|}; aviso=${resto%%|*}; plan=${resto#*|} ;;
    *) continue ;;
  esac
  printf '%s' "$plan" > /tmp/caso.json
  for e in "${estilos[@]}"; do
    dicho=$(timeout 10 salida/corte revisar /tmp/caso.json "$e" 2>&1 < /dev/null); rc=$?
    # 1: las reglas lo rechazan. 2: el plan no se entiende. Cualquier otra cosa es una caída o un bucle.
    if [ $espera = 0 ] && [ $rc = 0 ]; then bien=$((bien + 1)); continue; fi
    if [ $espera = 1 ] && { [ $rc = 1 ] || [ $rc = 2 ]; } && [[ "$dicho" == *"$aviso"* ]]; then bien=$((bien + 1)); continue; fi
    malos=$((malos + 1))
    echo "línea $n, $e, rc=$rc: $(echo "$dicho" | head -2 | tr '\n' ' ' | cut -c1-200) <- $(cut -c1-110 <<< "${plan#*escenas\": \[}")"
  done
done < planes/casos.txt
echo "casos bien: $bien, mal: $malos"
[ $malos = 0 ] && [ $bien -gt 0 ]
