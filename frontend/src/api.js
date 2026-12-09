// Vite o nginx reenvía /api por el mismo origen.
const BASE = import.meta.env.VITE_API_URL || '/api'
const ESPERAS_REINTENTO_MS = [400, 1000, 2500]

export class ErrorApi extends Error {
  constructor(mensaje, estado, datos) {
    super(mensaje)
    this.estado = estado
    this.datos = datos
  }
}

function leerCookie(nombre) {
  const fila = document.cookie.split('; ').find(c => c.startsWith(`${nombre}=`))
  return fila ? decodeURIComponent(fila.split('=')[1]) : ''
}

const pausa = ms => new Promise(resolve => setTimeout(resolve, ms))

// Los reintentos automáticos conservan la política del Sprint 3 para las operaciones idempotentes.
async function solicitar(ruta, { metodo = 'GET', cuerpo, token, reintentar = false, formulario = false, signal } = {}) {
  const cabeceras = { Accept: 'application/json' }
  if (cuerpo !== undefined && !formulario) cabeceras['Content-Type'] = 'application/json'
  if (token) cabeceras['X-Sesion-Token'] = token
  if (metodo !== 'GET') {
    const csrf = leerCookie('csrftoken')
    if (csrf) cabeceras['X-CSRFToken'] = csrf
  }
  const opciones = {
    method: metodo, headers: cabeceras, credentials: 'same-origin', signal,
    body: cuerpo === undefined ? undefined : (formulario ? cuerpo : JSON.stringify(cuerpo)),
  }
  const intentos = reintentar ? ESPERAS_REINTENTO_MS.length + 1 : 1
  let ultimoError
  for (let intento = 0; intento < intentos; intento++) {
    if (intento > 0) await pausa(ESPERAS_REINTENTO_MS[intento - 1])
    let respuesta
    try {
      respuesta = await fetch(`${BASE}${ruta}`, opciones)
    } catch (error) {
      if (signal?.aborted) throw error
      ultimoError = new ErrorApi('Sin conexión con la aplicación. Compruebe que Docker esté activo y vuelva a intentarlo.', 0)
      continue
    }
    const tipo = respuesta.headers.get('Content-Type') || ''
    let datos = null
    if (tipo.includes('application/json')) {
      try { datos = await respuesta.json() } catch { datos = null }
    }
    if (respuesta.ok) return datos ?? respuesta
    const campos = datos && Object.entries(datos).filter(([, valor]) => Array.isArray(valor))
      .map(([campo, errores]) => `${campo.replaceAll('_', ' ')} · ${errores.join(' ')}`).join(' ')
    const mensaje = datos?.detalle || datos?.detail || campos ||
      (respuesta.status >= 500 ? 'El servidor no pudo responder. Vuelva a intentarlo.' : `La solicitud no se completó (HTTP ${respuesta.status}).`)
    ultimoError = new ErrorApi(mensaje, respuesta.status, datos)
    if (respuesta.status !== 429 && respuesta.status < 500) break
  }
  throw ultimoError
}

function conFiltros(ruta, filtros) {
  const query = new URLSearchParams(Object.entries(filtros).filter(([, v]) => v !== '' && v != null))
  return query.size ? `${ruta}?${query}` : ruta
}

async function descargarArchivo(ruta, nombre) {
  const respuesta = await solicitar(ruta)
  const archivo = URL.createObjectURL(await respuesta.blob())
  const enlace = document.createElement('a')
  enlace.href = archivo
  enlace.download = respuesta.headers.get('Content-Disposition')?.match(/filename="([^"]+)"/)?.[1] || nombre
  document.body.append(enlace)
  enlace.click()
  enlace.remove()
  setTimeout(() => URL.revokeObjectURL(archivo), 30000)
}

