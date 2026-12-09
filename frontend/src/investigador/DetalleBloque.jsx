import { useCallback, useState } from 'react'
import { api } from '../api.js'
import { Aviso, Dato, EstadoConsulta, Tabla, useConsulta } from '../comunes.jsx'
import { db, fecha, ms, numeroLocal, pct } from '../formato.js'
import { AYUDA_HISTORICO, CALIDADES, ENTORNOS, ESTADOS } from './etiquetas.js'

const FICHA_VACIA = { tipo_sala: 'aula', ocupacion: '', fuente_sonora: '', puertas_abiertas: '', ventanas_abiertas: '',
  temperatura_c: '', iluminacion_lux: '' }
const numero = v => (v === '' ? null : Number(v))
const booleano = v => (v === '' ? null : v === 'true')

export default function DetalleBloque({ bloque, alCambiar, alError }) {
  const [mensaje, setMensaje] = useState(null)
  const [ocupado, setOcupado] = useState('')
  const [confirmar, setConfirmar] = useState(false)
  const [abandonado, setAbandonado] = useState(false)
  const [importacionesNuevas, setImportacionesNuevas] = useState([])
  const [fichasNuevas, setFichasNuevas] = useState([])
  const [vinculosNuevos, setVinculosNuevos] = useState([])
  const { id, sesion_id: sesionId } = bloque
  const cargar = useCallback(signal => Promise.all([
    api.metricasBloque(id, signal), api.fichas(sesionId, signal),
    api.vinculos(id, signal), api.importacionesSesion(sesionId, signal),
  ]), [id, sesionId])
  const consulta = useConsulta(cargar, alError)

  async function ejecutar(seccion, fn, exito) {
    if (ocupado) return
    setOcupado(seccion)
    setMensaje(null)
    try {
      await fn()
      setMensaje({ seccion, tipo: 'exito', texto: exito })
    } catch (error) {
      alError(error)
      setMensaje({ seccion, tipo: 'error', texto: error.message })
    } finally {
      setOcupado('')
    }
  }
  const aviso = seccion => mensaje?.seccion === seccion && <Aviso tipo={mensaje.tipo}>{mensaje.texto}</Aviso>
  const estado = abandonado ? 'abandonado' : bloque.estado
  const cerrado = estado === 'finalizado' || estado === 'interrumpido'

  return <section className="detalle" aria-labelledby="titulo-detalle">
    <h2 id="titulo-detalle" tabIndex={-1}>Bloque B{bloque.orden} · {bloque.codigo_participante}</h2>
    <p className="subtle">Sesión <code>{sesionId}</code> · {ENTORNOS[bloque.entorno]} · {bloque.version_tarea}</p>
    <p><span className={`distintivo calidad-${abandonado ? 'abandonado' : bloque.estado_calidad}`}>
      {CALIDADES[abandonado ? 'abandonado' : bloque.estado_calidad].nombre}
    </span>{' '}{ESTADOS[estado]} · {fecha(bloque.inicio_utc)} → {fecha(bloque.fin_utc)}</p>
    {bloque.estado_calidad === 'historico' && <p className="subtle">{AYUDA_HISTORICO}</p>}
    {bloque.primer_estimulo_utc && <p className="subtle">Ventana de estímulos · {fecha(bloque.primer_estimulo_utc)} → {fecha(bloque.fin_ensayos_utc)}</p>}
    <EstadoConsulta consulta={consulta} cargando="Cargando detalle, ficha e importaciones…">
      {([metricas, fichas, vinculos, importaciones]) => {
        const m = metricas.metricas
        const actuales = [...vinculos, ...vinculosNuevos]
        const historial = [...new Map([...fichas.historial, ...fichasNuevas].map(f => [f.version, f])).values()]
          .sort((a, b) => b.version - a.version)
        const ficha = { vigente: historial[0] ?? fichas.vigente, historial }
        const lista = [...importacionesNuevas, ...importaciones]
        return <>
          <div className="metricas">
            <Dato valor={pct(m.exactitud)} descripcion="Exactitud" /><Dato valor={pct(m.tasa_omision)} descripcion="Omisión" />
            <Dato valor={pct(m.tasa_falsas_alarmas)} descripcion="Falsas alarmas" /><Dato valor={ms(m.mediana_latencia_ms)} descripcion="Mediana de latencia" />
          </div>
          {metricas.calidad?.motivo && <p className="subtle">{metricas.calidad.motivo}</p>}
          {!!metricas.calidad?.motivos?.length && <Aviso>No válido: {metricas.calidad.motivos.join(' ')}</Aviso>}
          {estado === 'en_curso' && <div className="seccion">
            {confirmar ? <><p>Confirme el abandono solo si la evaluación ya no está en ejecución. Se conservarán los ensayos registrados.</p>
              <div className="acciones">
                <button className="btn" disabled={!!ocupado} onClick={() => ejecutar('abandono', async () => {
                  await api.abandonarInvestigador(id)
                  setAbandonado(true)
                  setConfirmar(false)
                  alCambiar()
                }, 'El bloque se registró como abandonado.')}>{ocupado === 'abandono' ? 'Guardando…' : 'Confirmar abandono'}</button>
                <button className="btn btn-sec" disabled={!!ocupado} onClick={() => setConfirmar(false)}>Cancelar</button>
              </div></> : <button className="btn btn-sec" onClick={() => setConfirmar(true)}>Registrar abandono</button>}
          </div>}
          {aviso('abandono')}
          <details className="seccion acustica" open>
            <summary><h3>1. Ficha de sala (por sesión, versionada)</h3></summary>
            <FormularioFicha fichas={ficha} ocupado={ocupado}
              alGuardar={d => ejecutar('ficha', async () => {
                const { ficha: nueva } = await api.guardarFicha(sesionId, d)
                setFichasNuevas(previas => [...previas, nueva])
              }, 'Ficha guardada como versión nueva.')} />
            {aviso('ficha')}
          </details>
          <details className="seccion acustica">
            <summary><h3>2. Importar archivo acústico</h3></summary>
            <FormularioImportacion bloque={bloque} cerrado={cerrado} ocupado={ocupado}
              alImportar={fd => ejecutar('importacion', async () => {
                const creado = await api.importar(sesionId, fd)
                setImportacionesNuevas(previas => [{ ...creado, id: creado.importacion_id }, ...previas])
              }, 'Importación guardada.')} />
            {aviso('importacion')}
          </details>
          <details className="seccion acustica">
            <summary><h3>3. Vincular por fecha y hora</h3></summary>
            <FormularioVinculo bloque={bloque} importaciones={lista} importacionNueva={importacionesNuevas[0]?.id}
              ocupado={ocupado} hayFicha={!!ficha.vigente} cerrado={cerrado} vinculos={actuales}
              alVincular={d => ejecutar('vinculo', async () => {
                const nuevo = await api.vincular(id, d)
                setVinculosNuevos(v => [...v, nuevo])
                alCambiar()
              }, 'Vínculo guardado.')} />
            {aviso('vinculo')}
          </details>
          <ListaVinculos vinculos={actuales} />
          <details className="seccion acustica">
            <summary><h3>Ensayos registrados ({metricas.ensayos.length})</h3></summary>
            {bloque.version_tarea === 'piloto-v1' && metricas.ensayos.some(e => e.latencia_ms === 4.2)
              && <p className="subtle">El registro de {ms(4.2)} es un valor histórico de la aplicación. Conserva su clasificación
                original y no acredita precisión temporal a esa escala.</p>}
            {metricas.ensayos.length ? <Tabla extensa titulo="Registro individual" columnas={['Orden', 'Tipo', 'Clasificación', 'Latencia', 'Interrupción']}>
              {metricas.ensayos.map(e => <tr key={e.orden}><th scope="row">{e.orden}</th><td>{e.tipo_estimulo}</td>
                <td>{e.clasificacion.replaceAll('_', ' ')}</td><td>{ms(e.latencia_ms)}</td><td>{e.motivo_interrupcion || '—'}</td></tr>)}
            </Tabla> : <p>Este bloque aún no tiene ensayos.</p>}
          </details>
        </>
      }}
    </EstadoConsulta>
  </section>
}

