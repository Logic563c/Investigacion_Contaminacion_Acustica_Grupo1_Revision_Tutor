import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { Aviso, Panel, Pasos } from '../comunes.jsx'
import { guardarEstado, leerEstado } from '../estado.js'

const FORMATO_CODIGO = /^[0-9A-F]{12}$/

export default function Identificacion() {
  const navigate = useNavigate()
  const est = leerEstado()
  const [modo, setModo] = useState('nuevo')
  const [codigo, setCodigo] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [creada, setCreada] = useState(est.sesionId ? est : null)

  if (!est.consentimiento?.version && !est.sesionId) return <Navigate to="/consentimiento" />

  async function registrar(ev) {
    ev.preventDefault()
    if (enviando) return
    setError('')
    if (modo === 'existente' && !FORMATO_CODIGO.test(codigo)) {
      setError('El código tiene 12 caracteres: números del 0 al 9 y letras de la A a la F.')
      return
    }
    setEnviando(true)
    try {
      const zona = Intl.DateTimeFormat().resolvedOptions().timeZone || 'America/Guayaquil'
      const d = await api.crearSesion({ zona_horaria: zona, consentimiento: true,
        version_consentimiento: est.consentimiento.version, codigo_participante: modo === 'existente' ? codigo : '' })
      const nuevo = guardarEstado({ sesionId: d.id, token: d.token_sesion, codigo: d.codigo_participante,
        entorno: d.entorno, participanteNuevo: d.participante_nuevo, practicaSuperada: false, bloqueId: null })
      setCreada(nuevo)
    } catch (e) {
      setError(e.message)
    } finally {
      setEnviando(false)
    }
  }

  if (creada) return <Panel titulo="Su código seudónimo">
    <Pasos actual={2} />
    <p className="codigo-grande"><code>{creada.codigo}</code></p>
    <Aviso>{creada.participanteNuevo === false ? 'Sesión nueva registrada con su código existente.'
      : 'Anote este código. Si participa en otra sesión, lo usará para identificarse sin dar su nombre.'}</Aviso>
    <button className="btn" onClick={() => navigate('/instrucciones')}>Continuar a las instrucciones</button>
  </Panel>

  return <Panel titulo="Identificación seudónima">
    <Pasos actual={2} />
    <p>No se piden nombres, correos ni números de cédula. Se usa un código seudónimo.</p>
    <form onSubmit={registrar} aria-busy={enviando}>
      <fieldset className="opciones" disabled={enviando}>
        <legend>¿Es su primera sesión?</legend>
        <label htmlFor="modo-nuevo"><input id="modo-nuevo" type="radio" name="modo" value="nuevo"
          checked={modo === 'nuevo'} onChange={() => setModo('nuevo')} /> Sí, generar un código nuevo</label>
        <label htmlFor="modo-existente"><input id="modo-existente" type="radio" name="modo" value="existente"
          checked={modo === 'existente'} onChange={() => setModo('existente')} /> No, ya tengo un código</label>
      </fieldset>
      {modo === 'existente' && <label className="campo" htmlFor="codigo">Código seudónimo
        <input id="codigo" value={codigo} maxLength={12} autoComplete="off" spellCheck={false}
          onChange={e => setCodigo(e.target.value.toUpperCase().replace(/[^0-9A-F]/g, ''))}
          aria-describedby="codigo-ayuda" aria-invalid={!!error} disabled={enviando} />
        <small id="codigo-ayuda">12 caracteres (0–9 y A–F).</small></label>}
      {error && <Aviso tipo="error">{error}</Aviso>}
      <button className="btn" type="submit" disabled={enviando}>{enviando ? 'Registrando…' : 'Registrar sesión'}</button>
    </form>
  </Panel>
}
