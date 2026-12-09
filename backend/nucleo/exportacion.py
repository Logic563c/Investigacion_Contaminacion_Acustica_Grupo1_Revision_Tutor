"""CSV normalizados. El esquema de columnas también genera el diccionario descargable."""
import csv
import json
import unicodedata
from datetime import datetime, timezone
from itertools import batched

from django.http import StreamingHttpResponse

from .metricas import REGLA_EXCLUSION_V1, REGLA_EXCLUSION_V2
from .models import Bloque, Ensayo
from .resultados import (bloques_consulta, conteos_pendientes, filtrar_bloques, intervalos_vinculados,
                         resumen_bloque, resumen_vinculo, vinculo_preferido, vinculos_coherentes)

ID = 'identificador'
UTC = 'datetime ISO 8601 UTC'
NUM = 'decimal'
INT = 'entero'
JSON = 'JSON'
BOOL = 'booleano'
TXT = 'texto'

IDENTIDAD = {
    'codigo_participante': (ID, '', 'Seudónimo de la sesión.'),
    'sesion_id': (ID, '', 'UUID de sesión.'),
    'bloque_id': (ID, '', 'UUID único de bloque.'),
    'entorno': (TXT, '', 'demo o piloto, un único entorno por descarga.'),
    'version_tarea': (TXT, '', 'Versión de tarea persistida.'),
}
ACUSTICA = {
    'metodo_ventana': (TXT, '', 'v1 usa reloj del servidor y v2 usa límites de estímulo.'),
    'version_indicadores': (TXT, '', 'Versión del cálculo acústico.'),
    'vinculo_inicio_utc': (UTC, '', 'Límite inicial de la ventana acústica.'),
    'vinculo_fin_utc': (UTC, '', 'Límite final exclusivo.'),
    'importacion_id': (ID, '', 'ID de la importación acústica.'),
    'importacion_sha256': (TXT, '', 'SHA-256 de los bytes del XLSX original.'),
    'sintetico': (BOOL, '', 'true indica dato acústico sintético.'),
    'contrato_importacion': (TXT, '', 'Adaptador utilizado para interpretar el XLSX.'),
    'zona_archivo': (TXT, '', 'Zona IANA declarada al importar.'),
    'desfase_s': (NUM, 's', 'Valor firmado sumado a la hora del archivo.'),
    'intervalo_s': (INT, 's', 'Duración fija de cada registro acústico.'),
    'laeq_dba': (NUM, 'dB(A)', '10 log10 de la media energética ponderada por solapamiento, 3 decimales persistidos.'),
    'lamax_dba': (NUM, 'dB(A)', 'Proxy: máximo de los niveles de intervalo solapados.'),
    'la90_dba': (NUM, 'dB(A)', 'Estimación: percentil inferior 10 ponderado por solapamiento.'),
    'cobertura_s': (NUM, 's', 'Suma de tiempos de solapamiento.'),
    'duracion_s': (NUM, 's', 'Duración de la ventana del vínculo.'),
    'cobertura_proporcion': (NUM, '0–1', 'Cobertura / duración. En v1 se deriva de los segundos persistidos.'),
    'n_intervalos': (INT, 'intervalos', 'Cantidad de registros con solapamiento positivo.'),
    'min_intervalos': (INT, 'intervalos', 'Mínimo de resolución aplicado en v2.'),
    'cobertura_minima': (NUM, '0–1', 'Cobertura mínima aplicada en v2.'),
    'regla_indicadores': (TXT, '', 'Regla acústica persistida.'),
    'unidad_nivel': (TXT, '', 'dB(A).'),
}
BLOQUES = {
    **IDENTIDAD,
    'orden': (INT, '', 'Posición del bloque en la sesión.'),
    'semilla': (INT, '', 'Semilla persistida para la secuencia.'),
    'configuracion': (JSON, '', 'Parámetros versionados y umbrales guardados con el bloque.'),
    'estado': (TXT, '', 'en_curso, finalizado, interrumpido histórico o abandonado.'),
    'estado_calidad': (TXT, '', 'Etiqueta de consulta, derivada del estado, versión y calidad persistida.'),
    'bloque_valido': (BOOL, '', 'Nulo si no hay evaluación de calidad.'),
    'calidad': (JSON, '', 'Reglas, motivos y proporción de válidos si se guardaron.'),
    'motivo_abandono': (TXT, '', 'Motivo codificado del abandono.'),
    'inicio_utc': (UTC, '', 'Inicio del bloque en el servidor.'),
    'fin_utc': (UTC, '', 'Cierre del bloque en el servidor, si existe.'),
    'abandono_utc': (UTC, '', 'Fecha del abandono, si existe.'),
    'primer_estimulo_utc': (UTC, '', 'Primer estímulo con reloj cliente corregido, si se guardó.'),
    'fin_ensayos_utc': (UTC, '', 'Fin de la ventana del último ensayo, si se guardó.'),
    'desfase_reloj_cliente_ms': (NUM, 'ms', 'Diferencia servidor menos cliente estimada al crear el bloque.'),
    'zona_horaria': (TXT, '', 'Zona IANA de la sesión. Los campos UTC siguen en UTC.'),
    'n_ensayos_planificados': (INT, 'ensayos', 'Número previsto según la configuración persistida.'),
    'n_ensayos_recibidos': (INT, 'ensayos', 'Registros persistidos. Si faltan métricas, conteo observado.'),
    'n_ensayos_validos': (INT, 'ensayos', 'Suma de las cuatro categorías válidas.'),
    'n_objetivos_validos': (INT, 'ensayos', 'Aciertos más omisiones.'),
    'n_no_objetivos_validos': (INT, 'ensayos', 'Falsas alarmas más rechazos correctos.'),
    'n_interrumpidos': (INT, 'ensayos', 'Interrupciones, categoría de exclusión única en piloto-v1.'),
    'n_anticipadas': (INT, 'ensayos', 'Solo se clasifica desde piloto-v2-demo.'),
    'n_fuera_de_ventana': (INT, 'ensayos', 'Solo se conserva como categoría desde piloto-v2-demo.'),
    'n_excluidos': (INT, 'ensayos', 'Recibidos menos válidos a partir de los conteos persistidos.'),
    'n_aciertos': (INT, 'ensayos', 'Objetivo con respuesta válida.'),
    'n_omisiones': (INT, 'ensayos', 'Objetivo sin respuesta válida dentro de la regla.'),
    'n_falsas_alarmas': (INT, 'ensayos', 'No objetivo con respuesta válida.'),
    'n_rechazos_correctos': (INT, 'ensayos', 'No objetivo sin respuesta válida.'),
    'exactitud': (NUM, '0–1', '(Aciertos + rechazos correctos) / ensayos válidos.'),
    'tasa_omision': (NUM, '0–1', 'Omisiones / objetivos válidos.'),
    'tasa_falsas_alarmas': (NUM, '0–1', 'Falsas alarmas / no objetivos válidos.'),
    'mediana_latencia_ms': (NUM, 'ms', 'Mediana de las latencias de aciertos no nulas.'),
    'regla_exclusion': (TXT, '', 'Texto de exclusiones según versión.'),
    'ficha_vigente_id': (ID, '', 'Ficha vigente de la sesión al consultar la exportación.'),
    'ficha_vigente_version': (INT, '', 'Mayor versión registrada en la sesión.'),
    'percepcion_id': (ID, '', 'Cuestionario ligado a este bloque.'),
    'percepcion_version': (INT, '', 'Versión de la respuesta.'),
    'version_escala': (TXT, '', 'Versión de los ítems y sus anclajes.'),
    'percepcion_respondido_utc': (UTC, '', 'Instante registrado al contestar el cuestionario.'),
    'molestia_ruido': (INT, '1–5', 'Respuesta de molestia por ruido.'),
    'concentracion_percibida': (INT, '1–5', 'Respuesta de concentración percibida.'),
    'estado_animo': (INT, '1–5', 'Respuesta de estado de ánimo.'),
    'n_vinculos': (INT, '', 'Total de métodos persistidos para el bloque, incluso si se filtra por método.'),
    **ACUSTICA,
}
ENSAYOS = {
    **IDENTIDAD,
    'orden': (INT, 'ensayo', 'Posición dentro del bloque.'),
    'tipo_estimulo': (TXT, '', 'objetivo o no_objetivo.'),
    'solicitado_ms': (NUM, 'ms', 'Reloj monotónico del navegador al solicitar la letra.'),
    'presentado_ms': (NUM, 'ms', 'Reloj monotónico en el callback de presentación.'),
    'pintado_ms': (NUM, 'ms', 'Estimación del pintado, si se registró.'),
    'instante_presentacion_utc': (UTC, '', 'Instante absoluto de presentación guardado por el cliente.'),
    'respondio': (BOOL, '', 'Hubo pulsación considerada respuesta según la versión.'),
    'respuesta_ms': (NUM, 'ms', 'Marca monotónica original de la respuesta registrada.'),
    'latencia_ms': (NUM, 'ms', 'Latencia original preservada, incluso para exclusiones si existe.'),
    'referencia_latencia': (TXT, '', 'presentado_raf o pintado_estimado, según versión.'),
    'interrumpido': (BOOL, '', 'Ensayo interrumpido.'),
    'motivo_interrupcion': (TXT, '', 'Motivo codificado, cuando existe.'),
    'clasificacion': (TXT, '', 'Categoría persistida. No se recalcula.'),
    'anticipada': (BOOL, '', 'Indicador de clasificación anticipada. Vacío para piloto-v1.'),
    'fuera_de_ventana': (BOOL, '', 'Indicador de clasificación tardía. Vacío para piloto-v1.'),
    'pulsaciones_extra': (JSON, '', 'Pulsaciones adicionales con datos y fase originales.'),
}
INTERVALOS = {
    'bloque_id': IDENTIDAD['bloque_id'],
    'entorno': IDENTIDAD['entorno'],
    'metodo_ventana': ACUSTICA['metodo_ventana'],
    'medicion_id': (ID, '', 'ID del registro persistido de nivel de intervalo.'),
    **{k: ACUSTICA[k] for k in ('importacion_id', 'importacion_sha256', 'sintetico', 'zona_archivo', 'intervalo_s', 'desfase_s')},
    'fecha_original_reconstruida': (TXT, 'ISO 8601 local', 'UTC corregido menos desfase, expresado en la zona del archivo.'),
    'fecha_corregida_utc': (UTC, '', 'Comienzo corregido del registro de intervalo.'),
    'nivel_dba': (NUM, 'dB(A)', 'Nivel original persistido, sin redondeo de exportación.'),
    'unidad': (TXT, '', 'Unidad del nivel acústico.'),
    'solapamiento_s': (NUM, 's', 'Intersección positiva entre intervalo acústico y ventana.'),
    'inicio_solapamiento_utc': (UTC, '', 'Inicio de la intersección con la ventana.'),
    'fin_solapamiento_utc': (UTC, '', 'Extremo final exclusivo de la intersección.'),
}
ESQUEMAS = {'bloques': BLOQUES, 'ensayos': ENSAYOS, 'intervalos': INTERVALOS, 'vinculos': {**IDENTIDAD, **ACUSTICA}}
COLUMNAS_DICCIONARIO = ('archivo', 'granularidad', 'columna', 'tipo', 'unidad', 'regla', 'nulo')
GRANULARIDAD = {'bloques': 'Un bloque', 'ensayos': 'Un ensayo de un bloque',
                'intervalos': 'Una medición de un vínculo (bloque y método)', 'vinculos': 'Un bloque y método de vínculo'}


