import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Aviso, Panel, Pasos } from '../comunes.jsx'
import { borrarEstado, leerEstado } from '../estado.js'
import { rutaDeRecuperacion } from './flujo.js'

export default function Inicio() {
  const navigate = useNavigate()
  const [est, setEst] = useState(leerEstado())
  const [error, setError] = useState('')
  const [cargando, setCargando] = useState(false)

  async function continuar() {
    setCargando(true); setError('')
    try {
      navigate(await rutaDeRecuperacion())
    } catch (e) {
      setError(e.estado === 404 ? 'La sesión guardada ya no existe en el servidor. Descártela y comience de nuevo.' : e.message)
      setCargando(false)
    }
  }

  return <Panel titulo="Concentración y contaminación acústica" etiqueta="Prototipo · demostración técnica">
    <Pasos actual={0} />

    <p>Prototipo de evaluación académica del Grupo 1 de la Universidad de las Fuerzas Armadas ESPE. La prueba visual
      Go/No-Go registra respuestas y latencias por ensayo. La aplicación no usa el micrófono: el ruido se mide con un
      sonómetro externo.</p>
    <div className="dos">
      <div><h2 className="h3">¿Qué hará?</h2><p>Leer el consentimiento, practicar seis ensayos, realizar un bloque de veinte
        ensayos y responder tres preguntas breves. Al final verá sus resultados.</p></div>
      <div><h2 className="h3">Alcance</h2><p>Use un teclado físico para la tarea. Los registros de esta instancia son
        datos de demostración y no se usan como resultados de investigación.</p></div>
    </div>
    {est.sesionId ? <>
      <Aviso>Hay una sesión en curso en esta pestaña (código <code>{est.codigo}</code>).</Aviso>
      {error && <Aviso tipo="error">{error}</Aviso>}
      <button className="btn" onClick={continuar} disabled={cargando}>{cargando ? 'Recuperando…' : 'Continuar la sesión'}</button>{' '}
      <button className="btn btn-sec" onClick={() => { borrarEstado(); setEst({}) }} disabled={cargando}>Descartar y empezar de nuevo</button>
    </> : <Link to="/consentimiento" className="btn">Comenzar</Link>}
  </Panel>
}
