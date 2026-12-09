"""Consultas de solo lectura para resultados, procedencia y exportaciones."""
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from rest_framework import serializers

from .acustica import ETIQUETAS, METODOS_VINCULACION, solapamiento_segundos
from .configuracion_tarea import VERSIONES
from .models import Bloque, Ensayo, FichaSala, MedicionAcustica, NOMBRES_ENTORNOS, Percepcion, Sesion, VinculoAcustico
from .serializers import CAMPOS_FICHA

METODOS = tuple(METODOS_VINCULACION)
PREFERENCIA_METODOS = ('ventana-estimulos-v2', 'ventana-servidor-v1')
TASAS = ('exactitud', 'tasa_omision', 'tasa_falsas_alarmas')
METRICAS = (*TASAS, 'mediana_latencia_ms')
CATEGORIAS_CONTEO = {
    'n_aciertos': 'acierto', 'n_omisiones': 'omision', 'n_falsas_alarmas': 'falsa_alarma',
    'n_rechazos_correctos': 'rechazo_correcto', 'n_interrumpidos': 'interrumpido',
    'n_anticipadas': 'anticipada', 'n_fuera_de_ventana': 'fuera_de_ventana',
}
CONTEOS = ('n_ensayos_recibidos', 'n_ensayos_validos', 'n_objetivos_validos', 'n_no_objetivos_validos',
           *CATEGORIAS_CONTEO, 'n_excluidos')
CAMPOS_PERCEPCION = ('id', 'version', 'momento', 'respondido_utc', 'version_escala', 'molestia_ruido',
                     'concentracion_percibida', 'estado_animo')


class FiltrosResultados(serializers.Serializer):
    entorno = serializers.ChoiceField(choices=NOMBRES_ENTORNOS, default='demo')
    sesion = serializers.UUIDField(required=False)
    bloque = serializers.UUIDField(required=False)
    version = serializers.ChoiceField(choices=tuple(VERSIONES), required=False)
    estado = serializers.ChoiceField(choices=Bloque.ESTADOS, required=False)
    metodo = serializers.ChoiceField(choices=METODOS, required=False)


class FiltrosSesiones(FiltrosResultados):
    buscar = serializers.CharField(max_length=36, required=False, allow_blank=True)
    pagina = serializers.IntegerField(min_value=1, max_value=1000000, default=1)


def validar_filtros(request, clase=FiltrosResultados):
    # QueryDict evita que parámetros repetidos seleccionen un entorno de forma implícita.
    parametros = request.query_params
    if any(len(parametros.getlist(k)) > 1 for k in clase().fields):
        raise serializers.ValidationError({'detalle': 'Use un valor por filtro.'})
    filtro = clase(data=parametros)
    filtro.is_valid(raise_exception=True)
    return filtro.validated_data


def filtrar_bloques(consulta, filtros):
    campos = {'bloque': 'pk', 'sesion': 'sesion_id', 'version': 'version_tarea', 'estado': 'estado'}
    condiciones = {campo: filtros[k] for k, campo in campos.items() if k in filtros}
    return consulta.filter(sesion__entorno=filtros['entorno'], **condiciones)


def sesiones_consulta(filtros):
    sesiones = Sesion.objects.filter(entorno=filtros['entorno'])
    if filtros.get('sesion'):
        sesiones = sesiones.filter(pk=filtros['sesion'])
    if filtros.get('buscar'):
        buscar = filtros['buscar']
        coincide = Q(participante__codigo__icontains=buscar)
        try:
            sesion_id = serializers.UUIDField().to_internal_value(buscar)
        except serializers.ValidationError:
            pass
        else:
            coincide |= Q(pk=sesion_id)
        sesiones = sesiones.filter(coincide)
    if any(k in filtros for k in ('bloque', 'version', 'estado')):
        bloques = filtrar_bloques(Bloque.objects.filter(sesion_id=OuterRef('pk')), filtros)
        sesiones = sesiones.filter(Exists(bloques))
    return sesiones.annotate(n_bloques=Count('bloques')).order_by('-fecha_inicio_utc', 'pk')


