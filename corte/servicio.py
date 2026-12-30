"""Entre Hermes y `corte`, el programa en Blood que hace todo el trabajo. Aquí no se decide nada de edición:
se le pasa el pedido, se devuelve lo que contesta y se abren sus dos ayudantes (la máquina de videos y la copiadora).

La mesa es una sola para todos los perfiles de este equipo, porque varios agentes se reparten la misma fila.
"""
import fcntl
import functools
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CORTE = AQUI / "bin" / "corte"
SIN_VOZ = ("Falta la llave DEEPGRAM_API_KEY en el .env del perfil: sin ella no se puede pasar la voz a palabras. "
           "Si ya tiene las palabras con su hora, dé el archivo en `palabras`.")

_hijos: dict[str, subprocess.Popen] = {}
_turno = threading.Lock()
_repaso = 0.0
_raiz: Path | None = None


class Falla(Exception):
    """Algo que la persona o el agente puede arreglar; el texto va tal cual."""


NO_SIRVE = "Corte necesita que Hermes corra en Linux de 64 bits (x86_64), en un procesador con AVX2 (casi todos desde 2015)."


@functools.lru_cache(maxsize=1)
def _procesador() -> bool:
    try:
        tiene = set(Path("/proc/cpuinfo").read_text().split())
    except OSError:
        return True  # Si no se puede saber, que lo diga el programa.
    return {"avx2", "bmi2", "fma"} <= tiene


def sirve() -> bool:
    return sys.platform.startswith("linux") and platform.machine() in ("x86_64", "AMD64") and _procesador() and CORTE.is_file()


def casa_de(perfil: Path) -> None:
    """La mesa va en la raíz de Hermes, no en la del perfil: varios agentes se reparten la misma fila."""
    global _raiz
    _raiz = perfil.parent.parent if perfil.parent.name == "profiles" else perfil


def carpeta() -> Path:
    """Donde vive la mesa: CORTE_CARPETA o <raíz de Hermes>/plugin-data/corte."""
    if puesta := os.environ.get("CORTE_CARPETA"):
        donde = Path(puesta).expanduser()
    else:
        if _raiz is None:
            raise Falla("Corte todavía no sabe en qué carpeta de Hermes trabaja")
        donde = _raiz / "plugin-data" / "corte"
    # Ahí hay grabaciones y voces de personas: solo las lee el dueño.
    donde.mkdir(parents=True, exist_ok=True, mode=0o700)
    donde.chmod(0o700)
    return donde.resolve()