function FormularioFicha({ fichas, ocupado, alGuardar }) {
  const [d, setD] = useState(() => Object.fromEntries(Object.entries(FICHA_VACIA)
    .map(([clave, defecto]) => [clave, String(fichas.vigente?.[clave] ?? defecto)])))
  const campo = (k, v) => setD(x => ({ ...x, [k]: v }))
  const enviar = ev => {
    ev.preventDefault()
    alGuardar({ ...d, ocupacion: numero(d.ocupacion), temperatura_c: numero(d.temperatura_c),
      iluminacion_lux: numero(d.iluminacion_lux), puertas_abiertas: booleano(d.puertas_abiertas),
      ventanas_abiertas: booleano(d.ventanas_abiertas) })
  }
  return <form className="acustica" onSubmit={enviar}>

    {fichas?.historial?.length > 0 && <p className="subtle">Versión vigente: {fichas.vigente.version} ·
      {' '}{fichas.vigente.tipo_sala} · registrada {fecha(fichas.vigente.registrado_utc)}
      {fichas.vigente.registrado_por && ` por ${fichas.vigente.registrado_por}`} · historial: {fichas.historial.length} {fichas.historial.length === 1 ? 'versión' : 'versiones'}</p>}
    {fichas.historial.length > 1 && <details>
      <summary>Versiones registradas</summary>
      <ul>{fichas.historial.map(f => <li key={f.version}>Versión {f.version} · {f.tipo_sala} · ocupación {f.ocupacion ?? 'sin registrar'}
        {' · '}{fecha(f.registrado_utc)}{f.version === fichas.vigente.version && ' · vigente'}</li>)}</ul>
    </details>}
    {fichas.vigente && <p className="subtle">El formulario parte de la ficha vigente. Guardar crea una versión y conserva las anteriores.</p>}
    <fieldset disabled={!!ocupado}><div className="form-grid">
      <label htmlFor="f-tipo">Tipo de sala<select id="f-tipo" value={d.tipo_sala} onChange={e => campo('tipo_sala', e.target.value)}>
        <option value="aula">Aula</option><option value="biblioteca">Biblioteca</option><option value="otra">Otra</option></select></label>
      <label htmlFor="f-ocupacion">Ocupación (personas, opcional)<input id="f-ocupacion" type="number" min="0" max="1000"
        value={d.ocupacion} onChange={e => campo('ocupacion', e.target.value)} /></label>
      <label htmlFor="f-fuente">Fuente sonora (opcional)<input id="f-fuente" maxLength={120} value={d.fuente_sonora}
        onChange={e => campo('fuente_sonora', e.target.value)} /></label>
      {[['puertas_abiertas', 'Puertas abiertas'], ['ventanas_abiertas', 'Ventanas abiertas']].map(([k, t]) =>
        <label key={k} htmlFor={`f-${k}`}>{t}<select id={`f-${k}`} value={d[k]} onChange={e => campo(k, e.target.value)}>
          <option value="">No registrado</option><option value="true">Sí</option><option value="false">No</option></select></label>)}
      <label htmlFor="f-temp">Temperatura °C (opcional)<input id="f-temp" type="number" step="0.1" min="-10" max="60"
        value={d.temperatura_c} onChange={e => campo('temperatura_c', e.target.value)} /></label>
      <label htmlFor="f-lux">Iluminación lux (opcional; requiere luxómetro)<input id="f-lux" type="number" min="0" max="200000"
        step="any" value={d.iluminacion_lux} onChange={e => campo('iluminacion_lux', e.target.value)} /></label>
    </div><button className="btn" type="submit">{ocupado === 'ficha' ? 'Guardando ficha…' : 'Guardar nueva versión de la ficha'}</button></fieldset>
  </form>
}

