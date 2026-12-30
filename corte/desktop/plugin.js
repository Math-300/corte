// Corte en Hermes Desktop. El panel entero está escrito en Blood y corre como WebAssembly dentro de un marco aislado:
// no ve la app, ni su sesión, ni la red de Hermes. Aquí solo se abre ese marco y se llevan sus mensajes a la puerta del plugin.
import * as sdk from '@hermes/plugin-sdk'
import { useEffect, useRef, useState } from 'react'
import { jsx, jsxs } from 'react/jsx-runtime'

const RUTA = '/corte'
const { SandboxedFrame, captureGatewayFileDownload, host } = sdk

function Mesa({ ctx }) {
  const marco = useRef(null)
  const [panel, ponPanel] = useState(null)
  const [falla, ponFalla] = useState('')
  const [vez, ponVez] = useState(0)

  useEffect(() => {
    let vivo = true
    ponFalla('')
    ctx.rest('/panel', { timeoutMs: 60000 }).then(
      p => vivo && ponPanel({ src: `data:text/html;charset=utf-8,${encodeURIComponent(p.pagina)}`, datos: p.datos }),
      x => vivo && ponFalla(String(x?.message ?? x))
    )
    return () => { vivo = false }
  }, [ctx, vez])

  useEffect(() => {
    if (!panel) return undefined
    let dado = false
    const oye = async ev => {
      const suyo = marco.current?.contentWindow
      const m = ev.data
      if (!suyo || ev.source !== suyo || !m || m.type !== 'corte') return
      const manda = x => suyo.postMessage({ type: 'corte', ...x }, '*')
      if (m.listo) {
        // El marco saluda una sola vez. Si saluda de nuevo es que cargó otra cosa: no se le entrega nada más.
        if (dado) return ponPanel(null), ponFalla('El panel se recargó.')
        dado = true
        return manda({ datos: panel.datos })
      }
      if (!dado) return
      if (m.baja !== undefined) return baja(ctx, m.baja)
      const puerta = m.va === 'mesa' ? '/mesa' : m.va === 'segundos' ? '/segundos' : ''
      if (!puerta || typeof m.t !== 'string') return
      try {
        const r = await ctx.rest(puerta, { method: 'POST', body: JSON.parse(m.t), timeoutMs: 60000 })
        manda({ n: m.n, t: r.t })
      } catch (x) {
        manda({ n: m.n, mal: String(x?.message ?? x) })
      }
    }
    window.addEventListener('message', oye)
    return () => window.removeEventListener('message', oye)
  }, [ctx, panel])

  if (falla) {
    return jsxs('div', { className: 'flex h-full flex-col items-center justify-center gap-3 p-6 text-center text-sm', children: [
      jsx('p', { children: `La mesa de edición no abrió. ${falla}` }),
      jsx('button', { type: 'button', className: 'rounded-md border px-3 py-1.5', onClick: () => ponVez(n => n + 1), children: 'Volver a intentar' })
    ] })
  }
  if (!panel) return jsx('div', { className: 'flex h-full items-center justify-center text-sm opacity-70', role: 'status', children: 'Abriendo la mesa de edición…' })
  return jsx(SandboxedFrame, { ref: marco, src: panel.src, title: 'Corte: mesa de edición', style: { width: '100%', height: '100%', border: 0, display: 'block' } })
}

async function baja(ctx, id) {
  // Se captura antes de leer: así el archivo se guarda desde el mismo equipo aunque la persona cambie de conexión.
  const guarda = captureGatewayFileDownload?.()
  try {
    const x = await ctx.rest(`/salida/${Number(id)}`)
    if (guarda) await guarda(x.ruta, x.nombre)
    else host.notify?.({ kind: 'info', message: `El video está en ${x.ruta}` })
  } catch (x) {
    host.notify?.({ kind: 'error', message: `No se pudo bajar el video: ${x?.message ?? x}` })
  }
}

export default {
  id: 'corte',
  name: 'Corte',
  register(ctx) {
    ctx.register({ id: 'mesa', area: sdk.ROUTES_AREA, data: { path: RUTA }, render: () => jsx('div', { className: 'h-full min-h-0', children: jsx(Mesa, { ctx }) }) })
    ctx.register({ id: 'nav', area: sdk.SIDEBAR_NAV_AREA, data: { path: RUTA, label: 'Corte', codicon: 'device-camera-video' } })
    ctx.register({ id: 'abrir', area: sdk.PALETTE_AREA, data: { id: 'corte.abrir', label: 'Corte: abrir la mesa de edición', keywords: ['video', 'editar', 'corte', 'reel'], run: () => host.navigate(RUTA) } })
  }
}