def _entorno(**mas) -> dict:
    # Al programa no se le pasa el entorno de Hermes: ahí hay llaves que no necesita.
    return {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LANG": "C.UTF-8", **mas}


def _listo() -> None:
    if not sirve():
        raise Falla(NO_SIRVE if CORTE.is_file() else "falta bin/corte: reinstale el plugin")
    if not os.access(CORTE, os.X_OK):
        CORTE.chmod(0o755)


def corre(*orden, entra: str = "", segundos: int = 60, **entorno) -> subprocess.CompletedProcess:
    _listo()
    try:
        return subprocess.run([str(CORTE), *map(str, orden)], input=entra, capture_output=True, text=True,
                              timeout=segundos, cwd=carpeta(), env=_entorno(**entorno), umask=0o077, check=False)
    except subprocess.TimeoutExpired as e:
        raise Falla(f"`corte {orden[0]}` pasó de {segundos} segundos y se detuvo") from e


def _dijo(r: subprocess.CompletedProcess) -> str:
    return (r.stderr.strip() or r.stdout.strip() or f"terminó con código {r.returncode}")[-1500:]


def arranca(que: str) -> None:
    """Abre `corte maquina` o `corte copia` aparte. Sobra abrirlo de más: si no hay trabajo, o ya hay otro, se cierra solo."""
    with _turno:
        antes = _hijos.get(que)
        if antes is not None and antes.poll() is None:
            return
        _listo()
        casa = carpeta()
        diario_en = casa / f"{que}.log"
        diario_en.touch(mode=0o600)
        diario_en.chmod(0o600)
        with open(diario_en, "ab") as diario:
            if diario.tell() > 1_000_000:
                diario.truncate(0)
            _hijos[que] = subprocess.Popen(["nice", "-n", "10", str(CORTE), que, str(casa)], cwd=casa, env=_entorno(),
                                           stdin=subprocess.DEVNULL, stdout=diario, stderr=diario, umask=0o077, start_new_session=True)


def mesa_texto(pedido: dict) -> str:
    """Un pedido a la mesa; la respuesta sale como la escribió el programa."""
    global _repaso
    r = corre("mesa", carpeta(), entra=json.dumps(pedido, ensure_ascii=False))
    if not r.stdout.strip():
        raise Falla(_dijo(r))
    # Una máquina que se cayó deja su video pendiente: cada minuto se mira si hay algo por hacer.
    ya = time.monotonic()
    if pedido.get("orden") == "aprueba" or ya - _repaso > 60:
        _repaso = ya
        arranca("maquina")
    if pedido.get("orden") == "retira" and json.loads(r.stdout).get("bien"):
        _olvida_voces()
        # Los diarios y el último pedido de copia nombran archivos de la persona.
        (carpeta() / "copias" / "pide.json").unlink(missing_ok=True)
        for x in carpeta().glob("*.log"):
            os.truncate(x, 0)
    return r.stdout


def _olvida_voces() -> None:
    """`corte` ya borró lo del video. Aquí, lo que se oyó de su grabación, si ningún otro video la usa."""
    voces, vivas = carpeta() / "voces", set()
    for v in mesa({"orden": "ver"})["mesa"].get("videos", []):
        if v.get("retirado"):
            continue
        plan = v.get("plan") or {}
        vivas.add(plan.get("palabras"))
        for t in {v.get("toma"), *(e.get("toma") for e in plan.get("escenas", []))}:
            if t and Path(t).is_file():
                vivas.add(str(voces / f"{_marca(Path(t))}.json"))
    for x in (*voces.glob("*.json"), *voces.glob("*.jpg")):
        if str(x.with_suffix(".json")) not in vivas:
            x.unlink(missing_ok=True)


def mesa(pedido: dict) -> dict:
    return json.loads(mesa_texto(pedido))


def segundos_texto(pide: dict) -> str:
    r = corre("segundos", carpeta(), entra=json.dumps(pide))
    if not r.stdout.strip():
        raise Falla(_dijo(r))
    if json.loads(r.stdout).get("falta"):
        arranca("copia")
    return r.stdout


def grabacion(ruta: str) -> Path:
    p = Path(ruta).expanduser()
    if not p.is_absolute():
        raise Falla(f"dé la ruta completa de la grabación, no «{ruta}»")
    if not p.is_file():
        raise Falla(f"no existe {p}")
    return p.resolve()


def _marca(p: Path) -> str:
    s = p.stat()
    return hashlib.blake2b(f"{p}|{s.st_size}|{s.st_mtime_ns}".encode(), digest_size=9).hexdigest()


def _dichas(toma: Path, llave: str, palabras: str = "") -> Path:
    """El archivo con lo hablado en la grabación, palabra por palabra con su hora."""
    voces = carpeta() / "voces"
    voces.mkdir(exist_ok=True, mode=0o700)
    if palabras:
        return grabacion(palabras)
    # La misma grabación no se paga dos veces.
    dichas = voces / f"{_marca(toma)}.json"
    if not dichas.is_file():
        if not llave:
            raise Falla(SIN_VOZ)
        # Dos agentes con la misma grabación: el segundo espera y usa lo que ya pagó el primero.
        with open(os.open(voces / f"{_marca(toma)}.candado", os.O_CREAT | os.O_RDWR, 0o600), "w") as candado:
            fcntl.flock(candado, fcntl.LOCK_EX)
            if not dichas.is_file():
                r = corre("palabras", toma, dichas, segundos=600, DEEPGRAM_API_KEY=llave)
                if r.returncode or not dichas.is_file():
                    raise Falla(_dijo(r))
    return dichas


def tramo(ruta: str, llave: str, palabras: str, de: float, a: float) -> dict:
    """Cada palabra de un trozo con su principio y su final: para cortar dentro de una frase sin partir ninguna."""
    todas = json.loads(_dichas(grabacion(ruta), llave, palabras).read_text())["palabras"]
    return {"dice": "\n".join(f"{p['de'] / 1000:.2f}-{p['a'] / 1000:.2f} {p['t']}"
                              for p in todas if p["a"] / 1000 >= de and p["de"] / 1000 <= a)[:24000]}


MIRAS = (-1, -0.5, 0, 0.5, 1)


def encuadres(toma: Path, plan: dict) -> dict:
    """Una grabación acostada no cabe de pie: qué deja ver cada `mira`, en dos momentos, para elegir viendo y no a ciegas."""
    escenas = plan["escenas"]
    if not escenas or escenas[0].get("encuadre") != "entero":
        return {}
    dos = [{k: e[k] for k in ("pieza", "toma", "desde", "dura")} for e in (escenas[len(escenas) // 4], escenas[len(escenas) * 3 // 4])]
    prueba = [{**e, "mira": m} for e in dos for m in MIRAS] + [{**e, "encuadre": "entero"} for e in dos]
    foto = carpeta() / "voces" / f"{_marca(toma)}.jpg"
    hecho = foto.with_suffix(f".{uuid.uuid4().hex}.plan.json")
    try:
        hecho.write_text(json.dumps({"estilo": plan["estilo"], "escenas": prueba}))
        r = corre("hoja", hecho, 1, foto, segundos=300)
        if r.returncode:
            raise Falla(_dijo(r))
    finally:
        hecho.unlink(missing_ok=True)
    return {"encuadre": {"foto": str(foto), "que": (
        "La grabación es horizontal y el plan la muestra entera y pequeña. Si es una persona hablando, mire esta foto y elija: "
        "del 1 al 5, encuadre «lleno» con mira -1, -0.5, 0, 0.5 y 1; del 6 al 10, lo mismo más adelante; 11 y 12, la grabación entera. "
        "Si queda entre dos, use un valor intermedio (0.75). Ponga encuadre y mira en todas las escenas de esta grabación.")}}


def prepara(ruta: str, estilo: str, llave: str, palabras: str = "") -> dict:
    """De la grabación al plan armado: palabras con su hora y cortes de silencios, muletillas y tomas repetidas."""
    toma = grabacion(ruta)
    dichas = _dichas(toma, llave, palabras)
    plan = carpeta() / "voces" / f"{_marca(toma)}.{uuid.uuid4().hex}.plan.json"
    try:
        r = corre("armar", toma, dichas, plan, *([estilo] if estilo else []), segundos=600)
        if r.returncode:
            raise Falla(_dijo(r))
        armado = json.loads(plan.read_text())
        # El consejo de encuadre va aparte, con su foto: entre lo quitado nadie lo veía.
        quitado = "\n".join(x for x in r.stderr.strip().splitlines() if not x.startswith("consejo: la grabación es horizontal"))
        return {"plan": armado, "palabras": str(dichas), **encuadres(toma, armado), "quitado": quitado[-3000:],
                "dice": frases(Path(dichas))[:24000]}
    finally:
        plan.unlink(missing_ok=True)


def frases(dichas: Path) -> str:
    """Lo que se dice, en trozos cortos con su segundo dentro de la grabación: de ahí salen `desde` y `dura`."""
    out, van = [], []
    palabras = json.loads(dichas.read_text())["palabras"]
    for i, p in enumerate(palabras):
        van.append(p)
        sigue = palabras[i + 1]["de"] if i + 1 < len(palabras) else None
        if sigue is None or p["t"][-1] in ".,;:?!…" or sigue - p["a"] >= 250 or len(van) >= 9:
            out.append(f"{van[0]['de'] / 1000:.2f}-{p['a'] / 1000:.2f} " + " ".join(x["t"] for x in van))
            van = []
    return "\n".join(out)


def _plan_de(ident: int, version: int) -> Path:
    plan = carpeta() / "planes" / f"{int(ident)}-{int(version)}.json"
    if not plan.is_file():
        raise Falla(f"el video {ident} no tiene la versión {version}")
    (carpeta() / "cuadros").mkdir(exist_ok=True, mode=0o700)
    return plan


def tiempos(plan: dict) -> tuple[float, list[float]]:
    """Cuánto dura el video y en qué segundo empieza cada escena."""
    van, empieza = 0.0, []
    for e in plan["escenas"]:
        empieza.append(round(van, 2))
        van += e["dura"]
    return round(van, 2), empieza


def hojas(ident: int, version: int) -> dict:
    """El video entero en una o varias imágenes, quince escenas en cada una, y qué se oye en cada escena."""
    plan = _plan_de(ident, version)
    fotos, dice = [], []
    for primera in range(1, len(json.loads(plan.read_text())["escenas"]) + 1, 15):
        foto = carpeta() / "cuadros" / f"{int(ident)}-{int(version)}-hoja-{primera}.jpg"
        r = corre("hoja", plan, primera, foto, segundos=300)
        if r.returncode:
            raise Falla(_dijo(r))
        fotos.append(str(foto))
        dice.append(r.stdout.strip())
    return {"fotos": fotos, "escenas": "\n".join(dice)}


def vitrina(estilo: str) -> dict:
    """Cada pieza y cada subtítulo dibujados en ese estilo. Se guardan y se rehacen solo si cambió el programa."""
    hay = next(x.split()[1:] for x in corre("catalogo").stdout.splitlines() if x.startswith("estilos:"))
    if estilo not in hay:
        raise Falla(f"no hay estilo «{estilo}»; hay: {', '.join(hay)}")
    plan = AQUI / "vitrina.json"
    escenas = json.loads(plan.read_text())["escenas"]
    fotos = []
    for primera in range(1, len(escenas) + 1, 15):
        foto = carpeta() / "cuadros" / f"vitrina-{estilo}-{primera}.jpg"
        if not foto.exists() or foto.stat().st_mtime < max(CORTE.stat().st_mtime, plan.stat().st_mtime):
            foto.parent.mkdir(parents=True, exist_ok=True)
            r = corre("hoja", plan, primera, foto, estilo, segundos=300)
            if r.returncode:
                raise Falla(_dijo(r))
        fotos.append(str(foto))
    nombres = [e["pieza"] + (f" con subtítulo {e['subtitulo']}" if "subtitulo" in e else "") for e in escenas]
    return {"fotos": fotos, "numeros": "; ".join(f"{i} {n}" for i, n in enumerate(nombres, 1))}


def cuadros(ident: int, version: int, cuando: list) -> list[str]:
    """Fotos del video en esos segundos, para que el agente mire lo que hizo."""
    casa = carpeta()
    plan = _plan_de(ident, version)
    fotos = []
    for t in cuando[:6]:
        foto = casa / "cuadros" / f"{int(ident)}-{int(version)}-{float(t):.2f}.jpg"
        r = corre("cuadro", plan, f"{float(t):.3f}", foto, segundos=90)
        if r.returncode:
            raise Falla(_dijo(r))
        fotos.append(str(foto))
    return fotos


def momentos(ident: int, version: int, escena: int) -> dict:
    """Una escena en diez momentos, del primer cuadro al último: ahí se ve cuándo entra cada cosa."""
    foto = carpeta() / "cuadros" / f"{int(ident)}-{int(version)}-escena-{int(escena)}.jpg"
    r = corre("escena", _plan_de(ident, version), int(escena), foto, segundos=300)
    if r.returncode:
        raise Falla(_dijo(r))
    return {"fotos": [str(foto)], "momentos": r.stdout.strip()}


def mide(ruta: str) -> dict:
    video = grabacion(ruta)
    # Trae fotos y sonido de un video ajeno: a la semana sobra.
    for viejo in (carpeta() / "medidas").glob("*"):
        if time.time() - viejo.stat().st_mtime > 7 * 86400:
            shutil.rmtree(viejo, ignore_errors=True)
    destino = carpeta() / "medidas" / _marca(video)
    destino.mkdir(parents=True, exist_ok=True, mode=0o700)
    r = corre("medir", video, destino, segundos=900)
    if r.returncode:
        raise Falla(_dijo(r))
    return {"dice": r.stdout.strip()[-6000:], "carpeta": str(destino), "archivos": sorted(x.name for x in destino.iterdir())[:40]}


def salida(ident: int) -> dict:
    """El MP4 terminado de un video, para bajarlo."""
    x = mesa({"orden": "abre", "id": int(ident)}).get("video") or {}
    ruta = Path(x.get("salida") or "")
    if not x.get("salida") or not ruta.is_file():
        raise Falla("ese video todavía no ha salido de la máquina")
    limpio = "".join(c if c.isalnum() or c in " -_" else "" for c in x["nombre"]).strip()[:80] or f"video-{ident}"
    return {"ruta": str(ruta), "nombre": f"{limpio}.mp4"}
