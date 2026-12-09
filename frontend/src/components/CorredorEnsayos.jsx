import { useEffect, useRef, useState } from 'react'

/**
 * Presenta una secuencia Go/No-Go y entrega un registro por ensayo.
 *
 * Tiempos (todos con performance.now(), en ms desde el inicio del bloque):
 * - solicitado_ms: fin de la cruz de fijación, cuando se pide mostrar el estímulo.
 * - presentado_ms: callback de requestAnimationFrame en el que se escribe la letra en el DOM.
 * - pintado_ms:    marca del fotograma siguiente; ESTIMA cuándo la letra llegó a pantalla (F2).
 * - respuesta_ms:  instante bruto de la tecla Espacio. latencia_ms = respuesta_ms − pintado_ms
 *                  (si la tecla llega antes del pintado estimado, latencia 0 y se conserva el instante bruto).
 * Ninguna de estas marcas está validada físicamente: requieren un procedimiento externo (fotodiodo o cámara).
 *
 * Pulsaciones fuera de la ventana (durante la cruz o el intervalo) se registran en pulsaciones_extra (F5).
 * Cambios de pestaña o pérdida de foco durante la cruz o el estímulo interrumpen el ensayo.
 */
export default function CorredorEnsayos({ secuencia, configuracion, practica = false, enEnsayo, alCompletar,
  alFallar, alRetroalimentar }) {
  const [indice, setIndice] = useState(0)
  const [fase, setFase] = useState('preparando')
  const [aviso, setAviso] = useState('')
  const estimuloRef = useRef(null)
  const callbacks = useRef({})
  callbacks.current = { enEnsayo, alCompletar, alFallar, alRetroalimentar }

  useEffect(() => {
    let activo = true
    const temporizadores = new Set()
    const pendientes = []
    let falloGuardado = null
    const t0 = performance.now()
    const ahora = () => performance.now() - t0
    const pintar = texto => { if (estimuloRef.current) estimuloRef.current.textContent = texto }
    const cancelaciones = new Set() // al desmontar se resuelven las esperas para liberar oyentes
    const esperar = ms => new Promise(resolve => {
      const cancelar = () => { clearTimeout(id); resolve() }
      const id = setTimeout(() => { cancelaciones.delete(cancelar); resolve() }, ms)
      cancelaciones.add(cancelar)
    })
    const fotograma = () => new Promise(resolve => {
      const cancelar = () => { cancelAnimationFrame(id); resolve(performance.now()) }
      const id = requestAnimationFrame(ts => { cancelaciones.delete(cancelar); resolve(ts) })
      cancelaciones.add(cancelar)
    })
    const oculto = () => document.hidden || !document.hasFocus()

    async function ensayo(e) {
      const r = { orden: e.orden, tipo_estimulo: e.tipo_estimulo, solicitado_ms: null, presentado_ms: null,
        pintado_ms: null, instante_presentacion_utc: null, respondio: false, respuesta_ms: null, latencia_ms: null,
        interrumpido: false, motivo_interrupcion: '', pulsaciones_extra: [] }
      let etapa = 'fijacion'
      const interrumpir = motivo => {
        if (r.interrumpido || etapa === 'intervalo') return
        r.interrumpido = true; r.motivo_interrupcion = motivo
      }
      const alTeclado = ev => {
        if (ev.code !== 'Space') return
        ev.preventDefault()
        if (ev.repeat) return
        const t = ahora()
        if (etapa === 'estimulo' && !r.respondio && !r.interrumpido) { r.respondio = true; r.respuesta_ms = t; return }
        if (r.pulsaciones_extra.length < 50) {
          r.pulsaciones_extra.push({ fase: etapa === 'estimulo' ? 'estimulo' : etapa, t_ms: Number(t.toFixed(3)) })
        }
      }
      const alVisibilidad = () => { if (document.hidden) interrumpir('pestana_oculta') }
      const alPerderFoco = () => interrumpir('perdida_foco')
      document.addEventListener('visibilitychange', alVisibilidad)
      window.addEventListener('blur', alPerderFoco)
      window.addEventListener('keydown', alTeclado)
      try {
        setIndice(e.orden); setFase('fijacion'); pintar('+')
        if (oculto()) interrumpir(document.hidden ? 'pestana_oculta' : 'perdida_foco')
        await esperar(configuracion.fijacion_ms)
        if (!activo) return null
        r.solicitado_ms = ahora()
        if (!r.interrumpido) {
          await new Promise(resolve => {
            const cancelar = () => { cancelAnimationFrame(id); resolve() }
            const id = requestAnimationFrame(() => {
              cancelaciones.delete(cancelar)
              if (oculto()) { interrumpir(document.hidden ? 'pestana_oculta' : 'perdida_foco'); resolve(); return }
              r.presentado_ms = ahora()
              r.instante_presentacion_utc = new Date().toISOString()
              etapa = 'estimulo'
              pintar(e.tipo_estimulo === 'objetivo' ? configuracion.caracter_objetivo : configuracion.caracter_no_objetivo)
              resolve()
            })
            cancelaciones.add(cancelar)
          })
        }
        if (!activo) return null
        if (!r.interrumpido) {
          const ts = await fotograma()
          r.pintado_ms = Math.max(ts - t0, r.presentado_ms)
          setFase('estimulo')
          const ocultarId = setTimeout(() => { temporizadores.delete(ocultarId); if (activo) pintar('') },
            Math.max(0, configuracion.duracion_estimulo_ms - (ahora() - r.pintado_ms)))
          temporizadores.add(ocultarId)
          await esperar(Math.max(0, configuracion.ventana_respuesta_ms - (ahora() - r.pintado_ms)))
          if (!activo) return null
        }
        etapa = 'intervalo'
        pintar(''); setFase('intervalo')
        if (r.interrumpido) {
          r.respondio = false; r.respuesta_ms = null; r.presentado_ms = null; r.pintado_ms = null
          r.instante_presentacion_utc = null
        } else if (r.respondio) {
          r.latencia_ms = r.respuesta_ms >= r.pintado_ms ? r.respuesta_ms - r.pintado_ms : 0
        }
        if (practica && callbacks.current.alRetroalimentar) {
          setAviso(retroalimentacion(r, configuracion))
          callbacks.current.alRetroalimentar(r)
        }
        await esperar(configuracion.intervalo_ms + (practica ? 700 : 0))
        if (practica) setAviso('')
        return redondear(r)
      } finally {
        document.removeEventListener('visibilitychange', alVisibilidad)
        window.removeEventListener('blur', alPerderFoco)
        window.removeEventListener('keydown', alTeclado)
      }
    }

    async function ejecutar() {
      try {
        for (const e of secuencia) {
          if (!activo) return
          if (falloGuardado) throw falloGuardado
          const r = await ensayo(e)
          if (!activo || r === null) return
          pendientes.push(Promise.resolve(callbacks.current.enEnsayo(r)).catch(error => {
            falloGuardado = falloGuardado || error
            throw error
          }))
        }
        setFase('guardando'); pintar('')
        await Promise.all(pendientes)
        if (activo) callbacks.current.alCompletar()
      } catch (error) {
        if (activo) { setFase('error'); pintar(''); callbacks.current.alFallar(error) }
      }
    }
    ejecutar()
    return () => {
      activo = false
      temporizadores.forEach(clearTimeout)
      cancelaciones.forEach(cancelar => cancelar())
    }
  }, [configuracion, secuencia, practica])

  const mensajes = {
    guardando: 'Guardando los últimos ensayos…', fijacion: 'Observe la cruz central.',
    intervalo: 'Mantenga la atención en la pantalla.', estimulo: 'Pulse ESPACIO solo cuando vea X.',
    error: 'La tarea se detuvo.', preparando: 'Preparando…',
  }
  return <section className="ensayo" aria-label={practica ? 'Práctica de familiarización' : 'Bloque de evaluación'}>
    <div className="ensayo-topo"><span>{practica ? 'Práctica de familiarización' : 'Bloque de evaluación'}</span>
      <span>Ensayo {indice} de {secuencia.length}</span></div>
    <div className="estimulo" ref={estimuloRef} aria-hidden="true" />
    <p className="ensayo-pie">{mensajes[fase] || ''}</p>
    {practica && <p className={`retro ${aviso.startsWith('Correcto') ? 'retro-ok' : 'retro-mal'}`} aria-live="assertive">{aviso}</p>}
    <small>No cambie de pestaña ni de ventana. Las interrupciones se registran y se excluyen de los indicadores.</small>
  </section>
}

