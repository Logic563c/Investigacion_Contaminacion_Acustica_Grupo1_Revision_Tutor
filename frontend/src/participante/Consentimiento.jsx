import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { Aviso, EstadoConsulta, Panel, Pasos, useConsulta } from '../comunes.jsx'
import { guardarEstado } from '../estado.js'

export default function Consentimiento() {
  const navigate = useNavigate()
  const consulta = useConsulta(api.consentimiento)
  const texto = consulta.datos
  const [acepta, setAcepta] = useState(false)

  function continuar() {
    guardarEstado({ consentimiento: { version: texto.version, aceptado_local: new Date().toISOString() } })
    navigate('/identificacion')
  }

  return <Panel titulo={texto?.titulo || 'Consentimiento'}>
    <Pasos actual={1} />
    <EstadoConsulta consulta={consulta} cargando="Cargando el texto del consentimiento…">{() => <>
      {texto.parrafos.map(p => <p key={p}>{p}</p>)}
      {!texto.autoriza_recoleccion_cientifica && <Aviso>Versión <code>{texto.version}</code>: consentimiento de
        demostración. No autoriza recolectar datos científicos.</Aviso>}
      <label className="check" htmlFor="acepta">
        <input id="acepta" type="checkbox" checked={acepta} onChange={e => setAcepta(e.target.checked)} />
        {texto.aceptacion}
      </label>
      <button className="btn" disabled={!acepta} onClick={continuar}>Continuar</button>
      <p className="subtle">Si prefiere salir, puede volver al inicio desde la navegación.</p>
    </>}</EstadoConsulta>
  </Panel>
}