function FormularioImportacion({ bloque, cerrado, ocupado, alImportar }) {
  const [archivo, setArchivo] = useState(null)
  const [d, setD] = useState({ zona_horaria: 'UTC', desfase_s: '', intervalo_s: '1', metodo_desfase: '',
    posicion: '', altura_m: '', ponderacion_temporal: 'desconocida', verificacion_realizada: '', verificacion_detalle: '',
    equipo_serie: '', clase_iec: '' })
  const campo = (k, v) => setD(x => ({ ...x, [k]: v }))
  const enviar = ev => {
    ev.preventDefault()
    const fd = new FormData()
    fd.append('archivo', archivo)
    fd.append('sintetico', 'true')
    Object.entries(d).forEach(([k, v]) => { if (v !== '') fd.append(k, v) })
    alImportar(fd)
  }
  return <form className="acustica" onSubmit={enviar}>
    {cerrado && <a className="btn btn-sec" href={api.urlExcelDemo(bloque.id)} download>Descargar Excel sintético de este bloque</a>}
    <p className="subtle">Este formulario admite el XLSX sintético del bloque. Usa UTC, intervalos de 1 s y un reloj
      simulado atrasado 2 s con desfase +2 s. Los datos instrumentales requieren el procedimiento de prueba del WT1355A.</p>
    <fieldset disabled={!!ocupado}><div className="form-grid">
      <label htmlFor="i-archivo">Archivo .xlsx<input id="i-archivo" key={bloque.id} type="file" accept=".xlsx" required
        onChange={e => setArchivo(e.target.files[0])} /></label>
      <label htmlFor="i-zona">Zona horaria del archivo<select id="i-zona" value={d.zona_horaria}
        onChange={e => campo('zona_horaria', e.target.value)}><option>UTC</option><option>America/Guayaquil</option></select></label>
      <label htmlFor="i-desfase">Desfase medido a sumar (s)<input id="i-desfase" type="number" step="any" required
        value={d.desfase_s} onChange={e => campo('desfase_s', e.target.value)} /></label>
      <div className="campo-con-ayuda"><label htmlFor="i-metodo">Cómo se midió el desfase<input id="i-metodo" required maxLength={200}
        value={d.metodo_desfase} aria-describedby="i-metodo-ayuda" onChange={e => campo('metodo_desfase', e.target.value)} /></label>
        <small className="subtle" id="i-metodo-ayuda">Ejemplo: comparación del reloj del equipo con el reloj de referencia.</small></div>
      <label htmlFor="i-intervalo">Intervalo de registro (s)<input id="i-intervalo" type="number" min="1" max="60" required
        value={d.intervalo_s} onChange={e => campo('intervalo_s', e.target.value)} /></label>
      <label htmlFor="i-pond">Ponderación temporal<select id="i-pond" value={d.ponderacion_temporal}
        onChange={e => campo('ponderacion_temporal', e.target.value)}><option value="desconocida">Desconocida</option>
        <option value="F">Fast</option><option value="S">Slow</option><option value="I">Impulse</option></select></label>
      <label htmlFor="i-posicion">Posición del sonómetro<input id="i-posicion" maxLength={160} value={d.posicion}
        onChange={e => campo('posicion', e.target.value)} /></label>
      <label htmlFor="i-altura">Altura (m)<input id="i-altura" type="number" step="0.01" min="0" max="5" value={d.altura_m}
        onChange={e => campo('altura_m', e.target.value)} /></label>
      <label htmlFor="i-serie">N.º de serie del equipo<input id="i-serie" maxLength={60} value={d.equipo_serie}
        onChange={e => campo('equipo_serie', e.target.value)} /></label>
      <label htmlFor="i-clase">Clase IEC 61672-1 (si está confirmada)<input id="i-clase" maxLength={40} value={d.clase_iec}
        onChange={e => campo('clase_iec', e.target.value)} /></label>
      <label htmlFor="i-verif">Verificación con calibrador<select id="i-verif" value={d.verificacion_realizada}
        onChange={e => campo('verificacion_realizada', e.target.value)}><option value="">No informado</option>
        <option value="true">Sí</option><option value="false">No</option></select></label>
      <label htmlFor="i-verif-det">Detalle de la verificación<input id="i-verif-det" maxLength={200} value={d.verificacion_detalle}
        onChange={e => campo('verificacion_detalle', e.target.value)} /></label>
      <label className="check" htmlFor="i-sint"><input id="i-sint" type="checkbox" checked readOnly disabled />
        Archivo sintético (obligatorio en esta versión)</label>
    </div><button className="btn" type="submit" disabled={!archivo}>{ocupado === 'importacion' ? 'Importando…' : 'Importar a PostgreSQL'}</button></fieldset>
  </form>
}