def identidad(bloque):
    return {'codigo_participante': bloque.sesion.participante_id, 'sesion_id': bloque.sesion_id,
            'bloque_id': bloque.pk, 'entorno': bloque.sesion.entorno, 'version_tarea': bloque.version_tarea}


def campos_acusticos(v):
    d = resumen_vinculo(v)
    return {**d, **d['indicadores'], 'vinculo_inicio_utc': d['inicio_utc'], 'vinculo_fin_utc': d['fin_utc'],
            'regla_indicadores': d['indicadores'].get('metodo'), 'unidad_nivel': 'dB(A)'}


def fila_bloque(b, pendientes, preferido):
    r = resumen_bloque(b, pendientes)
    m = r['metricas']
    f = r['ficha_vigente'] or {}
    p = r['percepcion'] or {}
    acustica = {k: valor for k, valor in campos_acusticos(preferido).items() if k in ACUSTICA} if preferido else {}
    return {
        **identidad(b), **r, **m, **p, **acustica,
        'configuracion': b.configuracion, 'semilla': b.semilla, 'abandono_utc': b.abandono_utc,
        'desfase_reloj_cliente_ms': b.desfase_reloj_cliente_ms, 'zona_horaria': b.sesion.zona_horaria,
        'n_ensayos_planificados': b.configuracion.get('n_ensayos'),
        'n_excluidos': m.get('n_excluidos', m.get('n_interrumpidos')),
        'regla_exclusion': m.get('regla_exclusion', REGLA_EXCLUSION_V1 if b.version_tarea == 'piloto-v1' else REGLA_EXCLUSION_V2),
        'ficha_vigente_id': f.get('id'), 'ficha_vigente_version': f.get('version'),
        'percepcion_id': p.get('id'), 'percepcion_version': p.get('version'),
        'percepcion_respondido_utc': p.get('respondido_utc'), 'n_vinculos': len(r['vinculos']),
    }


