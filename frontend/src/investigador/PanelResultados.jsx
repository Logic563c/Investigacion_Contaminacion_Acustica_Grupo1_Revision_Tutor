import { useCallback, useMemo, useState } from 'react'
import { api } from '../api.js'
import { Aviso, EstadoConsulta, Tabla, useConsulta } from '../comunes.jsx'
import { db, fecha, ms, numeroLocal, pct } from '../formato.js'
import { AYUDA_HISTORICO, CALIDADES, ENTORNOS, ESTADOS, METODOS, VERSIONES } from './etiquetas.js'
import { GraficoIntervalos, GraficosBloques } from './Graficos.jsx'

const VACIO = []
const ARCHIVOS = {
  bloques: 'Resultados por bloque', ensayos: 'Ensayos individuales', intervalos: 'Intervalos acústicos',
  vinculos: 'Resumen de vínculos', diccionario: 'Diccionario de datos',
}
const CONTEOS = [
  ['n_aciertos', 'Aciertos'], ['n_omisiones', 'Omisiones'], ['n_falsas_alarmas', 'Falsas alarmas'],
  ['n_rechazos_correctos', 'Rechazos correctos'], ['n_ensayos_validos', 'Válidos'], ['n_interrumpidos', 'Interrumpidos'],
  ['n_anticipadas', 'Anticipadas'], ['n_fuera_de_ventana', 'Fuera de ventana'], ['n_ensayos_recibidos', 'Recibidos'],
]
const ACONDICIONAMIENTO = {
  tipo_sala: 'Tipo de sala', ocupacion: 'Ocupación', fuente_sonora: 'Fuente sonora',
  puertas_abiertas: 'Puertas abiertas', ventanas_abiertas: 'Ventanas abiertas',
  temperatura_c: 'Temperatura (°C)', iluminacion_lux: 'Iluminación (lux)',
}
const PERCEPCION = { molestia_ruido: 'Molestia por ruido', concentracion_percibida: 'Concentración percibida', estado_animo: 'Estado de ánimo' }

export function Calidad({ clave }) {
  return <span className={`distintivo calidad-${clave}`}>{CALIDADES[clave].nombre}</span>
}

function Exportaciones({ filtros, alError }) {
  const [ocupado, setOcupado] = useState('')
  const [mensaje, setMensaje] = useState(null)
  async function descargar(tipo) {
    if (ocupado) return
    setOcupado(tipo)
    setMensaje(null)
    try {
      if (tipo === 'excel') await api.descargarExcel(filtros)
      else await api.descargarCsv(tipo, tipo === 'diccionario' ? {} : filtros)
      setMensaje({ tipo: 'exito', texto: `Descarga iniciada · ${tipo === 'excel' ? 'Excel' : ARCHIVOS[tipo]}.` })
    } catch (error) {
      alError(error)
      setMensaje({ tipo: 'error', texto: error.message })
    } finally {
      setOcupado('')
    }
  }
  return <section className="seccion exportaciones" aria-labelledby="titulo-exportar">
    <h2 id="titulo-exportar">Exportar resultados</h2>
    <p>Alcance: {ENTORNOS[filtros.entorno]} · sesión seleccionada
      {filtros.bloque && ' · un bloque'}{filtros.version && ` · ${filtros.version}`}{filtros.estado && ` · ${ESTADOS[filtros.estado]}`}.</p>
    <p className="subtle">Los archivos acústicos incluyen todos los métodos guardados. Resultados por bloque usa v2 si está disponible y v1 como alternativa.</p>
    <button type="button" className="btn" disabled={!!ocupado} onClick={() => descargar('excel')}>
      {ocupado === 'excel' ? 'Descargando Excel…' : 'Descargar Excel (.xlsx)'}
    </button>
    <h3>Archivos CSV individuales</h3>
    <div className="acciones">
      {Object.entries(ARCHIVOS).map(([tipo, titulo]) => <button type="button" className="btn btn-sec" key={tipo}
        disabled={!!ocupado} onClick={() => descargar(tipo)}>{ocupado === tipo ? `Descargando ${titulo.toLowerCase()}…` : titulo}</button>)}
    </div>
    {mensaje && <Aviso tipo={mensaje.tipo}>{mensaje.texto}</Aviso>}
  </section>
}

