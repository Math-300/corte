"""Recorre el plugin como dos agentes y una persona, con las herramientas de verdad y sin red.

Uso: <python de Hermes> -I tools/plugin_prueba.py <raíz de hermes-agent> <carpeta vacía> <grabación> <palabras.json>
"""
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

hermes, casa, toma, palabras = sys.argv[1], Path(sys.argv[2]).resolve(), str(Path(sys.argv[3]).resolve()), str(Path(sys.argv[4]).resolve())
sys.path.insert(0, hermes)
os.environ["CORTE_CARPETA"] = str(casa)
os.environ["LLAVE_QUE_NO_DEBE_PASAR"] = "secreto-de-prueba"
RAIZ = Path(__file__).resolve().parent.parent / "corte"
spec = importlib.util.spec_from_file_location("corte_plugin", RAIZ / "__init__.py", submodule_search_locations=[str(RAIZ)])
plugin = importlib.util.module_from_spec(spec)
sys.modules["corte_plugin"] = plugin
spec.loader.exec_module(plugin)

from hermes_sdk.testing import FakePolicy, FakeServices, TestHost

SECRETO = str(casa / "no-se-lee.mp4")
Path(SECRETO).write_bytes(b"x")
Path(SECRETO).chmod(0o600)
SECRETO = str(Path(SECRETO).resolve())
assert plugin.s.sirve()
host = TestHost(plugin.plugin, plugin_id="corte", services=FakeServices(profile_home=casa, policy=FakePolicy(denied_reads={SECRETO}))).__enter__()


def usa(quien, herramienta, **a):
    t = host.call_tool(herramienta, a, conversation_id=quien)
    assert isinstance(t, str) and "secreto-de-prueba" not in t, t
    return json.loads(t)


def rechaza(dice, herramienta, **a):
    """Hermes no deja pasar argumentos que no cumplen lo declarado: la herramienta ni se entera."""
    try:
        t = host.call_tool(herramienta, a, conversation_id="ana")
    except Exception as e:
        assert type(e).__name__ == "ArgumentError" and dice in f"{e} {vars(e)}", (type(e), e, vars(e))
        return
    raise AssertionError(t)


def bien(quien, herramienta, **a):
    r = usa(quien, herramienta, **a)
    assert r["bien"], (herramienta, a.get("orden"), r)
    return r


def mal(dice, quien, herramienta, **a):
    r = usa(quien, herramienta, **a)
    assert not r["bien"] and dice in r["dice"], (dice, r)


mal("no existe", "ana", "corte_mesa", orden="encarga", nombre="x", pide="y", toma="/no/hay.mp4")
mal("ruta completa", "ana", "corte_mesa", orden="encarga", nombre="x", pide="y", toma="clips/a.mp4")
rechaza("orden", "corte_mesa", orden="hecho", id=0)
mal("Read denied", "ana", "corte_mesa", orden="encarga", nombre="x", pide="y", toma=SECRETO)
mal("Read denied", "ana", "corte_prepara", grabacion=SECRETO)
mal("Read denied", "ana", "corte_mide", video=SECRETO)
mal("Read denied", "ana", "corte_escribe", id=0, version=0, plan={"escenas": [{"toma": SECRETO}]})
mal("ruta completa", "ana", "corte_escribe", id=0, version=0, plan={"escenas": [{"toma": "../../no-se-lee.mp4"}]})
(casa / "enlace.mp4").symlink_to(SECRETO)
mal("Read denied", "ana", "corte_escribe", id=0, version=0, plan={"escenas": [{"toma": str(casa / "enlace.mp4")}]})
(casa / "enlace.mp4").unlink()
mal("DEEPGRAM_API_KEY", "ana", "corte_prepara", grabacion=toma)

bien("ana", "corte_mesa", orden="encarga", nombre="Cobros: ¿pena?", pide="Que quede ágil y sin silencios", toma=toma)
r = bien("ana", "corte_mesa", orden="toma")
ident = r["video"]["id"]
print("1. tomado:", r.get("dice"), "| editor", r.get("editor"))

listo = bien("ana", "corte_prepara", grabacion=toma, palabras=palabras, estilo="cobalto")
print("2. armado:", len(listo["plan"]["escenas"]), "escenas;", len(listo["quitado"].splitlines()), "avisos de lo quitado")
plan = listo["plan"]
acostada = plan["escenas"][0].get("encuadre") == "entero"
assert acostada == ("encuadre" in listo) and "horizontal" not in listo["quitado"], listo.get("encuadre")
if acostada:
    assert Path(listo["encuadre"]["foto"]).stat().st_size > 50_000