def filas_resultados(tipo, filtros):
    metodo = filtros.get('metodo')
    consulta = bloques_consulta(filtros)
    for grupo in batched(consulta.iterator(chunk_size=250), 250):
        pendientes = conteos_pendientes(grupo) if tipo == 'bloques' else {}
        for b in grupo:
            vinculos = vinculos_coherentes(b)
            if tipo == 'bloques':
                yield fila_bloque(b, pendientes, vinculo_preferido(vinculos, metodo))
                continue
            for v in vinculos:
                if metodo and v.metodo_ventana != metodo:
                    continue
                if tipo == 'vinculos':
                    yield {**identidad(b), **campos_acusticos(v)}
                else:
                    yield from intervalos_vinculados(v)


def filas_ensayos(filtros):
    bloques = filtrar_bloques(Bloque.objects.all(), filtros)
    consulta = (Ensayo.objects.filter(bloque__in=bloques)
                .select_related('bloque__sesion').order_by('bloque__sesion_id', 'bloque__orden', 'orden'))
    campos = ENSAYOS.keys() - IDENTIDAD.keys() - {'anticipada', 'fuera_de_ventana'}
    for ensayo in consulta.iterator(chunk_size=1000):
        historico = ensayo.bloque.version_tarea == 'piloto-v1'
        yield {**identidad(ensayo.bloque), **{k: getattr(ensayo, k) for k in campos},
               'anticipada': None if historico else ensayo.clasificacion == 'anticipada',
               'fuera_de_ventana': None if historico else ensayo.clasificacion == 'fuera_de_ventana'}


