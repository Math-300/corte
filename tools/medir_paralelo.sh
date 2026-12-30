#!/bin/bash
# Corre DENTRO del taller, desde la raíz del repo: cuánto tardan 1, 2, 3 y 5 renders a la vez y su pico de memoria.
set -uo pipefail
B=${B:-/corte/salida/corte}
P=${P:-planes/muestra.json}
D=$(mktemp -d)
pico() { cat /sys/fs/cgroup/memory.current 2>/dev/null || echo 0; }
for n in 1 2 3 5; do
  t0=$(date +%s%N); max=0; pids=()
  for i in $(seq "$n"); do "$B" hacer "$P" "$D/v$n-$i.mp4" >"$D/l$n-$i" 2>&1 & pids+=($!); done
  while :; do
    vivos=0; s=0
    for p in "${pids[@]}"; do
      if [ -r "/proc/$p/status" ]; then
        r=$(awk '/^VmRSS/{print $2}' "/proc/$p/status" 2>/dev/null); s=$((s + ${r:-0})); [ -n "${r:-}" ] && vivos=1
      fi
    done
    [ "$s" -gt "$max" ] && max=$s
    [ "$vivos" = 0 ] && break
    sleep 0.2
  done
  mal=0; for p in "${pids[@]}"; do wait "$p" || mal=$((mal+1)); done
  t1=$(date +%s%N)
  echo "a_la_vez=$n total_s=$(( (t1-t0)/1000000 ))ms por_video=$(( (t1-t0)/1000000/n ))ms pico_MB=$((max/1024)) fallos=$mal iguales=$(sha256sum "$D"/v$n-*.mp4 | cut -d' ' -f1 | sort -u | wc -l)"
done
tail -2 "$D/l1-1"
rm -rf "$D"
