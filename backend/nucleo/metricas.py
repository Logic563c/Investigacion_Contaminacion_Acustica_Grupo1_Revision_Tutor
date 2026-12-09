"""Cálculo del artículo revisado (apartado 2.4, fórmulas 1-3) y reglas de calidad del bloque.

Solo cuentan ensayos válidos. Los interrumpidos (y, desde piloto-v2-demo, las respuestas anticipadas y
fuera de ventana) se excluyen de numeradores y denominadores; no se tratan como errores.
None representa «no calculable», nunca 0 por ausencia de denominador.
Para bloques piloto-v1 el resultado es idéntico al de los Hitos 2 y 3 (mismas claves y valores).
"""
from statistics import median

CATEGORIAS = {'acierto', 'omision', 'falsa_alarma', 'rechazo_correcto'}  # válidas
CATEGORIAS_EXCLUIDAS = {'interrumpido', 'anticipada', 'fuera_de_ventana'}
TODAS_LAS_CATEGORIAS = CATEGORIAS | CATEGORIAS_EXCLUIDAS
REGLA_EXCLUSION_V1 = 'ensayos interrumpidos por visibilidad o foco'
REGLA_EXCLUSION_V2 = ('ensayos interrumpidos por visibilidad o foco; respuestas anticipadas (latencia menor que el '
                      'umbral) y respuestas fuera de la ventana, según la versión de tarea')


def clasificar(tipo_estimulo, respondio, interrumpido=False, latencia_ms=None, reglas=None):
    """Clasificación excluyente. Sin `reglas` (piloto-v1) se comporta exactamente como antes."""
    if interrumpido:
        return 'interrumpido'
    if tipo_estimulo not in {'objetivo', 'no_objetivo'}:
        raise ValueError('Tipo de estímulo desconocido')
    if reglas and respondio and latencia_ms is not None:
        umbral = reglas.get('umbral_anticipacion_ms')
        if umbral is not None and latencia_ms < umbral:
            return 'anticipada'
        if reglas.get('tratamiento_fuera_ventana') == 'excluir' and latencia_ms > reglas['ventana_respuesta_ms']:
            return 'fuera_de_ventana'
    if tipo_estimulo == 'objetivo':
        return 'acierto' if respondio else 'omision'
    return 'falsa_alarma' if respondio else 'rechazo_correcto'


def calcular_metricas(ensayos, regla_exclusion=REGLA_EXCLUSION_V1):
    registros = list(ensayos)
    validos = [x for x in registros if x['clasificacion'] in CATEGORIAS]
    conteo = {cat: sum(x['clasificacion'] == cat for x in validos) for cat in CATEGORIAS}
    n_validos = len(validos)
    n_objetivos = conteo['acierto'] + conteo['omision']
    n_no_objetivos = conteo['falsa_alarma'] + conteo['rechazo_correcto']
    latencias = [float(x['latencia_ms']) for x in validos
                 if x['clasificacion'] == 'acierto' and x.get('latencia_ms') is not None]
    resultado = {
        'n_ensayos_recibidos': len(registros),
        'n_ensayos_validos': n_validos,
        'n_interrumpidos': len(registros) - n_validos,
        'n_objetivos_validos': n_objetivos,
        'n_no_objetivos_validos': n_no_objetivos,
        'n_aciertos': conteo['acierto'],
        'n_omisiones': conteo['omision'],
        'n_falsas_alarmas': conteo['falsa_alarma'],
        'n_rechazos_correctos': conteo['rechazo_correcto'],
        'exactitud': (conteo['acierto'] + conteo['rechazo_correcto']) / n_validos if n_validos else None,
        'tasa_omision': conteo['omision'] / n_objetivos if n_objetivos else None,
        'tasa_falsas_alarmas': conteo['falsa_alarma'] / n_no_objetivos if n_no_objetivos else None,
        'mediana_latencia_ms': median(latencias) if latencias else None,
        'unidad_latencia': 'ms',
        'regla_exclusion': regla_exclusion,
    }
    if regla_exclusion != REGLA_EXCLUSION_V1:
        # Desde piloto-v2-demo se desglosan las exclusiones; n_interrumpidos pasa a contar solo interrupciones.
        resultado['n_excluidos'] = len(registros) - n_validos
        resultado['n_interrumpidos'] = sum(x['clasificacion'] == 'interrumpido' for x in registros)
        resultado['n_anticipadas'] = sum(x['clasificacion'] == 'anticipada' for x in registros)
        resultado['n_fuera_de_ventana'] = sum(x['clasificacion'] == 'fuera_de_ventana' for x in registros)
    return resultado


def evaluar_calidad(metricas, configuracion):
    """Calidad metodológica del bloque, separada de su estado de ejecución (B3, B5)."""
    if 'min_proporcion_validos' not in configuracion:
        return {'evaluada': False, 'motivo': 'Versión histórica sin reglas de calidad; no se evalúa retroactivamente.'}
    recibidos = metricas['n_ensayos_recibidos']
    proporcion = metricas['n_ensayos_validos'] / recibidos if recibidos else 0.0
    motivos = []
    if proporcion < configuracion['min_proporcion_validos']:
        motivos.append(f"Ensayos válidos {metricas['n_ensayos_validos']}/{recibidos} "
                       f"(< {configuracion['min_proporcion_validos']:.0%}).")
    if metricas['n_objetivos_validos'] < configuracion['min_objetivos_validos']:
        motivos.append(f"Objetivos válidos {metricas['n_objetivos_validos']} (< {configuracion['min_objetivos_validos']}).")
    if metricas['n_no_objetivos_validos'] < configuracion['min_no_objetivos_validos']:
        motivos.append(f"No objetivos válidos {metricas['n_no_objetivos_validos']} "
                       f"(< {configuracion['min_no_objetivos_validos']}).")
    return {
        'evaluada': True,
        'bloque_valido': not motivos,
        'proporcion_validos': proporcion,
        'motivos': motivos,
        'reglas': {k: configuracion[k] for k in ('min_proporcion_validos', 'min_objetivos_validos',
                                                  'min_no_objetivos_validos', 'umbral_anticipacion_ms',
                                                  'tratamiento_fuera_ventana')},
        'provisional': configuracion.get('provisional', True),
    }
