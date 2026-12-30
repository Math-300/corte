// Lo único propio que no es Blood: pone en pantalla los cuadros y el sonido que calcula el motor.
// Se cuelga del adaptador oficial `ui.web` sin cambiarle nada: mira pasar las llamadas al módulo.
const HUECO = 64, N = 1080 * 1920 * 4, MUESTRAS = 48000 * 6
const lienzos = new Map()
let voces = new Set(), sigueVoz = 0, corteVoz = 0
let e, mesa, cuadro, muestras, visibles = [], pedido = 0, audio = null, sale = 0, pintados = 0, gasto = 0

// El adaptador solo da un paso cuando pasa algo en pantalla. Con todo quieto, lo que llega de afuera se quedaría esperando:
// se le repite el puntero donde ya estaba, que no cambia nada y lo hace mirar. Fuera de la mesa cuenta como «no está».
let puntero = { clientX: -1, clientY: -1, pointerId: 1 }
const donde = ev => { if (ev.isTrusted && ev.isPrimary) puntero = { clientX: ev.clientX, clientY: ev.clientY, pointerId: ev.pointerId } }
export function despierta() {
  document.getElementById('surface').dispatchEvent(new PointerEvent('pointermove', { ...puntero, isPrimary: true }))
}

export function engancha(exports, letras, viva) {
  e = exports
  const pon = b => { const p = e.blood_alloc(b.length, 16) >>> 0; new Uint8Array(e.memory.buffer).set(b, p); return p }
  return {
    ...e,
    open_surface(...a) {
      mesa = e.open_surface(...a)
      for (const t of ['pointerdown', 'pointermove', 'pointerup']) addEventListener(t, donde, true)
      document.getElementById('surface').addEventListener('pointerleave', ev => { if (ev.isTrusted) puntero = { clientX: -1, clientY: -1, pointerId: ev.pointerId } })
      cuadro = e.blood_alloc(N, 16) >>> 0
      muestras = e.blood_alloc(MUESTRAS * 4, 16) >>> 0
      const [g, s] = letras
      if (!e.panel_letras(mesa, pon(g), g.length, pon(s), s.length, viva ? 1 : 0)) throw Error('Las letras del motor no abrieron')
      return mesa
    },
    step_surface(...a) { const t0 = performance.now(), r = e.step_surface(...a); gasto += performance.now() - t0; suena(); habla(); pide(); return r },
    read_surface_surfaces(m, p, n) { const k = e.read_surface_surfaces(m, p, n); coloca(p >>> 0, k); return k },
  }
}

function coloca(p, k) {
  const d = new DataView(e.memory.buffer, p, k * HUECO)
  visibles = []
  for (let i = 0; i < k; i++) {
    const o = i * HUECO, f = j => d.getFloat32(o + j, true)
    if (!(d.getUint32(o + 4, true) & 1)) continue
    const [x, y, w, h, cx, cy, cw, ch] = [f(8), f(12), f(16), f(20), f(40), f(44), f(48), f(52)]
    visibles.push({ id: d.getUint32(o, true), x, y, w, h, arriba: Math.max(cy - y, 0), der: Math.max(x + w - cx - cw, 0), abajo: Math.max(y + h - cy - ch, 0), izq: Math.max(cx - x, 0) })
  }
  const estan = new Set(visibles.map(v => v.id))
  for (const [id, l] of lienzos) l.c.hidden = !estan.has(id)
}

const pide = () => { pedido ||= requestAnimationFrame(pinta) }

// Primero el video; después la miniatura que lleva más tiempo esperando, para que ninguna se quede quieta.
const turno = v => v.id === 1 ? -1 : lienzos.get(v.id)?.hora ?? 0
function pinta() {
  pedido = 0
  const capa = document.getElementById('huecos'), dpr = Math.min(devicePixelRatio || 1, 2), t0 = performance.now()
  let falta = false
  for (const v of [...visibles].sort((a, b) => turno(a) - turno(b))) {
    let l = lienzos.get(v.id)
    if (!l) { l = { c: document.createElement('canvas'), ver: -1, hora: 0, puesto: '' }; capa.append(l.c); lienzos.set(v.id, l) }
    l.c.hidden = false
    const puesto = [v.x, v.y, v.w, v.h, v.arriba, v.der, v.abajo, v.izq].join()
    if (l.puesto !== puesto) Object.assign(l.c.style, { left: `${v.x}px`, top: `${v.y}px`, width: `${v.w}px`, height: `${v.h}px`, clipPath: `inset(${v.arriba}px ${v.der}px ${v.abajo}px ${v.izq}px)`, borderRadius: v.w > 200 ? '12px' : v.w > 130 ? '11px' : v.w > 60 ? '8px' : '5px' })
    l.puesto = puesto
    const w = Math.round(v.w * dpr), h = Math.round(v.h * dpr), ver = e.panel_version(mesa, v.id)
    if (l.ver === ver && l.c.width === w && l.c.height === h) continue
    // Una miniatura en movimiento se ve bien a 15 por segundo; lo demás del tiempo es para la pantalla.
    if (performance.now() - t0 > 12 || (v.id >= 1000 && l.ver >= 0 && t0 - l.hora < 66)) { falta = true; continue }
    if (w * h * 4 > N) continue
    const n = e.panel_pinta(mesa, v.id, w, h, cuadro, N)
    if (l.c.width !== w || l.c.height !== h) { l.c.width = w; l.c.height = h }
    const x = l.c.getContext('2d')
    if (n) x.putImageData(new ImageData(new Uint8ClampedArray(e.memory.buffer, cuadro, n), w, h), 0, 0)
    else x.clearRect(0, 0, w, h)
    // Se mira después de pintar: puede haber quedado esperando parte de la grabación.
    l.ver = e.panel_version(mesa, v.id)
    l.hora = t0
    if (v.id === 1) pintados++
  }
  gasto += performance.now() - t0
  if (falta) pide()
}