print("2b. encuadre:", listo.get("encuadre", {}).get("foto", "la grabación ya viene de pie"))
de = plan["escenas"][0]["desde"]
trozo = bien("ana", "corte_prepara", grabacion=toma, palabras=palabras, tramo=[de, de + 3])["dice"].splitlines()
assert 2 <= len(trozo) < 40 and all(x.split()[0].count("-") == 1 for x in trozo), trozo
mal("[desde, hasta]", "ana", "corte_prepara", grabacion=toma, palabras=palabras, tramo=[3, 1])
print("2c. palabra por palabra:", " / ".join(trozo[:3]))
r = bien("ana", "corte_escribe", id=ident, version=0, plan=plan, oficio="montaje", que="Quité silencios y muletillas")
print("3. escrito: versión", r["version"], "avisos:", [x["que"] for x in r["avisos"]])
assert not [x for x in r["avisos"] if x.get("falta")], r["avisos"]
mal("", "ana", "corte_escribe", id=ident, version=0, plan=plan, que="con una versión vieja")
rechaza("no es JSON", "corte_escribe", id=ident, version=1, plan="{hola")

dura = sum(e["dura"] for e in plan["escenas"])
fotos = bien("ana", "corte_cuadro", id=ident, segundos=[0, dura / 2, dura - 0.2])["fotos"]
assert all(Path(f).stat().st_size > 10_000 for f in fotos)
print("4. fotos:", *fotos)
# La voz sigue debajo de una pieza que tapa la imagen, y la hoja lo cuenta.
assert listo["dice"].count("\n") > 5, listo["dice"][:300]
hoja = bien("ana", "corte_cuadro", id=ident)
assert len(hoja["escenas"].splitlines()) == len(plan["escenas"]) and "se oye" in hoja["escenas"], hoja
assert all(Path(f).stat().st_size > 50_000 for f in hoja["fotos"])
assert hoja["escenas"].count(" · grabación ") == len(plan["escenas"]), hoja["escenas"]
print("4b. hoja:", *hoja["fotos"], "\n" + hoja["escenas"])
una = bien("ana", "corte_cuadro", id=ident, escena=2)
assert len(una["momentos"].splitlines()) == 10 and Path(una["fotos"][0]).stat().st_size > 50_000, una
va = next(v["va"] for v in bien("ana", "corte_mesa", orden="ver")["videos"] if v["id"] == ident)
assert va == "Mirando la escena 2", va
mal("de la escena 1 a la", "ana", "corte_cuadro", id=ident, escena=99)
print("4c. una escena en diez momentos:", *una["fotos"])

bien("persona", "corte_mesa", orden="corrige", id=ident, que="La primera frase más grande")
r = usa("ana", "corte_mesa", orden="entrega", id=ident)
assert not r["bien"] and "más grande" in json.dumps(r, ensure_ascii=False), r
print("5. pedido de la persona visto antes de entregar:", r.get("dice"))
plan["escenas"][0]["subtitulo"] = "gigante"
r = bien("ana", "corte_escribe", id=ident, version=1, plan=plan, oficio="subtitulos", que="Primera frase en gigante")
bien("ana", "corte_mesa", orden="entrega", id=ident)

r = bien("beto", "corte_mesa", orden="toma")
assert r["video"]["id"] == ident, r
bien("beto", "corte_mesa", orden="entrega", id=ident)
bien("persona", "corte_mesa", orden="aprueba", id=ident)
ini = time.time()
while time.time() - ini < 600:
    v = next(x for x in bien("ana", "corte_mesa", orden="ver")["videos"] if x["id"] == ident)
    if v.get("salida") or v["estado"] == "Atascado":
        break
    time.sleep(2)
assert v.get("salida"), v
s = sys.modules["corte_plugin.servicio"]
final = s.salida(ident)
print(f"6. MP4 en {time.time() - ini:.0f} s para {dura:.1f} s de video:", final)
modos = {oct(p.stat().st_mode & 0o777) for p in [casa / "voces", casa / "cuadros"]}
assert modos == {"0o700"}, modos
v = s.vitrina("menta")
assert len(v["fotos"]) == 2 and all(Path(f).stat().st_size > 50_000 for f in v["fotos"]) and "15 " in v["numeros"], v
piezas = next(x.split()[1:] for x in s.corre("catalogo").stdout.splitlines() if x.startswith("piezas:"))
assert all(f" {p}" in f" {v['numeros']}" for p in piezas), "falta una pieza en la vitrina"
try:
    s.vitrina("../fuera"); raise AssertionError("aceptó un estilo que no existe")
except s.Falla:
    pass
print("7b. la vitrina enseña todas las piezas y subtítulos", *v["fotos"])
hijo = subprocess.run([str(s.CORTE), "catalogo"], env=s._entorno(), capture_output=True, text=True, check=True)
assert "LLAVE" not in " ".join(s._entorno()) and hijo.stdout

# --- Lo que no puede pasar, porque aquí hay grabaciones de personas.
# El panel entra por su puerta de verdad (plugin_api.py), como lo haría un navegador.
from fastapi import FastAPI
from fastapi.testclient import TestClient
spec = importlib.util.spec_from_file_location("corte_puerta", RAIZ / "dashboard" / "plugin_api.py")
puerta = importlib.util.module_from_spec(spec)
spec.loader.exec_module(puerta)
app = FastAPI()
app.include_router(puerta.router)
web = TestClient(app)


