"""La puerta del panel, en /api/plugins/corte/ y detrás de la sesión de Hermes.

Las respuestas de la mesa viajan como texto dentro de `t`: las lee el panel en Blood, no el navegador.
Las funciones son síncronas para que FastAPI las corra en su grupo de hilos y nada detenga al resto de Hermes.
"""
import base64
import importlib.util
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from hermes_constants import get_hermes_home

RAIZ = Path(__file__).resolve().parent.parent
WEB = RAIZ / "web"
JS = ("abi", "trap", "puente", "editor", "render", "window", "host")  # en este orden: cada uno usa los anteriores
LETRAS = ("Bricolage.ttf", "InstrumentSerif-Italic.ttf")
# Lo que la persona puede pedir desde el panel. «toma», «hace» y «hecho» son de los agentes y de la máquina.
SUYAS = {"ver", "encarga", "abre", "escribe", "corrige", "aprueba", "vuelve", "primero", "retira", "cupo", "pausa"}
# Un plan de tres minutos con todas sus palabras no llega a medio mega.
MUCHO = 2_000_000

_spec = importlib.util.spec_from_file_location("corte_servicio", RAIZ / "servicio.py")
s = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s)

router = APIRouter()


def _va(hace, *a):
    try:
        s.casa_de(Path(get_hermes_home()))
        return hace(*a)
    except s.Falla as e:
        raise HTTPException(status_code=409, detail=str(e)) from e


@router.get("/panel")
def panel():
    if not s.sirve():
        raise HTTPException(status_code=409, detail=s.NO_SIRVE)
    b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
    return {"pagina": (WEB / "pagina.html").read_text(encoding="utf-8"),
            "datos": {"js": {n: (WEB / "js" / f"{n}.js").read_text(encoding="utf-8") for n in JS}, "orden": JS,
                      "archivos": {"surface.wasm": b64(WEB / "panel.wasm")}, "letras": [b64(RAIZ / "fuentes" / f) for f in LETRAS]}}


def _cabe(pedido: dict, tope: int) -> None:
    if len(json.dumps(pedido)) > tope:
        raise HTTPException(status_code=413, detail="ese pedido es demasiado grande")


@router.post("/mesa")
def mesa(pedido: dict):
    if pedido.get("orden") not in SUYAS:
        raise HTTPException(status_code=400, detail="esa orden no es del panel")
    _cabe(pedido, MUCHO)
    return {"t": _va(s.mesa_texto, {**pedido, "quien": ""})}


@router.post("/segundos")
def segundos(pide: dict):
    _cabe(pide, 20_000)  # una ruta y unos pocos números
    return {"t": _va(s.segundos_texto, pide)}


@router.get("/salida/{ident}")
def salida(ident: int):
    return _va(s.salida, ident)
