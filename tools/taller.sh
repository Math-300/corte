#!/bin/bash
# Corre un comando dentro del taller: Debian 11 + clang + Blood 0.0.26, sin instalar nada en la máquina.
# Uso: TALLER=<carpeta con blood/ adentro> tools/taller.sh <comando...>     (el repo queda montado en /corte)
# Las herramientas quedan en esa carpeta y no en una imagen: se instalan una sola vez.
set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd)
T=${TALLER:?falta TALLER: la carpeta donde está blood/}
BASE=debian:11@sha256:6f519a81440354a85eb592c5f32109ab80605f6b892455983a6f618bf87fabe9
if [ ! -x "$T/usr/bin/clang" ]; then
  mkdir -p "$T"/{cache,alternatives,ssl}
  docker run --rm --name corte-instalar --cpus 2 -v "$T":/t -v "$R/tools/herramientas.sh":/h.sh:ro "$BASE" bash -ec '
    bash /h.sh
    cp -a /etc/alternatives/. /t/alternatives/; cp -a /etc/ssl/. /t/ssl/; cp -a /usr /t/usr.parte; mv /t/usr.parte /t/usr'
fi
exec docker run --rm --name "corte-${NOMBRE:-taller}" --network "${RED:-none}" \
  --cpus "${CPUS:-2}" --cpu-shares 128 --memory "${MEM:-2g}" \
  -v "$T/usr":/usr:ro -v "$T/alternatives":/etc/alternatives:ro -v "$T/ssl":/etc/ssl:ro \
  -v "$T/cache":/cache -v "$T/blood":/blood:ro -v "$R":/corte ${MONTAR:-} \
  -e HOME=/cache/home -e PATH=/blood:/usr/bin:/bin -w /corte "$BASE" "$@"
