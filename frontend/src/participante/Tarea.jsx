import { useCallback, useEffect, useRef, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { Aviso, Panel, Pasos } from '../comunes.jsx'
import CorredorEnsayos from '../components/CorredorEnsayos.jsx'
import { guardarEstado, leerEstado } from '../estado.js'

/**
 * Evaluación Go/No-Go. Cada ensayo se guarda en cuanto termina (con reintentos idempotentes).
 * Si la página se recarga en medio del bloque, el bloque incompleto se registra como abandonado: no se reanuda a
 * mitad de camino porque la continuidad temporal de la tarea ya se perdió.
 */
export default function Tarea() {
  const navigate = useNavigate()
  const est = leerEstado()
  const [fase, setFase] = useState('comprobando') // comprobando | incompleto | listo | creando | corriendo | cerrando | error
  const [bloque, setBloque] = useState(null)
  const [reintento, setReintento] = useState(0)
  const operacion = useRef(false)
  const [error, setError] = useState('')

  const cerrar = useCallback(async bloqueId => {
    setFase('cerrando')
    try {
      await api.cerrarBloque(bloqueId, est.token)
      guardarEstado({ bloqueId })
      navigate('/cuestionario')
    } catch (e) {
      setError(`No se pudo cerrar el bloque: ${e.message}`)
      setFase('error')
    }
  }, [est.token, navigate])

  useEffect(() => {
    if (!est.sesionId) return undefined
    const controlador = new AbortController()
    api.estadoSesion(est.sesionId, est.token, controlador.signal).then(e => {
      if (controlador.signal.aborted) return
      const actual = e.bloque_actual
      if (e.etapa === 'cierre_pendiente') {
        setBloque({ bloque_id: actual.bloque_id })
        cerrar(actual.bloque_id)
      }
      else if (e.etapa === 'bloque_incompleto') { setBloque({ bloque_id: actual.bloque_id }); setFase('incompleto') }
      else if (e.etapa === 'cuestionario') { guardarEstado({ bloqueId: actual.bloque_id }); navigate('/cuestionario') }
      else setFase('listo')
    }).catch(e => {
      if (!controlador.signal.aborted) { setError(e.message); setFase('error') }
    })
    return () => controlador.abort()
  }, [reintento, est.sesionId, est.token, cerrar, navigate])

  useEffect(() => {
    if (fase !== 'corriendo') return undefined
    const avisar = ev => { ev.preventDefault(); ev.returnValue = '' }
    window.addEventListener('beforeunload', avisar)
    return () => window.removeEventListener('beforeunload', avisar)
  }, [fase])

  if (!est.sesionId) return <Navigate to="/consentimiento" />
  if (!est.practicaSuperada && fase === 'listo') return <Navigate to="/instrucciones" />

  async function abandonar(motivo) {
    if (operacion.current) return
    operacion.current = true
    setFase('abandonando')
    setError('')
    try {
      await api.abandonarBloque(bloque.bloque_id, est.token, motivo)
      setBloque(null); setFase('listo')
    } catch (e) {
      setError(e.message)
      setFase('error')
    } finally {
      operacion.current = false
    }
  }

  async function iniciar() {
    if (operacion.current) return
    operacion.current = true
    setFase('creando'); setError('')
    try {
      const d = await api.crearBloque(est.sesionId, est.token)
      guardarEstado({ bloqueId: d.bloque_id })
      setBloque(d)
      if (document.activeElement instanceof HTMLElement) document.activeElement.blur()
      setFase('corriendo')
    } catch (e) { setError(e.message); setFase('listo') }
    finally { operacion.current = false }
  }

  return <Panel titulo="Evaluación Go/No-Go" clase={fase === 'corriendo' ? 'evaluacion-activa' : ''}>
    <Pasos actual={5} experimental={fase === 'corriendo'} />
    <p>Código seudónimo: <code>{est.codigo}</code>.</p>
    {fase === 'comprobando' && <p>Comprobando el estado de la sesión…</p>}
    {fase === 'incompleto' && <>
      <Aviso tipo="error">El bloque anterior quedó incompleto (la página se recargó o se cerró). Ese bloque no puede
        reanudarse a mitad de camino: se registrará como abandonado y podrá comenzar uno nuevo.</Aviso>
      <button className="btn" onClick={() => abandonar('recarga_pagina')}>Registrar abandono y continuar</button>
    </>}
    {fase === 'listo' && <>
      <p>Un bloque de ensayos de aproximadamente 30 segundos. Mantenga esta ventana activa hasta terminar.</p>
      <button className="btn" onClick={iniciar}>Comenzar la evaluación</button>
    </>}
    {fase === 'creando' && <p>Preparando el bloque…</p>}
    {fase === 'corriendo' && bloque && <>
      <p className="subtle">Versión {bloque.version_tarea} · {bloque.configuracion.n_ensayos} ensayos</p>
      <CorredorEnsayos secuencia={bloque.secuencia} configuracion={bloque.configuracion}
        enEnsayo={r => api.guardarEnsayo(bloque.bloque_id, est.token, r)}
        alCompletar={() => cerrar(bloque.bloque_id)}
        alFallar={e => { setError(`No se pudo guardar un ensayo tras varios intentos: ${e.message}`); setFase('error') }} />
      <button className="btn btn-sec btn-pequeno" onKeyDown={e => e.key === ' ' && e.preventDefault()}
        onKeyUp={e => e.key === ' ' && e.preventDefault()}
        onClick={() => abandonar('decision_participante')}>Detener la evaluación</button>
    </>}
    {fase === 'cerrando' && <Aviso>Guardando el bloque…</Aviso>}
    {fase === 'abandonando' && <Aviso>Registrando el abandono…</Aviso>}
    {fase === 'error' && <>
      <Aviso tipo="error">{error}</Aviso>
      <button className="btn" onClick={() => {
        setError(''); setFase('comprobando'); setReintento(n => n + 1)
      }}>Consultar el estado y reintentar</button>{' '}
      {bloque && <button className="btn btn-sec" onClick={() => abandonar('error_guardado')}>Registrar el bloque como abandonado
        y comenzar uno nuevo</button>}
    </>}
    {error && fase !== 'error' && <Aviso tipo="error">{error}</Aviso>}
  </Panel>
}
