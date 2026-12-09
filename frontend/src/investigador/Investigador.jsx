import { lazy, Suspense, useCallback, useRef, useState } from 'react'
import { api } from '../api.js'
import { Aviso, EstadoConsulta, Panel, Tabla, useConsulta } from '../comunes.jsx'
import { fecha } from '../formato.js'
import DetalleBloque from './DetalleBloque.jsx'
import { CALIDADES, ENTORNOS, ESTADOS, VERSIONES } from './etiquetas.js'

const PanelResultados = lazy(() => import('./PanelResultados.jsx'))
const Instrumentacion = lazy(() => import('./Instrumentacion.jsx'))
const comprobarSesion = signal => api.sesionInvestigador(signal)

export default function Investigador() {
  const [sesion, setSesion] = useState(null)
  const [mensaje, setMensaje] = useState('')
  const [seccion, setSeccion] = useState('bloques')
  const [errorSalida, setErrorSalida] = useState('')
  const [saliendo, setSaliendo] = useState(false)
  const verificandoAcceso = useRef(false)
  const consulta = useConsulta(comprobarSesion)
  const acceso = sesion ?? consulta.datos

  const alError = useCallback(async error => {
    if (error.estado !== 403 || verificandoAcceso.current) return
    verificandoAcceso.current = true
    try {
      const actual = await api.sesionInvestigador()
      if (!actual.autenticado) {
        setSesion(actual)
        setMensaje('La sesión del investigador expiró. Ingrese de nuevo para continuar.')
      }
    } catch (e) {
      setErrorSalida(e.message)
    } finally {
      verificandoAcceso.current = false
    }
  }, [])

  async function salir() {
    if (saliendo) return
    setSaliendo(true)
    setErrorSalida('')
    try {
      await api.cerrarSesionInvestigador()
      setSesion({ autenticado: false })
      setMensaje('La sesión se cerró correctamente.')
    } catch (error) {
      await alError(error)
      setErrorSalida(error.message)
    } finally {
      setSaliendo(false)
    }
  }

  function entrar(actual) {
    setSesion(actual)
    setMensaje('')
    setErrorSalida('')
  }

  if (!acceso) return <Panel titulo="Módulo del investigador" clase="panel-acceso">
    <EstadoConsulta consulta={consulta} cargando="Comprobando acceso…">{() => null}</EstadoConsulta>
  </Panel>
  if (!acceso.autenticado) return <Login alEntrar={entrar} mensaje={mensaje} />
  return <Panel titulo="Módulo del investigador" clase="panel-investigador">
    <div className="barra-investigador">
      <nav aria-label="Navegación del investigador" className="pestanas">
        <button type="button" aria-pressed={seccion === 'bloques'} onClick={() => setSeccion('bloques')}>Bloques</button>
        <button type="button" aria-pressed={seccion === 'resultados'} onClick={() => setSeccion('resultados')}>Panel de resultados</button>
        {acceso.banco_instrumental && <button type="button" aria-pressed={seccion === 'instrumentacion'}
          onClick={() => setSeccion('instrumentacion')}>Tomas instrumentales</button>}
      </nav>
      <div className="sesion-investigador"><span>{acceso.usuario}</span>
        <button type="button" className="btn btn-sec" disabled={saliendo} onClick={salir}>
          {saliendo ? 'Cerrando…' : 'Cerrar sesión'}</button></div>
    </div>
    {errorSalida && <Aviso tipo="error">{errorSalida}</Aviso>}
    {saliendo ? <Aviso>Cerrando sesión…</Aviso> : <Suspense fallback={<Aviso>Cargando panel…</Aviso>}>
      {seccion === 'resultados' ? <PanelResultados alError={alError} />
        : seccion === 'instrumentacion' && acceso.banco_instrumental ? <Instrumentacion alError={alError} />
          : <ListaBloques alError={alError} />}
    </Suspense>}
  </Panel>
}