function Contexto({ ficha, percepcion, historicas }) {
  function lista(valores, etiquetas) {
    return <dl className="definiciones">{Object.entries(etiquetas).map(([k, titulo]) => <div key={k}>
      <dt>{titulo}</dt><dd>{typeof valores[k] === 'boolean' ? (valores[k] ? 'Sí' : 'No')
        : typeof valores[k] === 'number' ? numeroLocal(valores[k]) : valores[k] || 'Sin registrar'}</dd>
    </div>)}</dl>
  }
  return <div className="dos contexto">
    <section className="seccion">
      <h3>Ficha vigente de la sesión</h3>
      {ficha ? <><p>Versión {ficha.version} · {ficha.registrado_utc ? fecha(ficha.registrado_utc) : 'Fecha no registrada'}</p>
        {lista(ficha, ACONDICIONAMIENTO)}</> : <p>La sesión aún no tiene ficha de sala.</p>}
    </section>
    <section className="seccion">
      <h3>Cuestionario de percepción</h3>
      {percepcion ? <><p>{percepcion.version_escala} · escala 1–5</p>{lista(percepcion, PERCEPCION)}</>
        : <p>Este bloque aún no tiene cuestionario asociado.</p>}
      {historicas.map(p => <details key={p.id} className="alternativa-grafico">
        <summary>Respuesta histórica de la sesión · sin bloque asociado</summary>
        <p>{p.version_escala} · escala 1–5</p>{lista(p, PERCEPCION)}
      </details>)}
    </section>
  </div>
}

function Acustica({ bloque, entorno, metodo, alError }) {
  const [metodoDetalle, setMetodoDetalle] = useState('')
  const vinculo = bloque.vinculos.find(v => v.metodo_ventana === (metodoDetalle || metodo)) ?? bloque.vinculos[0]
  const cargar = useCallback(signal => vinculo
    ? api.intervalosResultados(bloque.id, vinculo.metodo_ventana, entorno, signal)
    : Promise.resolve([]), [bloque.id, vinculo, entorno])
  const consulta = useConsulta(cargar, alError)

  return <section className="seccion">
    <h3>Vinculación acústica del bloque</h3>
    {!vinculo ? <p>Este bloque aún no tiene un vínculo acústico. Puede registrarlo desde Bloques.</p> : <>
      <label className="campo">Método del bloque<select value={vinculo.metodo_ventana} onChange={e => setMetodoDetalle(e.target.value)}>
        {bloque.vinculos.map(v => <option key={v.metodo_ventana}>{v.metodo_ventana}</option>)}
      </select></label>
      <p><span className="distintivo">{vinculo.sintetico ? 'SINTÉTICO' : 'No sintético'}</span>{' '}
        Importación {vinculo.importacion_id} · {vinculo.version_indicadores} · desfase {numeroLocal(vinculo.desfase_s, 's')}</p>
      <dl className="definiciones">
        <div><dt>LAeq,T estimado</dt><dd>{db(vinculo.indicadores.laeq_dba)}</dd></div>
        <div><dt>LAmax proxy</dt><dd>{db(vinculo.indicadores.lamax_dba)}</dd></div>
        <div><dt>LA90 estimado</dt><dd>{db(vinculo.indicadores.la90_dba)}</dd></div>
        <div><dt>Cobertura</dt><dd>{pct(vinculo.indicadores.cobertura_proporcion)}</dd></div>
        <div><dt>Segundos cubiertos / duración</dt><dd>{numeroLocal(vinculo.indicadores.cobertura_s)} / {numeroLocal(vinculo.indicadores.duracion_s)}</dd></div>
        <div><dt>Intervalos acústicos</dt><dd>{vinculo.indicadores.n_intervalos ?? 'NC'}</dd></div>
      </dl>
      <EstadoConsulta consulta={consulta} cargando="Cargando intervalos acústicos…">
        {intervalos => <GraficoIntervalos vinculo={vinculo} intervalos={intervalos} />}
      </EstadoConsulta>
    </>}
  </section>
}

