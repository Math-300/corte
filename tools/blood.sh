#!/bin/bash
# Baja Blood 0.0.26 y su código (de ahí salen los JS de la pantalla). Uso: tools/blood.sh <carpeta del taller>
set -euo pipefail
T=${1:?falta la carpeta del taller}
V=0.0.26
SUMA=48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6
FUENTE=5e39bf1df33b6f948a10ad29dc8060682bf0233d
mkdir -p "$T"
curl -fsSL --retry 3 -o "$T/blood.tar.gz" "https://github.com/anomalyco/blood/releases/download/v$V/blood-$V-linux-x86_64.tar.gz"
echo "$SUMA  $T/blood.tar.gz" | sha256sum -c -
mkdir -p "$T/suelto" && tar -xzf "$T/blood.tar.gz" -C "$T/suelto"
mv "$(dirname "$(find "$T/suelto" -name blood -type f -perm -u+x | head -1)")" "$T/blood"
rm "$T/blood.tar.gz"
[ -d "$T/fuente-blood" ] || git clone -q --depth 1 --branch "v$V" https://github.com/anomalyco/blood "$T/fuente-blood"
[ "$(git -C "$T/fuente-blood" rev-parse HEAD)" = "$FUENTE" ] || { echo "la etiqueta v$V de Blood ya no apunta a $FUENTE" >&2; exit 1; }