function FormularioVinculo({ bloque, importaciones, importacionNueva, ocupado, hayFicha, cerrado, vinculos, alVincular }) {
  const v2Disponible = !!bloque.primer_estimulo_utc && !!bloque.fin_ensayos_utc
  const opciones = [
    ...(v2Disponible ? [['ventana-estimulos-v2', 'v2 · primer estímulo → fin del último ensayo']] : []),
    ...(bloque.estado === 'finalizado' ? [['ventana-servidor-v1', 'v1 · servidor (método del Hito 3)']] : []),
  ]
  const disponibles = opciones.filter(([k]) => !vinculos.some(v => v.metodo_ventana === k))
  const [metodoElegido, setMetodo] = useState('')
  const [seleccion, setSeleccion] = useState('')
  const metodo = disponibles.some(([k]) => k === metodoElegido) ? metodoElegido : disponibles[0]?.[0] || ''
  const importacion = seleccion || importacionNueva || ''
  if (!cerrado) return <p>La vinculación está disponible cuando el bloque termina.</p>
  return <div>
    <label className="campo">Importación de esta sesión<select value={importacion} onChange={e => setSeleccion(e.target.value)}>
      <option value="">Seleccione una importación</option>
      {importaciones.map(i => <option key={i.id} value={i.id}>Importación {i.id} · {i.sintetico ? 'Sintética' : 'No sintética'} · desfase {numeroLocal(i.desfase_s, 's')}</option>)}
    </select></label>
    <label htmlFor="v-metodo" className="campo">Método de delimitación<select id="v-metodo" value={metodo}
      disabled={!disponibles.length} onChange={e => setMetodo(e.target.value)}>
      {!disponibles.length && <option value="">Sin métodos disponibles</option>}
      {opciones.map(([k, t]) => <option key={k} value={k} disabled={!disponibles.some(([m]) => m === k)}>{t}</option>)}</select></label>
    {!hayFicha && <p className="subtle">Registre primero la ficha de sala.</p>}
    {!importaciones.length && <p className="subtle">Importe primero un archivo para esta sesión.</p>}
    {!disponibles.length && <p className="subtle">Revise los vínculos guardados de este bloque.</p>}
    <button className="btn" disabled={!!ocupado || !importacion || !hayFicha || !metodo}
      onClick={() => alVincular({ importacion_id: Number(importacion), metodo_ventana: metodo })}>
      {ocupado === 'vinculo' ? 'Calculando…' : 'Calcular y vincular'}</button>
  </div>
}

