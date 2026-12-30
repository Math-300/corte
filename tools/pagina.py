"""Arma la página del panel. Uso: python3 -I tools/pagina.py <salida.html>   un solo HTML con datos de muestra, sin servidor
                                    python3 -I tools/pagina.py --plugin corte/web/: lo mismo en archivos sueltos, para Hermes
Necesita FUENTE_BLOOD: la carpeta con el código de Blood 0.0.26 (de ahí salen los JS de `ui`).
Lleva el módulo en Blood, las dos letras del motor y el adaptador oficial `ui.web` tal cual viene."""
import base64, json, os, pathlib, re, sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
TALLER = pathlib.Path(os.environ.get('TALLER') or pathlib.Path.home() / '.cache/corte-taller')
WEB = pathlib.Path(os.environ.get('FUENTE_BLOOD') or TALLER / 'fuente-blood') / 'pkg/ui'
b64 = lambda p: base64.b64encode(pathlib.Path(p).read_bytes()).decode()
js = {n: (WEB / 'web/js' / f'{n}.js').read_text() for n in ('abi', 'trap', 'editor', 'render', 'window', 'host')}
# La pantalla se escribe con la misma fuente con la que se mide.
assert js['render'].count('system-ui,sans-serif') == 5
js['render'] = js['render'].replace('system-ui,sans-serif', 'Mesa,system-ui,sans-serif')
js['puente'] = (RAIZ / 'panel/web/puente.js').read_text()
usa = {n: set(re.findall(r"from '\./(\w+)\.js'", t)) for n, t in js.items()}
orden = []
while len(orden) < len(js):
    listos = [n for n in js if n not in orden and usa[n] <= set(orden)]
    assert listos, f'dependencias en círculo o sin incluir: {usa}'
    orden += listos
archivos = {'surface.wasm': b64(RAIZ / 'salida/panel.wasm')}
for n in sorted(set(re.findall(r"load\('([^']+)'\)", js['render'] + js['host'])) - {'surface.wasm'}):
    archivos[n] = b64(next(WEB.parent.rglob(pathlib.Path(n).name)))
datos = {'js': js, 'orden': orden, 'archivos': archivos, 'letras': [b64(RAIZ / 'fuentes' / f) for f in ('Bricolage.ttf', 'InstrumentSerif-Italic.ttf')]}
html = '''<!doctype html>
<html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Mesa de edición</title>
<style>
html,body{margin:0;height:100%;background:#1e2022;overflow:hidden}
#surface{position:relative;width:100vw;height:100vh;touch-action:none}
#surface canvas{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
#back{z-index:0}#huecos{position:fixed;inset:0;z-index:2;pointer-events:none;overflow:hidden}#huecos canvas{position:absolute}
#labels{z-index:1}#access{position:absolute;inset:0;z-index:3}#overlay{z-index:4}#overlay-labels{z-index:5}#access-overlay{z-index:6}
#access input,#access-overlay input{font-family:Mesa,system-ui,sans-serif!important}
#surface input::placeholder{color:#b4b9bd;opacity:1}
#error{position:fixed;inset:auto 16px 16px;z-index:9;color:#ff8a70;font:14px/1.5 system-ui;white-space:pre-wrap}
</style>
<div id="huecos"></div>
<div id="surface" data-capture-scroll="true"><canvas id="back"></canvas><canvas id="labels"></canvas><div id="access"></div></div>
<div id="error" hidden></div><div id="status" hidden></div>
__DATOS__<script>
(async () => {
  __TRAE__
  const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0))
  const pide = window.fetch.bind(window)
  window.fetch = (r, o) => { const n = String(r?.url ?? r).split('/').pop(), k = Object.keys(d.archivos).find(a => a.split('/').pop() === n); return k ? Promise.resolve(new Response(bytes(d.archivos[k]))) : pide(r, o) }
  const letra = new FontFace('Mesa', bytes(d.letras[0]), { weight: '200 800' })
  document.fonts.add(await letra.load())
  const urls = {}
  for (const n of d.orden) urls[n] = URL.createObjectURL(new Blob([d.js[n].replace(/from '\\.\\/(\\w+)\\.js'/g, (_, m) => `from '${urls[m]}'`)], { type: 'text/javascript' }))
  const { engancha, estado } = await import(urls.puente)
  const abre = WebAssembly.instantiate
  WebAssembly.instantiate = async (b, i) => { const r = await abre.call(WebAssembly, b, i); return { module: r.module, instance: { exports: engancha(r.instance.exports, d.letras.map(bytes), __VIVA__) } } }
  window.panel = estado
  await import(urls.host)
  __ENCHUFA__
})().catch(x => { const e = document.getElementById('error'); e.hidden = false; e.textContent = x.stack ?? String(x) })
</script></html>'''

SOLA = {
    '__DATOS__': '<script type="application/json" id="datos">' + json.dumps(datos).replace('</', '<\\/') + '</script>\n',
    '__TRAE__': "const d = JSON.parse(document.getElementById('datos').textContent)",
    '__ENCHUFA__': '',
    '__VIVA__': 'false',
}
# Dentro de Hermes el marco está aislado: lo pesado y cada pedido llegan por mensajes de la ventana que lo abrió.
MARCO = {
    '__DATOS__': '',
    '__TRAE__': """const espera = new Map()
  let n = 0, abre2
  const d = await new Promise(si => {
    abre2 = si
    addEventListener('message', ev => {
      const m = ev.data
      if (ev.source !== parent || !m || m.type !== 'corte') return
      if (m.datos) return abre2(m.datos)
      const e = espera.get(m.n)
      if (!e) return
      espera.delete(m.n)
      m.mal === undefined ? e.si(m.t) : e.no(Error(m.mal))
    })
    parent.postMessage({ type: 'corte', listo: true }, '*')
  })
  const lleva = va => t => new Promise((si, no) => { espera.set(++n, { si, no }); parent.postMessage({ type: 'corte', n, va, t }, '*') })""",
    '__ENCHUFA__': """const nota = document.getElementById('error')
  const { enchufa } = await import(urls.puente)
  enchufa(lleva('mesa'), async id => parent.postMessage({ type: 'corte', baja: id }, '*'), t => { nota.hidden = !t; nota.textContent = t }, lleva('segundos'))""",
    '__VIVA__': 'true',
}
def arma(con):
    t = html
    for k, v in con.items(): t = t.replace(k, v)
    return t
if sys.argv[1] == '--plugin':
    web = RAIZ / 'corte/web'
    (web / 'js').mkdir(parents=True, exist_ok=True)
    for n, t in js.items(): (web / 'js' / f'{n}.js').write_text(t)
    (web / 'pagina.html').write_text(arma(MARCO))
    (web / 'panel.wasm').write_bytes((RAIZ / 'salida/panel.wasm').read_bytes())
    # Las mismas letras para el panel y para el programa, que las busca en ../fuentes; cada una con su licencia.
    (RAIZ / 'corte/fuentes').mkdir(exist_ok=True)
    for n in ('Bricolage.ttf', 'Bricolage-OFL.txt', 'InstrumentSerif-Italic.ttf', 'InstrumentSerif-OFL.txt'):
        (RAIZ / 'corte/fuentes' / n).write_bytes((RAIZ / 'fuentes' / n).read_bytes())
    print(web, 'orden', orden, 'archivos', list(archivos))
else:
    pathlib.Path(sys.argv[1]).write_text(arma(SOLA))
    print(sys.argv[1], round(pathlib.Path(sys.argv[1]).stat().st_size / 1e6, 1), 'MB; orden', orden, 'archivos', list(archivos))
