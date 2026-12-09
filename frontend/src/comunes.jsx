import { useEffect, useId, useRef, useState } from 'react'

export function Aviso({ children, tipo = 'info' }) {
  return <div className={`aviso aviso-${tipo}`} role={tipo === 'error' ? 'alert' : 'status'}>{children}</div>
}

export function Dato({ valor, descripcion }) {
  return <div className="dato"><b>{valor}</b><span>{descripcion}</span></div>
}

export function Panel({ titulo, etiqueta, children, clase = '' }) {
  const ref = useRef(null)
  useEffect(() => {
    ref.current?.focus()
    document.title = `${titulo} · ESPE Grupo 1`
  }, [titulo])
  return <article className={`panel ${clase}`}>
    {etiqueta && <span className="pill">{etiqueta}</span>}
    <h1 tabIndex={-1} ref={ref}>{titulo}</h1>
    {children}
  </article>
}

const PASOS = ['Inicio', 'Consentimiento', 'Identificación', 'Instrucciones', 'Práctica', 'Evaluación', 'Cuestionario', 'Cierre']
export function Pasos({ actual, experimental = false }) {
  if (experimental) return <ol className="progreso-experimental" aria-label="Progreso del participante">
    {PASOS.map((p, i) => <li key={p} aria-current={i === actual ? 'step' : undefined}
      className={i < actual ? 'hecho' : i === actual ? 'actual' : ''}>{p}</li>)}
  </ol>
  return <div className="progreso">
    <p className="progreso-resumen">Paso {actual + 1} de {PASOS.length} · {PASOS[actual]}</p>
    <ol className="pasos" aria-label="Progreso del participante">
      {PASOS.map((p, i) => <li key={p} aria-current={i === actual ? 'step' : undefined}
        className={i < actual ? 'hecho' : i === actual ? 'actual' : ''}>{p}</li>)}
    </ol>
  </div>
}

export function Tabla({ titulo, columnas, extensa = false, children }) {
  const id = useId()
  return <><p id={`${id}-ayuda`} className={`subtle ayuda-tabla${extensa ? ' ayuda-tabla-extensa' : ''}`}>
      {extensa ? 'Desplace la tabla para recorrer las filas y columnas. Puede usar las flechas cuando la tabla tenga el foco.'
        : 'Desplace la tabla para ver todas las columnas.'}</p>
    <div className={`tabla-envoltura${extensa ? ' tabla-envoltura-extensa' : ''}`} role="region" aria-labelledby={id}
      aria-describedby={extensa ? `${id}-ayuda` : undefined} tabIndex={0}>
    <table className="tabla">
      <caption id={id}>{titulo}</caption>
      <thead><tr>{columnas.map(t => <th key={t} scope="col">{t}</th>)}</tr></thead>
      <tbody>{children}</tbody>
    </table>
  </div></>
}

export function useConsulta(cargar, alError) {
  const [resultado, setResultado] = useState(null)
  const [intento, setIntento] = useState(0)
  useEffect(() => {
    const controlador = new AbortController()
    let vigente = true
    cargar(controlador.signal).then(datos => {
      if (vigente) setResultado({ cargar, intento, datos })
    }).catch(error => {
      if (!vigente || error.name === 'AbortError') return
      setResultado({ cargar, intento, error })
      alError?.(error)
    })
    return () => { vigente = false; controlador.abort() }
  }, [cargar, intento, alError])
  const actual = resultado?.cargar === cargar && resultado?.intento === intento ? resultado : null
  return { cargando: !actual, datos: actual?.datos, error: actual?.error, reintentar: () => setIntento(n => n + 1) }
}

export function EstadoConsulta({ consulta, cargando = 'Cargando…', children }) {
  if (consulta.cargando) return <Aviso>{cargando}</Aviso>
  if (consulta.error) return <div>
    <Aviso tipo="error">{consulta.error.message}</Aviso>
    <button type="button" className="btn btn-sec" onClick={consulta.reintentar}>Reintentar</button>
  </div>
  return children(consulta.datos)
}
