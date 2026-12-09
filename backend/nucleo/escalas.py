"""Escalas de autoinforme con sus anclajes (ACT-11). Los anclajes viven aquí, versionados, no solo en pantalla.

`piloto-likert-v1` son tres ítems únicos 1–5 NO validados: sirven para demostrar el registro, no como
instrumento psicométrico. Cambiar textos o anclajes exige una versión nueva.
"""
ESCALAS = {
    'piloto-likert-v1': {
        'provisional': True,
        'validada': False,
        'items': [
            {'clave': 'molestia_ruido', 'texto': 'Durante la tarea, ¿cuánto le molestó el ruido del ambiente?',
             'minimo': 1, 'maximo': 5, 'ancla_minima': 'Nada', 'ancla_maxima': 'Extrema'},
            {'clave': 'concentracion_percibida', 'texto': '¿Qué tan concentrado se sintió durante la tarea?',
             'minimo': 1, 'maximo': 5, 'ancla_minima': 'Muy baja', 'ancla_maxima': 'Muy alta'},
            {'clave': 'estado_animo', 'texto': '¿Cómo describiría su estado de ánimo en este momento?',
             'minimo': 1, 'maximo': 5, 'ancla_minima': 'Muy negativo', 'ancla_maxima': 'Muy positivo'},
        ],
    },
}
ESCALA_ACTIVA = 'piloto-likert-v1'
CLAVES_PERCEPCION = [i['clave'] for i in ESCALAS[ESCALA_ACTIVA]['items']]
