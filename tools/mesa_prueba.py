#!/usr/bin/env python3
"""Cinco agentes de mentira, cada uno en su proceso, trabajan a la vez sobre la misma mesa con el programa de verdad.

    python3 -I tools/mesa_prueba.py salida/corte <carpeta vacía> [videos]

Falla si dos agentes reciben el mismo video, si se pierde un cambio, si alguien revisa lo suyo o si algún video no llega al final.
"""
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

corte, carpeta = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
videos = int(sys.argv[3]) if len(sys.argv) > 3 else 12
AGENTES, CAMBIOS = 5, 4
fallas, tiempos, dueños = [], [], {}
candado = threading.Lock()


def pide(**p):
    t = time.monotonic()
    r = subprocess.run([corte, "mesa", carpeta], input=json.dumps(p), capture_output=True, text=True)
    tiempos.append(time.monotonic() - t)
    if r.returncode != 0 or not r.stdout.strip():
        fallas.append(f"{p.get('orden')}: rc {r.returncode} {r.stderr.strip()[:200]}")
        return {"bien": False, "dice": "sin respuesta"}
    return json.loads(r.stdout)


def exige(cosa, que):
    if not cosa:
        fallas.append(que)


def plan(texto):
    return {"estilo": "cobalto", "escenas": [{"pieza": "golpe", "dura": 1.8, "texto": texto}, {"pieza": "golpe", "dura": 1.8, "texto": "Y *cierra* aquí"}]}


def agente(n):
    yo = f"sesion-{n}"
    vacias = 0
    while vacias < 40:
        r = pide(orden="toma", quien=yo)
        if not r["bien"]:
            vacias += 1
            time.sleep(0.1)
            continue
        vacias = 0
        v, estado = r["video"], r["estado"]
        with candado:
            exige(dueños.get(v["id"]) is None, f"el video {v['id']} lo tienen dos a la vez")
            dueños[v["id"]] = yo
        if estado == "editando":
            for i in range(CAMBIOS):
                e = pide(orden="escribe", quien=yo, id=v["id"], version=v["version"], plan=plan(f"Video {v['id']} paso {i}"), oficio="guion", que=f"Paso {i}")
                exige(e["bien"], f"no dejó escribir en {v['id']}: {e['dice']}")
                if e["bien"]:
                    v = e["video"]
        else:
            exige(estado == "revisando", f"estado raro: {estado}")
            exige(v["diario"][1]["quien"] != r["editor"], f"{r['editor']} revisa lo suyo")
        with candado:
            dueños[v["id"]] = None
        e = pide(orden="entrega", quien=yo, id=v["id"])
        exige(e["bien"], f"no dejó entregar {v['id']}: {e['dice']}")


carpeta.mkdir(parents=True, exist_ok=True)
assert not any(carpeta.iterdir()), "la carpeta tiene que estar vacía"
for i in range(videos):
    exige(pide(orden="encarga", nombre=f"Video {i}")["bien"], "no entró a la fila")
hilos = [threading.Thread(target=agente, args=(i,)) for i in range(AGENTES)]
t0 = time.monotonic()
for h in hilos:
    h.start()
for h in hilos:
    h.join()
mesa = pide(orden="ver")["mesa"]
for v, f in zip(mesa["videos"], mesa["fila"]["fichas"]):
    exige(v["version"] == CAMBIOS, f"video {v['id']}: {v['version']} versiones y no {CAMBIOS}")
    exige(v["plan"]["escenas"][0]["texto"].endswith(f"paso {CAMBIOS - 1}"), f"video {v['id']}: quedó un cambio viejo")
    exige(f["estado"] == "Espera", f"video {v['id']}: terminó en {f['estado']}")
exige(len(list((carpeta / "planes").iterdir())) == videos * CAMBIOS, "faltan planes guardados")
tiempos.sort()
print(f"{videos} videos, {AGENTES} agentes, {len(tiempos)} pedidos en {time.monotonic() - t0:.1f} s; cada pedido {tiempos[len(tiempos) // 2] * 1000:.0f} ms, el peor {tiempos[-1] * 1000:.0f} ms")
for f in fallas[:20]:
    print("MAL:", f)
print("bien" if not fallas else f"{len(fallas)} fallas")
sys.exit(bool(fallas))
