import { useEffect, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { Aviso, Dato, Panel, Pasos } from '../comunes.jsx'
import { borrarEstado, leerEstado } from '../estado.js'
import { ms, pct } from '../formato.js'

export default function Cierre() {
  const navigate = useNavigate()
  const est = leerEstado()
  const [r, setR] = useState(null)
  const [error, setError] = useState('')
  const [intento, setIntento] = useState(0)

  useEffect(() => {
    if (!est.bloqueId) return
    const controlador = new AbortController()
    api.resultado(est.bloqueId, est.token, controlador.signal).then(setR).catch(e => {
      if (controlador.signal.aborted) return
      if (e.estado === 409) navigate('/cuestionario')
      else setError(e.message)
    })
    return () => controlador.abort()
  }, [est.bloqueId, est.token, intento, navigate])
  if (!est.sesionId || !est.bloqueId) return <Navigate to="/" />

  const m = r?.metricas
  return <Panel titulo="Resultados del bloque" etiqueta={r ? "Resultado guardado · demostración" : undefined}>
    <Pasos actual={7} />
    {!r && !error && <Aviso>Consultando el resultado guardado…</Aviso>}
    {error && <><Aviso tipo="error">{error}</Aviso><button className="btn btn-sec" onClick={() => {
      setError(''); setIntento(i => i + 1)
    }}>Reintentar</button></>}
    {r && <>
      <p>Código seudónimo: <code>{r.codigo_participante}</code> · Versión {r.version_tarea}</p>
      <div className="metricas">
        <Dato valor={pct(m.exactitud)} descripcion="Exactitud" />
        <Dato valor={pct(m.tasa_omision)} descripcion="Omisión" />
        <Dato valor={pct(m.tasa_falsas_alarmas)} descripcion="Falsas alarmas" />
        <Dato valor={ms(m.mediana_latencia_ms)} descripcion="Mediana de latencia" />
      </div>
      <p>Ensayos válidos: <strong>{m.n_ensayos_validos}</strong> de {m.n_ensayos_recibidos}.
        {' '}Interrumpidos: {m.n_interrumpidos}
        {m.n_anticipadas !== undefined && <> · Anticipados: {m.n_anticipadas} · Fuera de ventana: {m.n_fuera_de_ventana}</>}.</p>
      {r.calidad?.evaluada && (r.bloque_valido
        ? <Aviso>Bloque válido según las reglas provisionales de demostración.</Aviso>
        : <Aviso tipo="error">Bloque no válido según las reglas provisionales: {r.calidad.motivos.join(' ')}</Aviso>)}
      <p className="subtle">NC = no calculable (sin casos en el denominador o sin aciertos); no significa 0. Estos resultados
        no son una medición clínica ni demuestran efectos del ruido.</p>
      <button className="btn" onClick={() => { borrarEstado(); navigate('/') }}>Finalizar</button>
    </>}
  </Panel>
}
