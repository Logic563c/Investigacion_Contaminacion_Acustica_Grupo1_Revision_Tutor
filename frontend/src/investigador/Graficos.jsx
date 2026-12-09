import { memo, useEffect, useRef } from 'react'
import { Chart, BarController, BarElement, ScatterController, PointElement,
  CategoryScale, LinearScale, Legend, Tooltip } from 'chart.js'
import { LOCALE, numeroLocal } from '../formato.js'
import { Tabla } from '../comunes.jsx'
import { CALIDADES } from './etiquetas.js'

Chart.register(BarController, BarElement, ScatterController, PointElement, CategoryScale, LinearScale, Legend, Tooltip)

const COLORES = ['#14698b', '#946315', '#805181']
const segundos = (fecha, inicio) => {
  const fraccion = valor => Number(valor.match(/\.(\d+)/)?.[1]?.padEnd(6, '0') || 0)
  const entero = valor => Date.parse(valor.replace(/\.\d+/, ''))
  return (entero(fecha) - entero(inicio)) / 1000 + (fraccion(fecha) - fraccion(inicio)) / 1000000
}

function Figura({ titulo, subtitulo, configuracion, children }) {
  const lienzo = useRef(null)
  useEffect(() => {
    if (!configuracion) return undefined
    const grafico = new Chart(lienzo.current, configuracion)
    return () => grafico.destroy()
  }, [configuracion])
  return <figure className="grafico">
    <figcaption><strong>{titulo}</strong>{subtitulo && <span>{subtitulo}</span>}</figcaption>
    {configuracion ? <div className="grafico-lienzo"><canvas ref={lienzo} aria-hidden="true" /></div>
      : <p className="estado-vacio">No hay valores calculables para graficar.</p>}
    <details className="alternativa-grafico">
      <summary>Tabla de datos</summary>
      {children}
    </details>
  </figure>
}

const EJES = { ticks: { color: '#334c64' }, grid: { color: '#dce5ec' } }
const tituloEje = text => ({ display: true, text, color: '#334c64' })
const OPCIONES = {
  responsive: true, maintainAspectRatio: false, animation: false, locale: LOCALE,
  plugins: { legend: { labels: { color: '#183047', boxWidth: 14, boxHeight: 10 } } },
}

export const GraficoInstrumental = memo(function GraficoInstrumental({ toma }) {
  const configuracion = {
    type: 'scatter',
    data: { datasets: [{ label: 'Nivel indicado', backgroundColor: COLORES[0], pointRadius: 3,
      data: toma.niveles.map(nivel => ({ x: (nivel.registro - 1) * toma.intervalo_s, y: Number(nivel.nivel_indicado_db) })) }] },
    options: {
      ...OPCIONES,
      plugins: { ...OPCIONES.plugins, tooltip: { callbacks: {
        title: puntos => toma.niveles[puntos[0].dataIndex].hora_reloj_instrumento_derivada.replace('T', ' '),
        label: punto => numeroLocal(punto.parsed.y, 'dB'),
      } } },
      scales: {
        x: { ...EJES, min: 0, title: tituloEje('Segundos desde el inicio') },
        y: { ...EJES, title: tituloEje('Nivel indicado (dB)') },
      },
    },
  }
  return <Figura titulo="Serie de niveles indicados" subtitulo={`USB HID · ${toma.equipo_modelo} · ${toma.ponderacion_frecuencial}/${toma.ponderacion_temporal}`}
    configuracion={configuracion}>
    <Tabla titulo="Registros instrumentales en orden de captura" columnas={['Registro', 'Reloj del instrumento', 'Nivel indicado (dB)']} extensa>
      {toma.niveles.map(nivel => <tr key={nivel.registro}>
        <th scope="row">{nivel.registro}</th>
        <td>{nivel.hora_reloj_instrumento_derivada.replace('T', ' ')}</td>
        <td>{numeroLocal(Number(nivel.nivel_indicado_db))}</td>
      </tr>)}
    </Tabla>
  </Figura>
})
function Barras({ bloques, titulo, subtitulo, series, unidad, maximo }) {
  const labels = bloques.map(b => [`B${b.orden}`, CALIDADES[b.estado_calidad].grafico])
  const datasets = series.map(({ etiqueta, valor }, i) => ({
    label: etiqueta, data: bloques.map(valor), backgroundColor: COLORES[i],
    borderColor: COLORES[i], borderRadius: 3, maxBarThickness: 34,
  }))
  const tieneValores = datasets.some(s => s.data.some(Number.isFinite))
  const configuracion = tieneValores ? { type: 'bar', data: { labels, datasets }, options: {
    ...OPCIONES,
    scales: { x: { ...EJES, ticks: { ...EJES.ticks, maxRotation: 0 }, title: tituloEje('Bloque y calidad') },
      y: { ...EJES, beginAtZero: true, max: maximo, title: tituloEje(unidad) } },
    plugins: { ...OPCIONES.plugins, legend: { ...OPCIONES.plugins.legend, display: series.length > 1 } },
  } } : null
  return <Figura titulo={titulo} subtitulo={subtitulo} configuracion={configuracion}>
    <Tabla titulo={titulo} columnas={['Bloque', 'Calidad', ...series.map(s => s.etiqueta)]}>
      {bloques.map(b => <tr key={b.id}><th scope="row">B{b.orden}</th><td>{CALIDADES[b.estado_calidad].nombre}</td>
        {series.map(s => <td key={s.etiqueta}>{numeroLocal(s.valor(b), unidad)}</td>)}</tr>)}
    </Tabla>
  </Figura>
}

