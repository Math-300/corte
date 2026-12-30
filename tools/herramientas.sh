#!/bin/bash
# Instala lo que hace falta para compilar, dentro de un contenedor de Debian 11 (la imagen está en BASE).
# Debian 11 trae glibc 2.31: lo que sale de aquí corre en casi cualquier Linux x86_64 con AVX2 (Blood compila para x86-64-v3).
# La fecha está fija a propósito: con las mismas herramientas, el programa sale idéntico byte a byte.
set -euo pipefail
FECHA=20260824T000000Z
printf 'deb http://snapshot.debian.org/archive/%s/'"$FECHA"' %s main\n' \
  debian bullseye debian-security bullseye-security debian bullseye-updates > /etc/apt/sources.list
rm -f /etc/apt/sources.list.d/*
A='-qq -o Acquire::Check-Valid-Until=false -o Acquire::Retries=5'
apt-get $A --error-on=any update
DEBIAN_FRONTEND=noninteractive apt-get $A install -y --no-install-recommends clang-19 lld-19 libc6-dev ca-certificates git curl > /dev/null
for x in clang lld ld.lld wasm-ld; do ln -sf "$x-19" "/usr/bin/$x"; done
ln -sf clang-19 /usr/bin/cc
clang --version | head -1