def panel(puerta_, **pide):
    r = web.post(puerta_, json=pide)
    assert "secreto-de-prueba" not in r.text
    if r.status_code != 200:
        return r.status_code, r.text
    d = r.json()
    return 200, json.loads(d["t"]) if isinstance(d, dict) and "t" in d else d


ajeno = casa / "ajeno.mp4"
os.link(toma, ajeno) if os.stat(toma).st_dev == casa.stat().st_dev else ajeno.write_bytes(Path(toma).read_bytes())
_, d = panel("/segundos", ruta=str(ajeno), segs=[0, 1])
assert not d.get("segundos") and "no está en la mesa" in d.get("falla", ""), d
_, d = panel("/segundos", ruta="/etc/passwd", segs=[0])
assert "no está en la mesa" in d.get("falla", ""), d
_, d = panel("/segundos", ruta=toma, segs=[0, 1])
assert not d.get("falla"), d
print("7. el panel solo ve lo que está en la mesa")

_, d = panel("/mesa", orden="encarga", nombre="x", toma=str(ajeno))
assert not d["bien"], d
va = bien("ana", "corte_mesa", orden="abre", id=ident)["video"]["version"]
for campo, valor in (("palabras", "/dev/zero"), ("toma", str(ajeno))):
    otro = json.loads(json.dumps(plan))
    if campo == "toma":
        otro["escenas"][0]["toma"] = valor
    else:
        otro[campo] = valor
    ini = time.time()
    _, d = panel("/mesa", orden="escribe", id=ident, version=va, plan=otro)
    assert not d["bien"] and valor in d["dice"], d
    assert time.time() - ini < 5
# Un agente sí puede cambiar de archivo, pero /dev/zero no es un archivo de palabras.
mal("no existe /dev/zero", "ana", "corte_escribe", id=ident, version=va, plan={**plan, "palabras": "/dev/zero"}, que="x")
r = usa("ana", "corte_escribe", id=ident, version=va, plan={**plan, "palabras": __file__}, que="x")
assert not r["bien"] and r["dice"].startswith("palabras «") and "no se entiende" in r["dice"], r
for mala in ("hecho", "hace", "toma"):
    assert panel("/mesa", orden=mala, id=ident)[0] == 400
assert panel("/mesa", orden="encarga", nombre="a" * 3_000_000)[0] == 413
assert panel("/segundos", ruta=toma, segs=list(range(100_000)))[0] == 413
_, d = panel("/mesa", orden="encarga", nombre="a" * 5000)
assert not d["bien"], d
print("8. el panel no trae archivos nuevos, y nada enorme entra")

for nombre in ("llaves.env", "llaves.m4v", "llaves.mp4"):
    f = casa / nombre
    f.write_text("CLAVE=no-debe-salir\n" * 500)
    r = s.corre("palabras", f, casa / "sale.json", DEEPGRAM_API_KEY="falsa")
    assert r.returncode and "eepgram" not in r.stderr + r.stdout and not (casa / "sale.json").exists(), (nombre, r.stderr, r.stdout)
print("9. lo que no es un video no sale del equipo")

for f in casa.rglob("*"):
    if f.is_file() and f != ajeno and not f.name.startswith("llaves"):
        assert f.stat().st_mode & 0o077 == 0, (f, oct(f.stat().st_mode))

# Retirar borra lo hecho, y no toca la grabación ni lo de los demás videos.
bien("ana", "corte_mesa", orden="encarga", nombre="Otro", pide="con la misma grabación", toma=toma)
voz = casa / "voces" / f"{s._marca(Path(toma))}.json"
voz.write_text("{}")
(casa / "copias" / "pide.json").write_text(json.dumps({"ruta": toma, "segs": []}))
mal("quién lo pidió", "ana", "corte_mesa", orden="retira", id=ident)
_, d = panel("/mesa", orden="retira", id=ident)
assert d["bien"], d
quedan = [x for sub in ("planes", "cuadros", "videos") for x in (casa / sub).glob(f"{ident}-*")]
assert not quedan and not Path(final["ruta"]).exists(), quedan
assert voz.exists() and Path(toma).is_file(), "el otro video todavía usa esa grabación"
otro = max(x["id"] for x in bien("ana", "corte_mesa", orden="ver")["videos"])
assert panel("/mesa", orden="retira", id=otro)[1]["bien"]
for _ in range(100):
    if not voz.exists() and not list((casa / "copias").glob("*/")):
        break
    time.sleep(0.3)
assert not voz.exists() and not list((casa / "copias").glob("*/")), list((casa / "copias").iterdir())
assert not list((casa / "voces").glob("*.jpg")), "la foto de encuadre trae a la persona"
guardado = "".join(x.read_text() for x in (casa / "mesa.json", *casa.glob("*.log"), *(casa / "copias").glob("*.json")))
assert "Cobros" not in guardado and toma not in guardado and Path(toma).is_file(), guardado[:600]
print("10. retirar borra versiones, fotos, MP4, copias y voz; la grabación sigue")
print("TODO BIEN")