def filas_diccionario():
    for archivo, columnas in ESQUEMAS.items():
        for nombre, (tipo, unidad, regla) in columnas.items():
            yield {'archivo': archivo, 'granularidad': GRANULARIDAD[archivo], 'columna': nombre,
                   'tipo': tipo, 'unidad': unidad, 'regla': regla, 'nulo': 'Celda vacía cuando no consta o no aplica.'}


def valor_exportable(valor):
    if isinstance(valor, datetime):
        return valor.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')
    if isinstance(valor, (dict, list)):
        return json.dumps(valor, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return valor


def celda_csv(valor):
    if valor is None:
        return ''
    if isinstance(valor, bool):
        return 'true' if valor else 'false'
    valor = valor_exportable(valor)
    if isinstance(valor, str) and valor:
        # Normalización solo para detectar marcadores de fórmula; el dato se conserva textual.
        normalizado = unicodedata.normalize('NFKC', valor)
        primera = next((c for c in normalizado if not c.isspace() and unicodedata.category(c) not in ('Cc', 'Cf')), '')
        if primera in {'=', '+', '-', '@'} or valor[0] in '\t\r\n':
            return "'" + valor
    return valor


class SalidaCsv:
    def write(self, texto):
        return texto


def respuesta_csv(tipo, entorno, columnas, filas):
    def lineas():
        escritor = csv.writer(SalidaCsv(), lineterminator='\r\n')
        yield '\ufeff' + escritor.writerow(columnas)
        for fila in filas:
            yield escritor.writerow([celda_csv(fila.get(c)) for c in columnas])

    respuesta = StreamingHttpResponse(lineas(), content_type='text/csv; charset=utf-8')
    nombre = tipo if tipo == 'diccionario' else f'{tipo}-{entorno}'
    respuesta['Content-Disposition'] = f'attachment; filename="{nombre}.csv"'
    return respuesta
