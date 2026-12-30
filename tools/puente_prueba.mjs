// Con la sala quieta, cada respuesta de la mesa tiene que mover el panel. Uso: node tools/puente_prueba.mjs
import assert from 'node:assert/strict'
import { engancha, enchufa } from '../panel/web/puente.js'

const pasos = [], oyen = {}, memoria = { buffer: new ArrayBuffer(1 << 20) }
globalThis.PointerEvent = class { constructor(type, o) { Object.assign(this, o, { type }) } }
const surface = { dispatchEvent: ev => pasos.push(ev), addEventListener: (t, f) => { oyen[t] = f } }
globalThis.document = { hidden: false, getElementById: () => surface }
globalThis.addEventListener = (t, f) => { oyen[t] = f }
globalThis.requestAnimationFrame = () => 1
const vueltas = []
globalThis.setInterval = f => { vueltas.push(f) }

let viva, llegaron = 0
const e = engancha({
  memory: memoria, blood_alloc: () => 64, blood_free() {}, open_surface: () => 7,
  panel_letras: (...a) => { viva = a[5]; return 1 },
  panel_llega: () => { llegaron++; return 1 }, panel_sale: () => 0, panel_visto: () => 0, panel_falta: () => 0,
}, [new Uint8Array(4), new Uint8Array(4)], true)
e.open_surface(100, 100, 0)
assert.equal(viva, 1, 'dentro de Hermes se arranca sin videos de muestra')

enchufa(async () => JSON.stringify({ bien: true, mesa: {} }), () => {}, t => assert.equal(t, ''), null)
const vuelta = vueltas.at(-1)
await vuelta()
assert.equal(llegaron, 1)
assert.deepEqual(pasos.map(p => [p.type, p.clientX, p.isPrimary]), [['pointermove', -1, true]], 'sin puntero, despierta desde fuera de la mesa')

// En medio de un arrastre se repite el mismo dedo en el mismo sitio: ni lo suelta ni lo mueve.
oyen.pointermove({ isTrusted: true, isPrimary: true, clientX: 40, clientY: 50, pointerId: 9 })
oyen.pointermove({ isTrusted: false, isPrimary: true, clientX: 1, clientY: 1, pointerId: 2 })
await new Promise(r => setTimeout(r, 1600))
await vuelta()
const p = pasos.at(-1)
assert.deepEqual([pasos.length, p.clientX, p.clientY, p.pointerId], [2, 40, 50, 9])
console.log('puente: TODO BIEN')