function ResultadosSesion({ id, filtros, alError }) {
  const [bloqueId, setBloqueId] = useState('')
  const [soloBloque, setSoloBloque] = useState(false)
  const [metodoSeleccion, setMetodoSeleccion] = useState('')
  const { entorno, version, estado } = filtros
  const cargar = useCallback(signal => api.resultadosSesion(id, { entorno, version, estado }, signal), [id, entorno, version, estado])
  const consulta = useConsulta(cargar, alError)
  const bloques = consulta.datos?.bloques ?? VACIO
  const bloque = bloques.find(b => b.id === bloqueId) ?? bloques[0]
  const metodos = useMemo(() => METODOS.filter(k => bloques.some(b => b.vinculos.some(v => v.metodo_ventana === k))), [bloques])
  const metodo = metodos.includes(metodoSeleccion) ? metodoSeleccion : metodos[0]
  const porBloque = useMemo(() => Object.fromEntries(bloques.map(b => [
    b.id, b.vinculos.find(v => v.metodo_ventana === metodo),
  ])), [bloques, metodo])
  return <EstadoConsulta consulta={consulta} cargando="Cargando resultados de la sesión…">
    {datos => <section className="resultados" aria-labelledby="titulo-resultados">
      <header className="seccion cabecera-resultados">
        <div><h2 id="titulo-resultados">Resultados de la sesión</h2>
          <p><strong>{datos.sesion.codigo_participante}</strong> · {fecha(datos.sesion.fecha_inicio_utc)} · {ENTORNOS[entorno]}</p>
          <p className="subtle id-sesion"><code>{id}</code></p></div>
        <div className="acciones">
          <span className="distintivo">{bloques.length} {bloques.length === 1 ? 'bloque' : 'bloques'}</span>
          <a className="btn btn-sec" href="#titulo-exportar">Ir a descargas</a>
        </div>
      </header>
      {bloques.length ? <>
        <div className="seccion">
          <h3>Desempeño por bloque</h3>
          <p className="subtle">NC significa no calculable o sin registro. La calidad y la versión acompañan cada bloque.</p>
          {bloques.some(b => b.estado_calidad === 'historico') && <p className="subtle">{AYUDA_HISTORICO}</p>}
          <Tabla titulo="Métricas cognitivas" columnas={['Bloque', 'Estado y calidad', 'Versión', 'Exactitud', 'Omisiones', 'Falsas alarmas', 'Mediana']}>
            {bloques.map(b => <tr key={b.id} className={b === bloque ? 'fila-activa' : ''}>
              <th scope="row">B{b.orden}</th><td><Calidad clave={b.estado_calidad} /><small className="linea">{ESTADOS[b.estado]}</small></td>
              <td>{b.version_tarea}</td><td>{pct(b.metricas.exactitud)}</td><td>{pct(b.metricas.tasa_omision)}</td>
              <td>{pct(b.metricas.tasa_falsas_alarmas)}</td><td>{ms(b.metricas.mediana_latencia_ms)}</td>
            </tr>)}
          </Tabla>
        </div>
        <section className="seccion" aria-labelledby="titulo-graficos">
          <h3 id="titulo-graficos">Gráficos descriptivos</h3>
          {metodos.length > 0 && <label className="campo">Método del gráfico acústico<select value={metodo}
            onChange={e => setMetodoSeleccion(e.target.value)}>{metodos.map(k => <option key={k}>{k}</option>)}</select></label>}
          <GraficosBloques bloques={bloques} porBloque={porBloque} metodo={metodo} />
        </section>
        <section className="seccion">
          <h3>Detalle y contexto</h3>
          <label className="campo">Bloque del detalle<select value={bloque.id} onChange={e => setBloqueId(e.target.value)}>
            {bloques.map(b => <option key={b.id} value={b.id}>B{b.orden} · {CALIDADES[b.estado_calidad].nombre}</option>)}
          </select></label>
          {bloque.calidad.motivos?.length > 0 && <Aviso>{bloque.calidad.motivos.join(' ')}</Aviso>}
          {bloque.calidad.motivo && <p>{bloque.calidad.motivo}</p>}
          {bloque.motivo_abandono && <p>Motivo registrado del abandono: {bloque.motivo_abandono.replaceAll('_', ' ')}.</p>}
          <dl className="definiciones conteos">{CONTEOS.map(([k, titulo]) => <div key={k}>
            <dt>{titulo}</dt><dd>{bloque.metricas[k] ?? 'NC'}</dd></div>)}</dl>
        </section>
        <Contexto ficha={bloque.ficha_vigente} percepcion={bloque.percepcion} historicas={datos.percepciones_historicas} />
        <Acustica key={`${bloque.id}:${metodo}`} bloque={bloque} entorno={entorno} metodo={metodo} alError={alError} />
      </> : <Aviso>La sesión no tiene bloques con los filtros seleccionados.</Aviso>}
      <label className="check"><input type="checkbox" checked={soloBloque && !!bloque} disabled={!bloque}
        onChange={e => setSoloBloque(e.target.checked)} /> Exportar solo el bloque del detalle</label>
      <Exportaciones key={`${id}:${version}:${estado}:${bloqueId}`} filtros={{ ...filtros, sesion: id, bloque: soloBloque ? bloque?.id : '' }} alError={alError} />
    </section>}
  </EstadoConsulta>
}

