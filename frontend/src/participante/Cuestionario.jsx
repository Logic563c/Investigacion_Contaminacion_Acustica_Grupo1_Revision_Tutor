import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { Aviso, EstadoConsulta, Panel, Pasos, useConsulta } from '../comunes.jsx'
import { leerEstado } from '../estado.js'

async function cargarEscala(signal) {
  const d = await api.escalas(signal)
  return { version: d.version_activa, ...d.escalas[d.version_activa] }
}
export default function Cuestionario() {
  const navigate = useNavigate()
  const est = leerEstado()
  const consulta = useConsulta(cargarEscala)
  const escala = consulta.datos
  const [respuestas, setRespuestas] = useState({})
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)


  if (!est.sesionId || !est.bloqueId) return <Navigate to="/" />

  const completo = escala && escala.items.every(i => respuestas[i.clave])

  async function enviar(ev) {
    ev.preventDefault()
    if (!completo || enviando) return
    setEnviando(true); setError('')
    try {
      await api.registrarPercepcion(est.bloqueId, est.token, { version_escala: escala.version, ...respuestas })
      navigate('/cierre')
    } catch (e) {
      setError(e.message); setEnviando(false)
    }
  }

  return <Panel titulo="Cuestionario de percepción">
    <Pasos actual={6} />
    <p>Responda sobre el bloque que acaba de realizar. No hay respuestas correctas ni incorrectas.</p>
    <EstadoConsulta consulta={consulta} cargando="Cargando preguntas…">{() => <form onSubmit={enviar} aria-busy={enviando}>
      {escala.items.map(item => <fieldset className="escala" key={item.clave} disabled={enviando}>
        <legend>{item.texto}</legend>
        <div className="escala-opciones">
          {Array.from({ length: item.maximo - item.minimo + 1 }, (_, i) => item.minimo + i).map(n => {
            const id = `${item.clave}-${n}`
            return <label key={n} htmlFor={id}>
              <input id={id} type="radio" name={item.clave} value={n} checked={respuestas[item.clave] === n}
                onChange={() => setRespuestas(r => ({ ...r, [item.clave]: n }))} />
              <span>{n}</span>
              {n === item.minimo && <span className="oculto">{item.ancla_minima}</span>}
              {n === item.maximo && <span className="oculto">{item.ancla_maxima}</span>}
            </label>
          })}
        </div>
        <div className="anclajes" aria-hidden="true"><span>{item.minimo} · {item.ancla_minima}</span>
          <span>{item.maximo} · {item.ancla_maxima}</span></div>
      </fieldset>)}
      <p role="status" className="subtle">{Object.keys(respuestas).length} de {escala.items.length} preguntas respondidas.</p>
      <p className="subtle">Escala {escala.version}: ítems piloto 1–5, no validados. No se suman a la tarea.</p>
      {error && <Aviso tipo="error">{error}</Aviso>}
      <button className="btn" type="submit" disabled={!completo || enviando}>{enviando ? 'Enviando…' : 'Enviar respuestas'}</button>
    </form>}</EstadoConsulta>
  </Panel>
}