const tasa = clave => b => b.metricas[clave] == null ? null : b.metricas[clave] * 100
const indicadores = [
  ['LAeq,T estimado', 'laeq_dba'], ['LAmax proxy', 'lamax_dba'], ['LA90 estimado', 'la90_dba'],
]
export const GraficosBloques = memo(function GraficosBloques({ bloques, metodo, porBloque }) {
  return <div className="graficos">
    <Barras bloques={bloques} titulo="Exactitud, omisiones y falsas alarmas" unidad="%" maximo={100}
      series={[{ etiqueta: 'Exactitud', valor: tasa('exactitud') }, { etiqueta: 'Omisiones', valor: tasa('tasa_omision') },
        { etiqueta: 'Falsas alarmas', valor: tasa('tasa_falsas_alarmas') }]} />
    <Barras bloques={bloques} titulo="Mediana de latencia de aciertos" unidad="ms"
      series={[{ etiqueta: 'Mediana de latencia', valor: b => b.metricas.mediana_latencia_ms ?? null }]} />
    <Barras bloques={bloques} titulo="Indicadores acústicos por bloque"
      subtitulo={metodo ? `${metodo} · eje dB(A) desde 0` : 'Sin vínculos acústicos'}
      unidad="dB(A)" series={indicadores.map(([etiqueta, clave]) => ({
        etiqueta, valor: b => porBloque[b.id]?.indicadores[clave] ?? null,
      }))} />
  </div>
})

export const GraficoIntervalos = memo(function GraficoIntervalos({ vinculo, intervalos }) {
  const puntos = intervalos.map(f => ({ x: segundos(f.inicio_solapamiento_utc, vinculo.inicio_utc), y: f.nivel_dba }))
  const configuracion = puntos.length ? {
    type: 'scatter', data: { datasets: [{ label: 'Nivel del intervalo', data: puntos,
      backgroundColor: COLORES[0], borderColor: COLORES[0], pointRadius: 4 }] },
    options: { ...OPCIONES, plugins: { ...OPCIONES.plugins, legend: { display: false } },
      scales: { x: { ...EJES, min: 0, title: tituloEje('Segundos desde el inicio de la ventana') },
        y: { ...EJES, title: tituloEje('Nivel de intervalo · dB(A)') } } },
  } : null
  return <Figura titulo="Niveles durante la ventana de evaluación"
    subtitulo={`${vinculo.metodo_ventana} · ${vinculo.sintetico ? 'Dato sintético' : 'Dato no sintético'}`}
    configuracion={configuracion}>
    <Tabla extensa titulo="Intervalos dentro de la ventana" columnas={['Inicio de solapamiento (s)', 'Nivel dB(A)', 'Solapamiento (s)', 'Fecha corregida UTC']}>
      {intervalos.map((f, i) => <tr key={f.medicion_id}><th scope="row">{numeroLocal(puntos[i].x)}</th><td>{numeroLocal(f.nivel_dba)}</td>
        <td>{numeroLocal(f.solapamiento_s)}</td><td>{f.fecha_corregida_utc}</td></tr>)}
    </Tabla>
  </Figura>
})