// La mesa vive afuera. `lleva` manda un pedido y devuelve la respuesta, las dos en JSON; `baja` descarga un MP4 y `trae` pide segundos de grabación.
// Los pedidos van de a uno y en orden. Entre pedido y pedido se pregunta si hay algo nuevo.
const RITMO = 1500, SOLO = 6000
export function enchufa(lleva, baja, dice, trae) {
  const escribe = new TextEncoder(), lee = new TextDecoder()
  let hueco = 0, cabe = 0, ocupado = false, falla = 0, toca = 0, copiando = false
  const mete = (puerta, t) => {
    const b = escribe.encode(t), p = e.blood_alloc(b.length, 16) >>> 0
    new Uint8Array(e.memory.buffer).set(b, p)
    const r = puerta(mesa, p, b.length)
    e.blood_free(p, b.length, 16)
    return r
  }
  const llega = t => {
    const bien = mete(e.panel_llega, t)
    if (!bien) throw Error('La mesa contestó algo que el panel no entiende')
    despierta()
  }
  const sale = puerta => {
    for (;;) {
      const n = puerta(mesa, hueco, cabe)
      if (n <= cabe) return n ? lee.decode(new Uint8Array(e.memory.buffer, hueco, n)) : ''
      if (cabe) e.blood_free(hueco, cabe, 16)
      cabe = n * 2; hueco = e.blood_alloc(cabe, 16) >>> 0
    }
  }
  const ver = async () => { const t = await lleva(JSON.stringify({ orden: 'ver', version: e.panel_visto(mesa) })); if (JSON.parse(t).mesa) llega(t) }
  async function vuelta() {
    if (ocupado || !mesa) return
    ocupado = true
    try {
      for (let p; (p = sale(e.panel_sale));) {
        const o = JSON.parse(p)
        if (o.orden === 'baja') { llega(JSON.stringify({ bien: true })); await baja(o.id) }
        // Si no se pudo entregar, el pedido no se pierde en silencio: el panel lo dice y vuelve a leer la mesa.
        else llega(await lleva(p).catch(x => JSON.stringify({ bien: false, dice: `No se guardó: ${x.message ?? x}` })))
        toca = 0
      }
      const t = performance.now()
      if (t >= toca) { toca = t + (document.hidden ? SOLO : RITMO); await ver() }
      if (falla) dice('')
      falla = 0
    } catch (x) { if (++falla > 2) dice(`Sin conexión con la mesa: ${x.message ?? x}`) } finally { ocupado = false }
  }
  // La grabación llega aparte, para que un guardado nunca espere detrás de las fotos.
  async function copia() {
    if (copiando || !mesa || !trae || document.hidden) return
    copiando = true
    try {
      const p = sale(e.panel_falta)
      if (!p) return
      const nuevos = mete(e.panel_fotos, await trae(p))
      if (nuevos) pide()
      else await new Promise(r => setTimeout(r, 350))
    } catch { await new Promise(r => setTimeout(r, 1500)) } finally { copiando = false }
  }
  setInterval(copia, 60)
  setInterval(vuelta, 120)
  return () => { toca = 0 }
}

// La voz sale en trozos de un cuarto de segundo, cada uno pegado al anterior. Al pausar o saltar se corta lo que estaba en camino.
function habla() {
  const g = e.panel_voz_corte(mesa)
  if (g !== corteVoz) { for (const s of voces) s.stop(); voces.clear(); corteVoz = g; sigueVoz = 0 }
  for (let k = 0; k < 4; k++) {
    const n = e.panel_voz(mesa, muestras, MUESTRAS)
    if (!n) return
    audio ??= new AudioContext({ sampleRate: 48000 })
    if (audio.state !== 'running') { audio.resume(); if (!navigator.userActivation?.hasBeenActive) continue }
    const b = audio.createBuffer(1, n, 48000), en = audio.currentTime + 0.03 + Math.max(e.panel_voz_en(mesa), 0)
    b.copyToChannel(new Float32Array(e.memory.buffer, muestras, n).slice(), 0)
    const s = audio.createBufferSource(), cuando = Math.abs(en - sigueVoz) < 0.08 ? sigueVoz : en
    s.buffer = b; s.connect(audio.destination); s.onended = () => voces.delete(s); s.start(cuando)
    voces.add(s); sigueVoz = cuando + n / 48000; hablados++
  }
}

function suena() {
  for (let k = 0; k < 6; k++) {
    const n = e.panel_sonido(mesa, muestras, MUESTRAS)
    if (!n) return
    audio ??= new AudioContext({ sampleRate: 48000 })
    if (audio.state !== 'running') { audio.resume(); if (!navigator.userActivation?.hasBeenActive) continue }
    const b = audio.createBuffer(1, n, 48000)
    b.copyToChannel(new Float32Array(e.memory.buffer, muestras, n).slice(), 0)
    const s = audio.createBufferSource()
    s.buffer = b; s.connect(audio.destination); s.start(); sale++
  }
}

let hablados = 0
export const estado = () => ({ hablados, lienzos: lienzos.size, visibles: visibles.length, sonidos: sale, pintados, gasto: Math.round(gasto), memoria: e.memory.buffer.byteLength })
