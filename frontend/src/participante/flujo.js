import { api } from '../api.js'
import { guardarEstado, leerEstado } from '../estado.js'

/** Consulta al servidor en qué etapa quedó la sesión guardada y devuelve la ruta a la que debe volver. */
export async function rutaDeRecuperacion() {
  const est = leerEstado()
  if (!est.sesionId || !est.token) return '/consentimiento'
  const e = await api.estadoSesion(est.sesionId, est.token)
  const bloqueId = e.bloque_actual?.bloque_id
  if (bloqueId) guardarEstado({ bloqueId })
  switch (e.etapa) {
    case 'cuestionario': return '/cuestionario'
    case 'cierre': return '/cierre'
    case 'cierre_pendiente':
    case 'bloque_incompleto': return '/tarea'
    default: return est.practicaSuperada ? '/tarea' : '/instrucciones'
  }
}
