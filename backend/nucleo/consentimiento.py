"""Textos de consentimiento versionados (B14).

`demo-tecnica-v1` NO autoriza recolección científica: solo permite probar el prototipo.
El consentimiento del piloto debe redactarse y aprobarse fuera del sistema; su versión se configura con
CONSENTIMIENTO_PILOTO_VERSION y su texto se añadirá aquí cuando exista. Mientras tanto el piloto está bloqueado.
"""
CONSENTIMIENTOS = {
    'demo-tecnica-v1': {
        'entorno': 'demo',
        'autoriza_recoleccion_cientifica': False,
        'titulo': 'Consentimiento de demostración técnica',
        'parrafos': [
            'Esta instancia es una demostración técnica del prototipo del Grupo 1 (ESPE). No constituye '
            'autorización institucional para recolectar datos científicos.',
            'No se solicitan nombres, correos ni números de cédula. Se registra un código seudónimo, la fecha, '
            'la hora, la zona horaria y sus respuestas a la tarea y al cuestionario.',
            'Los registros quedan marcados como datos de demostración y no se usarán como resultados de investigación.',
            'Puede detener la demostración en cualquier momento.',
        ],
        'aceptacion': 'Acepto participar únicamente en la demostración técnica del prototipo.',
    },
}
VERSION_HISTORICA_SIN_TEXTO = 'demo-historica-sin-version'
