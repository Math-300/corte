"""Corte para agentes: las herramientas con las que un agente de Hermes toma un video de la fila, lo edita y lo entrega."""
import json
from functools import wraps
from typing import Annotated, Any, Literal

from hermes_sdk import Plugin, ToolCall
from pydantic import BeforeValidator, Field

from . import servicio as s

Oficio = Literal["guion", "montaje", "subtitulos", "sonido", "color", "revision"]
Orden = Literal["ver", "encarga", "toma", "abre", "avisa", "entrega", "devuelve", "corrige", "aprueba", "vuelve", "primero", "retira", "cupo", "pausa"]

plugin = Plugin()
plugin.skill("editar", "skills/editar/SKILL.md", "Use when editing a video with Corte: piezas, reglas, grabaciones y flujo de la mesa.")


def _herramienta(icono):
    """Toda herramienta contesta JSON; una falla con arreglo llega con su explicación."""
    def declara(hace):
        @wraps(hace)
        def corre(ctx, **a):
            try:
                s.casa_de(ctx.services.profile_home)
                return json.dumps(hace(ctx, **a), ensure_ascii=False)
            except s.Falla as e:
                return json.dumps({"bien": False, "dice": str(e)}, ensure_ascii=False)
        return plugin.tool(corre, available=s.sirve, toolset="corte", emoji=icono)
    return declara


def _quien(ctx) -> str:
    # La conversación conserva su identidad al compactarse; la sesión no.
    return str(ctx.conversation_id or ctx.session_id or ctx.task_id or "agente")


def _lee(ctx, ruta: str) -> str:
    """La ruta completa de un archivo que Hermes le deja leer a este agente."""
    p = str(s.grabacion(ruta))
    if no := ctx.services.policy.check_read(p):
        raise s.Falla(no)
    return p


def _corto(r: dict) -> dict:
    """Lo mismo que dijo la mesa, sin el diario entero ni los estados de todos los videos."""
    if video := r.get("video"):
        video["diario"] = [{k: n.get(k) for k in ("quien", "oficio", "escena", "que")} for n in (video.get("diario") or [])[-6:]]
        video.get("plan", {}).pop("dichas", None)
        for e in video.get("plan", {}).get("escenas", []):
            e.pop("horas", None)
    if m := r.pop("mesa", None):
        fichas = {f["id"]: f for f in m["fila"]["fichas"]}
        r["cupo"], r["pausa"] = m["fila"]["cupo"], m["fila"]["pausa"]
        r["videos"] = [{"id": v["id"], "nombre": v["nombre"], "estado": fichas.get(v["id"], {}).get("estado"), "version": v["version"],
                        "hecho": v["hecho"], "salida": v["salida"], "va": v["va"]} for v in m["videos"] if not v.get("retirado")]
    return {k: v for k, v in r.items() if v not in (None, "", False) or k == "bien"}


def _cuenta(ctx, que: str, escena: int = 0, oficio: str = "", ident: int | None = None) -> None:
    """Lo que está haciendo, para que la persona lo vea en el panel sin que el agente se acuerde de avisar."""
    try:
        s.mesa({"orden": "mira", "quien": _quien(ctx), "que": que, "escena": escena, "oficio": oficio, **({} if ident is None else {"id": ident})})
    except s.Falla:
        pass  # Es solo para mostrar: si no se puede contar, el trabajo sigue.


def _plan(x):
    if not isinstance(x, str):
        return x
    try:
        return json.loads(x)
    except ValueError as e:
        raise ValueError(f"el plan no es JSON: {e}") from e


@_herramienta("🎬")
def corte_mesa(ctx: ToolCall, orden: Orden, id: int | None = None, nombre: str | None = None,
               pide: Annotated[str | None, Field(description="Qué quiere la persona en ese video")] = None,
               toma: Annotated[str | None, Field(description="Ruta completa de la grabación, si el video sale de una")] = None,
               oficio: Oficio | None = None, escena: int | None = None, que: str | None = None, n: int | None = None) -> str:
    """Mesa compartida de edición de video. Órdenes: «ver» (la fila), «encarga» (nombre, pide, toma) pone un video en la fila, «toma» le da a usted el siguiente trabajo, «abre» (id) lo lee completo, «avisa» (id, oficio, escena, que) cuenta qué hace, «entrega» (id) lo termina, «devuelve» (id, que) si al revisar está mal, «corrige» (id, que) pide un cambio, «vuelve» (id, n) recupera una versión, «primero», «cupo» (n) y «pausa» (n 1 o 0). «retira» (id, que) borra el video con todas sus versiones y copias, no la grabación: solo si la persona lo pidió. «aprueba» (id) manda hacer el MP4: solo cuando la persona ya dio el visto bueno. Antes de editar, cargue la skill corte:editar."""
    p = {"id": id, "nombre": nombre, "pide": pide, "oficio": oficio, "escena": escena, "que": que, "n": n,
         "toma": _lee(ctx, toma) if toma else None}
    r = s.mesa({**{k: v for k, v in p.items() if v is not None}, "orden": orden, "quien": _quien(ctx)})
    if r.get("editor"):
        r["nota"] = f"En la mesa usted aparece como «{r['editor']}»."
    return _corto(r)