function Login({ alEntrar, mensaje }) {
  const [usuario, setUsuario] = useState('')
  const [clave, setClave] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  async function entrar(ev) {
    ev.preventDefault()
    if (enviando) return
    setEnviando(true)
    setError('')
    try { alEntrar(await api.iniciarSesion(usuario, clave)) }
    catch (e) { setError(e.estado === 400 ? 'Credenciales inválidas. Revise el usuario y la clave.' : e.message) }
    finally { setEnviando(false) }
  }
  return <Panel titulo="Acceso del investigador" clase="panel-acceso">
    <p>Use su cuenta para consultar sesiones de demostración y las tomas instrumentales disponibles.</p>
    {mensaje && <Aviso>{mensaje}</Aviso>}
    <form onSubmit={entrar} className="form-estrecho" aria-busy={enviando}>
      <label className="campo" htmlFor="usuario">Usuario
        <input id="usuario" autoComplete="username" value={usuario} maxLength={150}
          onChange={e => setUsuario(e.target.value)} required /></label>
      <label className="campo" htmlFor="clave">Clave
        <input id="clave" type="password" autoComplete="current-password" value={clave} maxLength={200}
          onChange={e => setClave(e.target.value)} required /></label>
      {error && <Aviso tipo="error">{error}</Aviso>}
      <button className="btn" type="submit" disabled={enviando}>{enviando ? 'Entrando…' : 'Entrar'}</button>
    </form>
    <details className="alternativa-grafico"><summary>Ayuda con la cuenta</summary>
      <p>Solicite al equipo que cree o recupere la cuenta con el comando <code>crear_investigador</code> de la guía de instalación.</p>
    </details>
  </Panel>
}

const FILTROS = { entorno: 'demo', version: '', estado: '', buscar: '' }
function ListaBloques({ alError }) {
  const [borrador, setBorrador] = useState(FILTROS)
  const [filtros, setFiltros] = useState(FILTROS)
  const [elegido, setElegido] = useState(null)
  const cargar = useCallback(signal => api.bloquesInvestigador(filtros, signal), [filtros])
  const consulta = useConsulta(cargar, alError)
  const alAbrir = useCallback(b => {
    setElegido(b)
    requestAnimationFrame(() => document.getElementById('titulo-detalle')?.focus())
  }, [])

  function cambiar(e) {
    setBorrador(x => ({ ...x, [e.target.name]: e.target.value }))
  }
  function filtrar(e) {
    e.preventDefault()
    setElegido(null)
    setFiltros({ ...borrador, buscar: borrador.buscar.trim() })
  }
  return <>
    <h2>Bloques de evaluación</h2>
    <p>Abra un bloque para revisar sus métricas, registrar la ficha de sala o vincular intervalos acústicos.</p>
    <form className="filtros" onSubmit={filtrar}>
      <label className="campo">Código, sesión o bloque<input name="buscar" value={borrador.buscar} onChange={cambiar} maxLength={36} /></label>
      <label className="campo">Entorno<select name="entorno" value={borrador.entorno} onChange={cambiar}>
        {Object.entries(ENTORNOS).map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></label>
      <label className="campo">Versión de tarea<select name="version" value={borrador.version} onChange={cambiar}>
        <option value="">Todas las versiones</option>{VERSIONES.map(v => <option key={v}>{v}</option>)}</select></label>
      <label className="campo">Estado<select name="estado" value={borrador.estado} onChange={cambiar}>
        <option value="">Todos los estados</option>{Object.entries(ESTADOS).map(([k, t]) => <option key={k} value={k}>{t}</option>)}
      </select></label>
      <div className="acciones"><button className="btn" type="submit" disabled={consulta.cargando}>Aplicar filtros</button>
        <button className="btn btn-sec" type="button" onClick={() => { setFiltros(FILTROS); setBorrador(FILTROS); setElegido(null) }}>Limpiar</button></div>
    </form>
    <EstadoConsulta consulta={consulta} cargando="Buscando bloques…">
      {bloques => bloques.length ? <Tabla titulo={`Bloques encontrados (${bloques.length}${bloques.length === 500 ? ', refine la búsqueda' : ''})`}
        columnas={['Código', 'Bloque y versión', 'Estado', 'Calidad', 'Inicio local', 'Vínculos', 'Detalle']}>
        {bloques.map(b => <tr key={b.id} className={elegido?.id === b.id ? 'fila-activa' : ''}>
          <th scope="row"><code>{b.codigo_participante}</code><small className="linea">Sesión {b.sesion_id.slice(0, 8)}</small></th>
          <td>B{b.orden} · {b.version_tarea}</td><td>{ESTADOS[b.estado]}</td>
          <td><span className={`distintivo calidad-${b.estado_calidad}`}>{CALIDADES[b.estado_calidad].nombre}</span></td>
          <td>{fecha(b.inicio_utc)}</td><td>{b.vinculos.length || 'Sin vínculo'}</td>
          <td><button className="btn btn-sec btn-pequeno" onClick={() => alAbrir(b)}
            aria-label={`Abrir bloque ${b.id.slice(0, 8)}`}>Abrir</button></td>
        </tr>)}
      </Tabla> : <Aviso>No hay bloques con estos filtros. Cambie los criterios o pulse Limpiar.</Aviso>}
    </EstadoConsulta>
    {elegido && <DetalleBloque key={elegido.id} bloque={consulta.datos?.find(b => b.id === elegido.id) ?? elegido}
      alCambiar={consulta.reintentar} alError={alError} />}
  </>
}