function retroalimentacion(r, conf) {
  if (r.interrumpido) return 'Ensayo interrumpido: permanezca en esta ventana.'
  const objetivo = r.tipo_estimulo === 'objetivo'
  if (r.respondio && r.latencia_ms < (conf.umbral_anticipacion_ms ?? 0)) return 'Demasiado pronto: espere a ver la letra.'
  if (objetivo) return r.respondio ? 'Correcto: X → pulsar.' : 'Incorrecto: ante X debe pulsar ESPACIO.'
  return r.respondio ? 'Incorrecto: ante O no debe pulsar.' : 'Correcto: O → no pulsar.'
}

export function esCorrectoPractica(r, conf) {
  if (r.interrumpido) return false
  if (r.respondio && r.latencia_ms < (conf.umbral_anticipacion_ms ?? 0)) return false
  if (r.respondio && r.latencia_ms > conf.ventana_respuesta_ms) return false
  return (r.tipo_estimulo === 'objetivo') === r.respondio
}

function redondear(r) {
  const n = v => (v === null ? null : Number(v.toFixed(3)))
  return { ...r, solicitado_ms: n(r.solicitado_ms), presentado_ms: n(r.presentado_ms), pintado_ms: n(r.pintado_ms),
    respuesta_ms: n(r.respuesta_ms), latencia_ms: n(r.latencia_ms) }
}