@_herramienta("✂️")
def corte_escribe(ctx: ToolCall, id: int, version: int,
                  plan: Annotated[dict[str, Any], BeforeValidator(_plan), Field(description="Plan completo: estilo, escenas, subtitulo, lugar, palabras, sonido")],
                  oficio: Oficio | None = None, escena: int = 0,
                  que: Annotated[str, Field(description="Qué cambió, en una frase")] = "") -> str:
    """Guarda el plan de un video que usted tomó. `version` es la que leyó; si otro lo cambió entretanto no se pisa y se lo dice. Devuelve lo que dicen las reglas de edición: con faltas no se puede entregar."""
    escenas = plan.get("escenas")
    # El permiso se pregunta por el archivo de verdad, y es ése el que queda en el plan: ni rutas a medias ni enlaces.
    for donde, k in [(plan, "palabras"), *((e, "toma") for e in (escenas if isinstance(escenas, list) else []) if isinstance(e, dict))]:
        if donde.get(k) and isinstance(donde[k], str):
            donde[k] = _lee(ctx, donde[k])
    r = s.mesa({"orden": "escribe", "quien": _quien(ctx), "id": id, "version": version, "plan": plan,
                "oficio": oficio or "", "escena": escena, "que": que})
    # El plan lo acaba de escribir él: se le devuelve la versión y lo que dicen las reglas, no el plan otra vez.
    if r.get("bien") and (v := r.pop("video", None)):
        r["version"], r["avisos"] = v["version"], v.get("avisos") or []
        r["dura"], r["empieza"] = s.tiempos(v["plan"])
    return _corto(r)


@_herramienta("🎙️")
def corte_prepara(ctx: ToolCall, grabacion: Annotated[str, Field(description="Ruta completa del MP4 o MOV")], estilo: str = "",
                  palabras: Annotated[str, Field(description="Opcional: archivo de palabras ya hecho, para no usar la red")] = "",
                  tramo: Annotated[list[float], Field(description="Opcional, [desde, hasta] en segundos: da solo las palabras de ese trozo, una por una")] = []) -> str:
    """De una grabación de una persona hablando saca un plan ya montado: pasa la voz a palabras con su hora y quita silencios, muletillas y tomas repetidas. En `dice` viene todo lo hablado con su segundo, para elegir el gancho y saber dónde va cada pieza. Si la grabación es horizontal, `encuadre` trae una foto para elegir cómo se recorta. Con `tramo` no arma nada: da ese trozo palabra por palabra, para cortar dentro de una frase. La voz (no la imagen) se envía a Deepgram, una sola vez por grabación. No lo guarda: revíselo y escríbalo con corte_escribe."""
    llave = (ctx.services.secrets.get("DEEPGRAM_API_KEY") or "").strip()
    grabacion, palabras = _lee(ctx, grabacion), _lee(ctx, palabras) if palabras else ""
    if tramo:
        if len(tramo) != 2 or tramo[0] >= tramo[1]:
            raise s.Falla("tramo son dos segundos de la grabación, [desde, hasta]")
        _cuenta(ctx, "Buscando la palabra exacta para cortar", oficio="montaje")
        return {"bien": True, **s.tramo(grabacion, llave, palabras, *tramo)}
    _cuenta(ctx, "Escuchando la grabación", oficio="guion")
    return {"bien": True, **s.prepara(grabacion, estilo, llave, palabras)}


@_herramienta("🖼️")
def corte_cuadro(ctx: ToolCall, id: int, segundos: Annotated[list[float], Field(description="Segundos del video, no de la grabación. Vacío: la hoja con todas las escenas")] = [],
                 escena: Annotated[int, Field(description="El número que tiene en la hoja, desde 1: esa escena en diez momentos")] = 0) -> str:
    """Cómo se ve el video, sin hacerlo entero. Sin `segundos` da la hoja: todas las escenas numeradas en una imagen y lo que se oye en cada una. Con `escena` da esa escena en diez momentos, del primer cuadro al último: para ver cuándo entra cada cosa. Con `segundos` (hasta 6) da esas fotos a tamaño real. Mírelas con vision_analyze antes de entregar."""
    v = s.mesa({"orden": "abre", "id": id, "quien": _quien(ctx)})
    if not v.get("bien"):
        return _corto(v)
    version = v["video"]["version"]
    _cuenta(ctx, f"Mirando la escena {escena}" if escena else "Mirando de cerca" if segundos else "Mirando todo el video", escena, ident=id)
    if escena:
        return {"bien": True, "version": version, **s.momentos(id, version, escena)}
    return {"bien": True, "version": version, **({"fotos": s.cuadros(id, version, segundos)} if segundos else s.hojas(id, version))}


@_herramienta("📐")
def corte_mide(ctx: ToolCall, video: Annotated[str, Field(description="Ruta completa del MP4")]) -> str:
    """Analiza un video ajeno de hasta 4 minutos: cortes, ritmo, colores y golpes de sonido, para aprender de su estilo."""
    video = _lee(ctx, video)
    _cuenta(ctx, "Estudiando otro video")
    return {"bien": True, **s.mide(video)}


@_herramienta("🗂️")
def corte_catalogo(ctx: ToolCall, estilo: str = "") -> str:
    """Las piezas, estilos, entradas, subtítulos y sonidos que existen. Con `estilo` da además fotos de cada pieza y cada subtítulo en ese estilo: mírelas con vision_analyze antes de elegir."""
    _cuenta(ctx, f"Viendo las piezas en {estilo}" if estilo else "Eligiendo las piezas")
    return {"bien": True, "catalogo": s.corre("catalogo").stdout, **(s.vitrina(estilo) if estilo else {})}
