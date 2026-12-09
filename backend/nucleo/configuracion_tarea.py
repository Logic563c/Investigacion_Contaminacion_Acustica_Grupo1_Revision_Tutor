"""Versiones de la tarea Go/No-Go.

REGLAS DE VERSIONADO
- Una versión con bloques registrados no se modifica jamás. `piloto-v1` queda congelada tal como se usó
  en los Hitos 2 y 3 (sin regla de anticipación ni criterio mínimo de bloque).
- `piloto-v2-demo` conserva los mismos parámetros de presentación (no aprobados por el tutor) y añade
  reglas de calidad PROVISIONALES y EXCLUSIVAS DE DEMOSTRACIÓN. Ningún valor está justificado por el
  artículo ni aprobado: deben revisarse con el tutor antes de cualquier recolección autorizada.
"""
import random

VERSIONES = {
    # Congelada: no cambiar ninguna clave (bloque.configuracion histórico se copió de aquí).
    'piloto-v1': {
        'n_ensayos': 20,
        'proporcion_objetivos': 0.60,
        'duracion_estimulo_ms': 650,
        'ventana_respuesta_ms': 900,
        'intervalo_ms': 300,
        'fijacion_ms': 350,
        'caracter_objetivo': 'X',
        'caracter_no_objetivo': 'O',
    },
    'piloto-v2-demo': {
        # Presentación: idéntica a piloto-v1 (pendiente de decisión del tutor).
        'n_ensayos': 20,
        'proporcion_objetivos': 0.60,
        'duracion_estimulo_ms': 650,
        'ventana_respuesta_ms': 900,
        'intervalo_ms': 300,
        'fijacion_ms': 350,
        'caracter_objetivo': 'X',
        'caracter_no_objetivo': 'O',
        # Medición temporal: la latencia se mide desde el fotograma estimado en que se pintó el estímulo.
        'referencia_latencia': 'pintado_estimado',
        # Reglas de clasificación (PROVISIONALES, solo demostración).
        'umbral_anticipacion_ms': 100,
        'tratamiento_fuera_ventana': 'excluir',
        'latencia_maxima_registrable_ms': 5000,
        # Calidad del bloque (PROVISIONALES, solo demostración).
        'min_proporcion_validos': 0.80,
        'min_objetivos_validos': 8,
        'min_no_objetivos_validos': 5,
        # Práctica (PROVISIONAL).
        'practica_n_ensayos': 6,
        'practica_min_correctas': 5,
        'practica_max_intentos': 3,
        # Vinculación acústica (PROVISIONAL).
        'vinculacion_metodo': 'ventana-estimulos-v2',
        'vinculacion_min_intervalos': 10,
        'vinculacion_cobertura_minima': 1.0,
        'provisional': True,
        'aprobada_tutor': False,
        'nota': 'Valores provisionales y exclusivos de demostración; requieren aprobación del tutor.',
    },
}

METADATOS = {
    'piloto-v1': {'activa': False, 'estado': 'historica',
                  'nota': 'Usada en los Hitos 2 y 3. Congelada; solo para reproducir registros históricos.'},
    'piloto-v2-demo': {'activa': True, 'estado': 'provisional_demo',
                       'nota': VERSIONES['piloto-v2-demo']['nota']},
}
VERSION_ACTIVA = 'piloto-v2-demo'
VERSIONES_ACTIVAS = [v for v, m in METADATOS.items() if m['activa']]


def tiene_reglas_de_calidad(configuracion):
    """True si la configuración de un bloque incluye reglas de calidad (piloto-v2 en adelante)."""
    return 'min_proporcion_validos' in configuracion


def generar_secuencia(version, semilla):
    conf = VERSIONES[version]
    n = conf['n_ensayos']
    n_objetivos = round(n * conf['proporcion_objetivos'])
    tipos = ['objetivo'] * n_objetivos + ['no_objetivo'] * (n - n_objetivos)
    random.Random(semilla).shuffle(tipos)
    return [{'orden': index, 'tipo_estimulo': tipo} for index, tipo in enumerate(tipos, start=1)]