def bloques_consulta(filtros):
    vinculos = VinculoAcustico.objects.select_related('importacion').filter(
        importacion__entorno=filtros['entorno']).order_by('metodo_ventana')
    fichas = FichaSala.objects.order_by('sesion_id', '-version').distinct('sesion_id')
    return (filtrar_bloques(Bloque.objects.all(), filtros)
            .select_related('sesion')
            .prefetch_related(
                Prefetch('vinculos_acusticos', queryset=vinculos, to_attr='vinculos_resultados'),
                Prefetch('sesion__fichas_sala', queryset=fichas, to_attr='ficha_resultados'),
                Prefetch('percepciones', queryset=Percepcion.objects.order_by('-version'), to_attr='percepcion_resultados'))
            .order_by('sesion_id', 'orden', 'pk'))


def resumen_sesion(sesion):
    return {'id': sesion.pk, 'codigo_participante': sesion.participante_id, 'entorno': sesion.entorno,
            'zona_horaria': sesion.zona_horaria, 'fecha_inicio_utc': sesion.fecha_inicio_utc}


def resumen_ficha(ficha):
    return {'id': ficha.pk, 'version': ficha.version, 'registrado_utc': ficha.registrado_utc,
            **{k: getattr(ficha, k) for k in CAMPOS_FICHA}} if ficha else None


def resumen_percepcion(percepcion):
    return {k: getattr(percepcion, k) for k in CAMPOS_PERCEPCION} if percepcion else None


def estado_calidad(bloque):
    if bloque.estado == 'en_curso':
        return 'incompleto'
    if bloque.estado == 'abandonado':
        return 'abandonado'
    if bloque.bloque_valido is None:
        return 'historico' if bloque.version_tarea == 'piloto-v1' else 'sin_evaluar'
    return 'valido' if bloque.bloque_valido else 'no_valido'


def conteos_pendientes(bloques):
    """Cuenta categorías persistidas cuando el bloque todavía no tiene métricas finales."""
    ids = [b.pk for b in bloques if not b.metricas]
    if not ids:
        return {}
    filas = (Ensayo.objects.filter(bloque_id__in=ids).values('bloque_id', 'clasificacion')
             .annotate(n=Count('pk')).order_by())
    conteos = {pk: {} for pk in ids}
    for f in filas:
        conteos[f['bloque_id']][f['clasificacion']] = f['n']
    return conteos


def metricas_persistidas(bloque, pendientes):
    m = dict(bloque.metricas)
    if not m:
        c = pendientes[bloque.pk]
        m = {clave: c.get(categoria, 0) for clave, categoria in CATEGORIAS_CONTEO.items()}
        m['n_ensayos_recibidos'] = sum(c.values())
        m['n_objetivos_validos'] = m['n_aciertos'] + m['n_omisiones']
        m['n_no_objetivos_validos'] = m['n_falsas_alarmas'] + m['n_rechazos_correctos']
        m['n_ensayos_validos'] = m['n_objetivos_validos'] + m['n_no_objetivos_validos']
        m['n_excluidos'] = m['n_ensayos_recibidos'] - m['n_ensayos_validos']
    if bloque.version_tarea == 'piloto-v1':
        for k in ('n_anticipadas', 'n_fuera_de_ventana'):
            m[k] = None
    for k in METRICAS:
        # Las columnas persistidas respaldan registros antiguos con JSON parcial.
        m.setdefault(k, getattr(bloque, k))
    return m


