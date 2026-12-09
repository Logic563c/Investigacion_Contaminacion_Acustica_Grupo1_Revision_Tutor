// Estado del participante persistido en sessionStorage (F4): sobrevive a la recarga de la pestaña, no al cierre.
// Solo se guardan identificadores seudónimos y el token de la sesión; nunca datos personales.
const CLAVE = 'g1_participante_v2'

export function leerEstado() {
  try {
    return JSON.parse(sessionStorage.getItem(CLAVE)) || {}
  } catch {
    return {}
  }
}

export function guardarEstado(cambios) {
  const nuevo = { ...leerEstado(), ...cambios }
  try { sessionStorage.setItem(CLAVE, JSON.stringify(nuevo)) } catch { /* almacenamiento no disponible */ }
  return nuevo
}

export function borrarEstado() {
  try { sessionStorage.removeItem(CLAVE) } catch { /* sin efecto */ }
}