export const api = {
  salud: signal => solicitar('/health/', { signal }),
  versiones: signal => solicitar('/versiones/', { signal }),
  escalas: signal => solicitar('/escalas/', { signal }),
  consentimiento: signal => solicitar('/consentimiento/', { signal }),
  crearSesion: datos => solicitar('/sesiones/', { metodo: 'POST', cuerpo: datos }),
  estadoSesion: (sesionId, token, signal) => solicitar(`/sesiones/${sesionId}/estado/`, { token, reintentar: true, signal }),
  crearBloque: (sesionId, token) => solicitar(`/sesiones/${sesionId}/bloques/`, {
    metodo: 'POST', token, cuerpo: { reloj_cliente_utc: new Date().toISOString() } }),
  guardarEnsayo: (bloqueId, token, datos) => solicitar(`/bloques/${bloqueId}/ensayos/`, {
    metodo: 'POST', token, cuerpo: datos, reintentar: true }),
  cerrarBloque: (bloqueId, token) => solicitar(`/bloques/${bloqueId}/cerrar/`, {
    metodo: 'POST', token, cuerpo: {}, reintentar: true }),
  abandonarBloque: (bloqueId, token, motivo, detalle = '') => solicitar(`/bloques/${bloqueId}/abandonar/`, {
    metodo: 'POST', token, cuerpo: { motivo, detalle }, reintentar: true }),
  registrarPercepcion: (bloqueId, token, datos) => solicitar(`/bloques/${bloqueId}/percepcion/`, {
    metodo: 'POST', token, cuerpo: datos, reintentar: true }),
  resultado: (bloqueId, token, signal) => solicitar(`/bloques/${bloqueId}/resultado/`, { token, reintentar: true, signal }),
  sesionInvestigador: signal => solicitar('/investigador/sesion/', { signal }),
  iniciarSesion: (usuario, clave) => solicitar('/investigador/login/', { metodo: 'POST', cuerpo: { usuario, clave } }),
  cerrarSesionInvestigador: () => solicitar('/investigador/logout/', { metodo: 'POST', cuerpo: {} }),
  bloquesInvestigador: (filtros, signal) => solicitar(conFiltros('/investigador/bloques/', {
    ...filtros, estado: filtros.estado || 'finalizado,interrumpido,en_curso,abandonado',
  }), { signal }),
  sesionesResultados: (filtros, signal) => solicitar(conFiltros('/investigador/sesiones/', filtros), { signal }),
  resultadosSesion: (id, filtros, signal) => solicitar(conFiltros(`/investigador/sesiones/${id}/resultados/`, filtros), { signal }),
  intervalosResultados: (id, metodo, entorno, signal) => solicitar(
    conFiltros(`/investigador/bloques/${id}/intervalos/${metodo}/`, { entorno }), { signal }),
  importacionesSesion: (id, signal) => solicitar(`/investigador/sesiones/${id}/importaciones/`, { signal }),
  abandonarInvestigador: id => solicitar(`/investigador/bloques/${id}/abandonar/`, {
    metodo: 'POST', cuerpo: { motivo: 'decision_investigador' },
  }),
  descargarExcel: filtros => descargarArchivo(conFiltros('/investigador/exportaciones/resultados.xlsx', filtros), 'resultados.xlsx'),
  descargarCsv: (tipo, filtros) => descargarArchivo(conFiltros(`/investigador/exportaciones/${tipo}.csv`, filtros), `${tipo}.csv`),
  tomasInstrumentales: signal => solicitar('/investigador/instrumentacion/', { signal }),
  tomaInstrumental: (id, signal) => solicitar(`/investigador/instrumentacion/${id}/`, { signal }),
  importarToma: cuerpo => solicitar('/investigador/instrumentacion/importaciones/', { metodo: 'POST', cuerpo, formulario: true }),
  descargarToma: id => descargarArchivo(`/investigador/instrumentacion/${id}/serie.csv`, `toma-instrumental-${id}.csv`),
  metricasBloque: (bloqueId, signal) => solicitar(`/bloques/${bloqueId}/metricas/`, { signal }),
  fichas: (sesionId, signal) => solicitar(`/sesiones/${sesionId}/ficha/`, { signal }),
  guardarFicha: (sesionId, datos) => solicitar(`/sesiones/${sesionId}/ficha/`, { metodo: 'POST', cuerpo: datos }),
  importar: (sesionId, formData) => solicitar(`/sesiones/${sesionId}/importaciones/`, {
    metodo: 'POST', cuerpo: formData, formulario: true }),
  vincular: (bloqueId, datos) => solicitar(`/bloques/${bloqueId}/vinculo/`, { metodo: 'POST', cuerpo: datos }),
  vinculos: (bloqueId, signal) => solicitar(`/bloques/${bloqueId}/vinculos/`, { signal }),
  urlExcelDemo: bloqueId => `${BASE}/bloques/${bloqueId}/excel-demo/`,
}