def resumen_vinculo(v):
    imp = v.importacion
    m = v.indicadores
    duracion = m.get('duracion_s')
    cobertura = m.get('cobertura_s')
    proporcion = m.get('cobertura_proporcion')
    if proporcion is None and duracion and cobertura is not None:
        proporcion = cobertura / duracion
    return {
        'id': v.pk, 'metodo_ventana': v.metodo_ventana, 'version_indicadores': v.version_indicadores,
        'inicio_utc': v.inicio_utc, 'fin_utc': v.fin_utc, 'etiquetas': ETIQUETAS,
        'indicadores': {**m, 'cobertura_proporcion': proporcion},
        'importacion_id': imp.pk, 'importacion_sha256': imp.sha256, 'sintetico': imp.sintetico,
        'zona_archivo': imp.zona_horaria, 'desfase_s': imp.desfase_s, 'intervalo_s': imp.intervalo_s,
        'metodo_desfase': imp.metodo_desfase, 'contrato_importacion': imp.contrato_importacion,
    }


def vinculos_coherentes(bloque):
    return [v for v in bloque.vinculos_resultados if v.importacion.sesion_id == bloque.sesion_id]


def vinculo_preferido(vinculos, metodo=None):
    por_metodo = {v.metodo_ventana: v for v in vinculos}
    prioridades = (metodo,) if metodo else PREFERENCIA_METODOS
    return next((por_metodo[k] for k in prioridades if k in por_metodo), None)


def resumen_bloque(bloque, pendientes):
    ficha = next(iter(bloque.sesion.ficha_resultados), None)
    return {
        'id': bloque.pk, 'orden': bloque.orden, 'estado': bloque.estado,
        'estado_calidad': estado_calidad(bloque), 'bloque_valido': bloque.bloque_valido,
        'calidad': bloque.calidad, 'version_tarea': bloque.version_tarea,
        'inicio_utc': bloque.inicio_utc, 'fin_utc': bloque.fin_utc,
        'primer_estimulo_utc': bloque.primer_estimulo_utc, 'fin_ensayos_utc': bloque.fin_ensayos_utc,
        'motivo_abandono': bloque.motivo_abandono,
        'metricas': metricas_persistidas(bloque, pendientes),
        'percepcion': resumen_percepcion(next(iter(bloque.percepcion_resultados), None)),
        'ficha_vigente': resumen_ficha(ficha),
        'vinculos': [resumen_vinculo(v) for v in vinculos_coherentes(bloque)],
    }


def intervalos_vinculados(v):
    imp = v.importacion
    duracion = timedelta(seconds=imp.intervalo_s)
    desfase = timedelta(seconds=imp.desfase_s)
    zona = ZoneInfo(imp.zona_horaria)
    consulta = (MedicionAcustica.objects.filter(importacion=imp, sesion_id=v.bloque.sesion_id,
                                                fecha_utc__gt=v.inicio_utc - duracion,
                                                fecha_utc__lt=v.fin_utc)
                .order_by('fecha_utc', 'pk').values('id', 'fecha_utc', 'nivel_dba'))
    for fila in consulta.iterator(chunk_size=1000):
        t = fila['fecha_utc']
        yield {
            'medicion_id': fila['id'], 'bloque_id': v.bloque_id, 'metodo_ventana': v.metodo_ventana,
            'importacion_id': imp.pk, 'importacion_sha256': imp.sha256, 'sintetico': imp.sintetico,
            'entorno': imp.entorno, 'zona_archivo': imp.zona_horaria,
            'fecha_original_reconstruida': (t - desfase).astimezone(zona).isoformat(),
            'fecha_corregida_utc': t, 'nivel_dba': fila['nivel_dba'], 'unidad': 'dB(A)',
            'intervalo_s': imp.intervalo_s, 'desfase_s': imp.desfase_s,
            'solapamiento_s': solapamiento_segundos(t, v.inicio_utc, v.fin_utc, imp.intervalo_s),
            'inicio_solapamiento_utc': max(v.inicio_utc, t), 'fin_solapamiento_utc': min(v.fin_utc, t + duracion),
        }