function ListaVinculos({ vinculos }) {
  if (!vinculos.length) return null
  return <section className="acustica"><h3>Vínculos guardados</h3>
    {vinculos.map(v => <div key={v.metodo_ventana} className="vinculo">
      <p><strong>{v.metodo_ventana}</strong> · importación {v.importacion_id} · {v.sintetico ? 'SINTÉTICO' : 'No sintético'} ·
        {' '}{fecha(v.inicio_utc)} → {fecha(v.fin_utc)}</p>
      <div className="metricas">
        <Dato valor={db(v.indicadores.laeq_dba)} descripcion="LAeq,T estimado" />
        <Dato valor={db(v.indicadores.lamax_dba)} descripcion="LAmax aproximado (proxy)" />
        <Dato valor={db(v.indicadores.la90_dba)} descripcion="LA90 estimado" />
        <Dato valor={`${numeroLocal(v.indicadores.cobertura_s)} / ${numeroLocal(v.indicadores.duracion_s, 's')}`} descripcion={`Cobertura · ${v.indicadores.n_intervalos} intervalos`} />
      </div>
      <p className="subtle">Indicadores calculados a partir de niveles de intervalo; no son indicadores instrumentales del
        sonómetro ni permiten inferir efectos del ruido.</p>
    </div>)}
  </section>
}
