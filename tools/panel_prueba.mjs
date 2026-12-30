// Abre el panel compilado, vacío y con videos, y toca toda la pantalla en varios tamaños: nada puede tumbarlo.
// Uso: node tools/panel_prueba.mjs <panel.wasm> [mesa.json: respuesta de «ver» con videos]
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const aqui = new URL('..', import.meta.url)
const modulo = await WebAssembly.compile(readFileSync(process.argv[2]))
const letras = ['Bricolage.ttf', 'InstrumentSerif-Italic.ttf'].map(f => new Uint8Array(readFileSync(new URL(`corte/fuentes/${f}`, aqui))))
const VACIA = JSON.stringify({ bien: true, mesa: { rev: 0, videos: [], editores: [], fila: { fichas: [], editores: 0, cupo: 5 } } })
// Un video esperando turno, tal como lo cuenta la mesa.
const UNO = JSON.stringify({ bien: true, mesa: { rev: 3, videos: [{ id: 0, nombre: 'Panadería', plan: { estilo: 'cobalto', escenas: [] } }], editores: [], fila: { fichas: [{ id: 0, estado: 'EnFila', editor: 999999, hizo: 999999, latido: 0, intentos: 0 }], editores: 0, cupo: 5 } } })
const EV = { nada: 0, tamaño: 2, mueve: 3, baja: 4, sube: 5, rueda: 6, tecla: 7 }

async function abre(viva) {
  const { exports: e } = await WebAssembly.instantiate(modulo, {})
  const pon = b => { const p = e.blood_alloc(b.length, 16) >>> 0; new Uint8Array(e.memory.buffer).set(b, p); return p }
  const s = e.open_surface(1232, 628, 0), cab = pon(new Uint8Array(4096))
  assert.equal(e.panel_letras(s, ...letras.flatMap(l => [pon(l), l.length]), viva ? 1 : 0), 1)
  let t = 1_000_000_000n
  return {
    paso(que = 0, a = 0, b = 0) { t += 40_000_000n; return e.step_surface(s, t, que, 0, Math.round(a), Math.round(b), cab, 1024) },
    llega(texto) { const b = new TextEncoder().encode(texto); return e.panel_llega(s, pon(b), b.length) },
    visto: () => e.panel_visto(s),
    dice() { const n = new DataView(e.memory.buffer).getUint32(cab + 40, true), p = e.blood_alloc(n + 1, 16) >>> 0; e.read_surface_text(s, p, n); return new TextDecoder().decode(new Uint8Array(e.memory.buffer, p, n)) },
    imagenes: () => new DataView(e.memory.buffer).getUint32(cab + 32, true),
    corridas: () => new DataView(e.memory.buffer).getUint32(cab + 20, true),
  }
}

// Azar con semilla: si algún día cae, cae igual en la siguiente corrida.
let semilla = 20261229
const azar = n => { semilla = (Math.imul(semilla, 1103515245) + 12345) >>> 0; return (semilla >>> 8) % n }

async function martilla(nombre, viva, mesas, toques) {
  let hechos = 0
  for (const [w, h] of [[1232, 628], [1440, 900], [900, 560], [2200, 1200]]) {
    const p = await abre(viva), historia = []
    const da = (que, ...r) => { historia.push([que, ...r]); if (historia.length > 6) historia.shift(); return p.paso(EV[que], ...r) }
    try {
      da('nada'); da('tamaño', w * 16, h * 16)
      assert.ok(p.corridas() > 0, 'la pantalla sale sin letras')
      for (const m of mesas) {
        assert.equal(p.llega(m), 1, 'el panel no entendió a la mesa')
        da('mueve', -16, -16)
        assert.equal(p.visto(), JSON.parse(m).mesa.rev, 'la mesa llegó y el panel no la aplicó')
      }
      const toca = (x, y) => { da('mueve', x * 16, y * 16); da('baja', x * 16, y * 16); da('sube', x * 16, y * 16); hechos++ }
      // Primero toda la barra de arriba, que es donde están las vistas; luego al azar.
      for (let x = 20; x < w; x += 45) toca(x, 28)
      for (let i = 0; i < toques; i++) {
        toca(azar(w), azar(h))
        if (i % 7 === 0) da('rueda', 0, (azar(9) - 4) * 640)
        if (i % 11 === 0) da('tecla', [13, 27, 32, 9, 97][azar(5)], 0)
        if (i % 40 === 0 && mesas.length) p.llega(mesas[azar(mesas.length)])
      }
      da('nada')
    } catch (x) {
      throw Error(`${nombre} a ${w}x${h}: ${x.message}; lo último: ${JSON.stringify(historia)}`)
    }
  }
  console.log(`${nombre}: ${hechos} toques sin caerse`)
}

await martilla('sala vacía, antes de que conteste la mesa', true, [], 150)
await martilla('sala vacía', true, [VACIA], 150)
await martilla('un video en la fila', true, [UNO], 150)
await martilla('videos de muestra', false, [], 150)
// Lo que llega de la mesa tiene que verse, no solo no tumbar nada.
{
  const p = await abre(true)
  p.paso(EV.nada); p.paso(EV.tamaño, 1232 * 16, 628 * 16); p.llega(VACIA); p.paso(EV.mueve, -16, -16)
  assert.ok(p.dice().includes('Pida su primer video'), p.dice())
  p.llega(UNO); p.paso(EV.mueve, -16, -16)
  assert.ok(p.dice().includes('Panadería') && !p.dice().includes('Pida su primer video'), `llegó un video y la pantalla no lo muestra: ${p.dice()}`)
  console.log('un video nuevo se ve en la pantalla')
  assert.ok(!p.dice().includes('Bajar'), 'ofrece bajar un video que no está hecho')
  p.llega(UNO.replace('"rev":3', '"rev":4').replace('EnFila', 'Listo')); p.paso(EV.mueve, -16, -16)
  assert.ok(p.dice().includes('Bajar'), `un video listo no se puede bajar: ${p.dice()}`)
  console.log('un video listo ofrece bajarlo')
}
if (process.argv[3]) await martilla('mesa de verdad', true, [readFileSync(process.argv[3], 'utf8')], 300)
console.log('panel: TODO BIEN')
