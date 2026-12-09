export const AYUDA_HISTORICO = 'Este bloque conserva las reglas y resultados originales de piloto-v1. La evaluación de calidad de piloto-v2-demo no se aplica retroactivamente.'
export const CALIDADES = {
  valido: { nombre: 'Válido', grafico: 'Válido' },
  no_valido: { nombre: 'No válido', grafico: 'No válido' },
  historico: { nombre: 'Histórico · sin evaluar', grafico: 'Histórico' },
  incompleto: { nombre: 'En curso · incompleto', grafico: 'Incompleto' },
  abandonado: { nombre: 'Abandonado', grafico: 'Abandonado' },
  sin_evaluar: { nombre: 'Sin evaluación', grafico: 'Sin evaluar' },
}
export const ESTADOS = {
  finalizado: 'Finalizado', interrumpido: 'Cerrado con interrupciones',
  en_curso: 'En curso', abandonado: 'Abandonado',
}
export const ENTORNOS = { demo: 'Demostración', piloto: 'Piloto autorizado' }
export const METODOS = ['ventana-estimulos-v2', 'ventana-servidor-v1']
export const VERSIONES = ['piloto-v2-demo', 'piloto-v1']
