import { useCallback, useState } from 'react'
import { api } from '../api.js'
import { Aviso, EstadoConsulta, useConsulta } from '../comunes.jsx'
import { GraficoInstrumental } from './Graficos.jsx'

export default function Instrumentacion({ alError }) {
  const [elegida, elegir] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [aviso, setAviso] = useState(null)
  const listado = useConsulta(api.tomasInstrumentales, alError)

  async function importar(evento) {
    evento.preventDefault()
    if (enviando) return
    const formulario = evento.currentTarget
    setEnviando(true)
    setAviso(null)
    try {
      const toma = await api.importarToma(new FormData(formulario))
      formulario.reset()
      elegir(String(toma.id))
      listado.reintentar()
      setAviso({ mensaje: `Se guardaron ${toma.registros} registros.` })
    } catch (error) {
      alError(error)
      if (error.estado === 409 && error.datos?.id) elegir(String(error.datos.id))
      setAviso({ tipo: 'error', mensaje: error.message })
    } finally {
      setEnviando(false)
    }
  }

  return <section aria-labelledby="titulo-instrumental">
    <h2 id="titulo-instrumental">Tomas instrumentales</h2>
    <p>Pruebas técnicas del WT1355A sin participantes. Validación metrológica pendiente.</p>
    <form onSubmit={importar} className="form-estrecho" aria-busy={enviando}>
      <label className="campo">CSV técnico<input type="file" name="archivo" accept=".csv" required /></label>
      <label className="campo">Manifiesto de procedencia<input type="file" name="procedencia" accept=".json" required /></label>
      <button type="submit" className="btn" disabled={enviando}>{enviando ? 'Importando…' : 'Importar toma'}</button>
    </form>
    {aviso && <Aviso tipo={aviso.tipo}>{aviso.mensaje}</Aviso>}
    <EstadoConsulta consulta={listado} cargando="Cargando tomas instrumentales…">
      {tomas => tomas.length ? <label className="campo">Toma registrada
        <select value={elegida || String(tomas[0].id)} onChange={evento => elegir(evento.target.value)}>
          {tomas.map(toma => <option key={toma.id} value={String(toma.id)}>
            Toma {toma.id} · {toma.inicio_reloj_instrumento.replace('T', ' ')}
          </option>)}
        </select>
      </label> : <p>Aún no hay tomas instrumentales importadas.</p>}
    </EstadoConsulta>
    {(elegida || listado.datos?.[0]) && <DetalleToma key={elegida || listado.datos[0].id}
      id={elegida || listado.datos[0].id} alError={alError} />}
  </section>
}

function DetalleToma({ id, alError }) {
  const cargar = useCallback(signal => api.tomaInstrumental(id, signal), [id])
  const consulta = useConsulta(cargar, alError)
  const [errorDescarga, setErrorDescarga] = useState('')

  async function descargar() {
    setErrorDescarga('')
    try { await api.descargarToma(id) } catch (error) {
      setErrorDescarga(error.message)
      alError(error)
    }
  }

  return <EstadoConsulta consulta={consulta} cargando="Cargando serie instrumental…">
    {toma => <>
      <p>{toma.registros} registros · periodo {toma.intervalo_s} s · inicio según reloj del instrumento{' '}
        {toma.inicio_reloj_instrumento.replace('T', ' ')}. Las marcas se derivan del inicio y carecen de zona horaria.</p>
      <GraficoInstrumental toma={toma} />
      <details className="alternativa-grafico">
        <summary>Procedencia y huellas</summary>
        <dl>
          <dt>Origen</dt><dd>Extracción directa USB HID</dd>
          <dt>Contrato y decodificador</dt><dd>{toma.contrato} · {toma.perfil_decodificador}</dd>
          <dt>CSV técnico</dt><dd><code>{toma.sha256_csv}</code></dd>
          <dt>Manifiesto de procedencia</dt><dd><code>{toma.sha256_manifiesto}</code></dd>
          <dt>Bitácora del intercambio</dt><dd><code>{toma.sha256_intercambio}</code></dd>
          <dt>Reportes IN de Windows</dt><dd><code>{toma.sha256_entrada_windows}</code></dd>
          <dt>Entrada normalizada</dt><dd><code>{toma.sha256_entrada_normalizada}</code></dd>
        </dl>
      </details>
      {errorDescarga && <Aviso tipo="error">{errorDescarga}</Aviso>}
      <button className="btn btn-sec" type="button" onClick={descargar}>Descargar CSV con procedencia</button>
    </>}
  </EstadoConsulta>
}