const FILTROS = { entorno: 'demo', version: '', estado: '', buscar: '' }
export default function PanelResultados({ alError }) {
  const [borrador, setBorrador] = useState(FILTROS)
  const [filtros, setFiltros] = useState(FILTROS)
  const [pagina, setPagina] = useState(1)
  const [id, setId] = useState('')
  const cargar = useCallback(signal => api.sesionesResultados({ ...filtros, pagina }, signal), [filtros, pagina])
  const consulta = useConsulta(cargar, alError)
  function filtrar(e) {
    e.preventDefault()
    setId('')
    setPagina(1)
    setFiltros({ ...borrador, buscar: borrador.buscar.trim() })
  }
  const actualizar = e => setBorrador(x => ({ ...x, [e.target.name]: e.target.value }))
  return <section aria-labelledby="titulo-sesiones">
    <h2 id="titulo-sesiones">Sesiones y resultados</h2>
    <p>Seleccione una sesión seudónima para consultar sus bloques y descargar sus datos.</p>
    <form className="filtros" onSubmit={filtrar}>
      <label className="campo">Buscar por código o UUID<input name="buscar" value={borrador.buscar} onChange={actualizar} maxLength={36} /></label>
      <label className="campo">Entorno<select name="entorno" value={borrador.entorno} onChange={actualizar}>
        {Object.entries(ENTORNOS).map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></label>
      <label className="campo">Versión de tarea<select name="version" value={borrador.version} onChange={actualizar}>
        <option value="">Todas las versiones</option>{VERSIONES.map(v => <option key={v}>{v}</option>)}</select></label>
      <label className="campo">Estado del bloque<select name="estado" value={borrador.estado} onChange={actualizar}>
        <option value="">Todos los estados</option>{Object.entries(ESTADOS).map(([k, t]) => <option key={k} value={k}>{t}</option>)}
      </select></label>
      <div className="acciones"><button className="btn" type="submit" disabled={consulta.cargando}>Aplicar filtros</button>
        <button className="btn btn-sec" type="button" onClick={() => { setBorrador(FILTROS); setFiltros(FILTROS); setPagina(1); setId('') }}>Limpiar</button></div>
    </form>
    <EstadoConsulta consulta={consulta} cargando="Buscando sesiones…">
      {datos => datos.sesiones.length ? <div className="selector-sesion">
        <label className="campo">Sesión seudónima<select value={id} onChange={e => setId(e.target.value)}>
          <option value="">Seleccione una sesión</option>
          {datos.sesiones.map(s => <option key={s.id} value={s.id}>
            {s.codigo_participante} · {fecha(s.fecha_inicio_utc)} · {s.id.slice(0, 8)} · {s.n_bloques} {s.n_bloques === 1 ? 'bloque' : 'bloques'}
          </option>)}
        </select></label>
        {(pagina > 1 || datos.hay_siguiente) && <div className="acciones">
          <button className="btn btn-sec" type="button" disabled={pagina === 1} onClick={() => { setId(''); setPagina(p => p - 1) }}>Anterior</button>
          <span>Página {pagina}</span>
          <button className="btn btn-sec" type="button" disabled={!datos.hay_siguiente} onClick={() => { setId(''); setPagina(p => p + 1) }}>Siguiente</button>
        </div>}
      </div> : <Aviso>No hay sesiones con estos filtros. Cambie los criterios o pulse Limpiar.</Aviso>}
    </EstadoConsulta>
    {id && <ResultadosSesion key={id} id={id} filtros={filtros} alError={alError} />}
  </section>
}
