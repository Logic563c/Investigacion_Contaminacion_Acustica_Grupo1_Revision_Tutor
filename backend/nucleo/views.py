"""API del PARTICIPANTE. Sin cuenta: cada petición lleva el token de su sesión (cabecera X-Sesion-Token).

Un participante solo puede leer o escribir su propia sesión y sus bloques. El desempeño se entrega únicamente
después de responder el cuestionario de percepción del bloque (F1).
"""
import hashlib
import json
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .configuracion_tarea import METADATOS, VERSION_ACTIVA, VERSIONES, generar_secuencia, tiene_reglas_de_calidad
from .consentimiento import CONSENTIMIENTOS
from .escalas import ESCALAS, ESCALA_ACTIVA
from .metricas import REGLA_EXCLUSION_V1, REGLA_EXCLUSION_V2, calcular_metricas, clasificar, evaluar_calidad
from .models import Bloque, Ensayo, Participante, Percepcion, Sesion
from .seguridad import exigir_token, limite, nuevo_token
from .serializers import (AbandonoSerializer, BloqueCrearSerializer, EnsayoCrearSerializer, PercepcionSerializer,
                          SesionCrearSerializer)

ESTADOS_CERRADOS = ('finalizado', 'interrumpido')


def publico(throttle=None):
    """Decorador: vista sin autenticación de Django (el participante se identifica con su token)."""
    def envolver(funcion):
        funcion = authentication_classes([])(funcion)
        funcion = permission_classes([AllowAny])(funcion)
        if throttle:
            funcion = throttle_classes([limite(throttle)])(funcion)
        return funcion
    return envolver


def consentimiento_activo():
    """Devuelve (version, texto) del consentimiento vigente o (None, motivo) si la recolección está bloqueada."""
    if settings.ENTORNO_RECOLECCION == 'demo':
        return 'demo-tecnica-v1', CONSENTIMIENTOS['demo-tecnica-v1']
    version = settings.CONSENTIMIENTO_PILOTO_VERSION
    texto = CONSENTIMIENTOS.get(version)
    if not settings.RECOLECCION_PILOTO_HABILITADA or not texto or not texto.get('autoriza_recoleccion_cientifica'):
        return None, ('Recolección piloto bloqueada: falta el consentimiento aprobado y la autorización '
                      'correspondiente. El consentimiento de demostración no autoriza recolectar datos científicos.')
    return version, texto


def _sesion_del_participante(request, sesion_id, bloquear=False):
    consulta = Sesion.objects.select_for_update() if bloquear else Sesion.objects
    sesion = get_object_or_404(consulta, pk=sesion_id)
    exigir_token(request, sesion)
    return sesion


def _bloque_del_participante(request, bloque_id, bloquear=False):
    consulta = Bloque.objects.select_for_update() if bloquear else Bloque.objects
    bloque = get_object_or_404(consulta.select_related('sesion') if not bloquear else consulta, pk=bloque_id)
    exigir_token(request, bloque.sesion)
    return bloque


def _tocar(sesion):
    Sesion.objects.filter(pk=sesion.pk).update(ultima_actividad_utc=timezone.now())


def huella(datos):
    return hashlib.sha256(json.dumps(datos, sort_keys=True, default=str).encode('utf-8')).hexdigest()


def abandonar(bloque, motivo, detalle=''):
    """Abandono controlado (B1). Idempotente. `bloque` debe venir bloqueado con select_for_update."""
    if bloque.estado == 'abandonado':
        return False
    if bloque.estado != 'en_curso':
        raise ValueError('Solo se abandona un bloque en curso.')
    bloque.estado = 'abandonado'
    bloque.motivo_abandono = motivo
    bloque.detalle_abandono = detalle[:200]
    bloque.abandono_utc = timezone.now()
    bloque.calidad = {'evaluada': False, 'motivo': 'Bloque abandonado; no se calculan métricas.'}
    bloque.save(update_fields=['estado', 'motivo_abandono', 'detalle_abandono', 'abandono_utc', 'calidad'])
    return True


def resumen_bloque(bloque):
    ordenes = list(bloque.ensayos.values_list('orden', flat=True))
    return {'bloque_id': str(bloque.pk), 'orden': bloque.orden, 'estado': bloque.estado,
            'version_tarea': bloque.version_tarea, 'n_ensayos_previstos': len(bloque.secuencia),
            'ordenes_registrados': ordenes, 'percepcion_registrada': bloque.percepciones.exists(),
            'motivo_abandono': bloque.motivo_abandono or None}


# ---------------------------------------------------------------- información pública

@api_view(['GET'])
@publico()
def salud(request):
    from django.db import connection
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
    except Exception:
        return Response({'ok': False, 'db': 'sin_conexion'}, status=503)
    return Response({'ok': True, 'version': settings.VERSION_PROTOTIPO, 'db': 'postgresql',
                     'entorno': settings.ENTORNO_RECOLECCION})


@api_view(['GET'])
@publico()
def versiones(request):
    return Response({'versiones': VERSIONES, 'metadatos': METADATOS, 'version_activa': VERSION_ACTIVA,
                     'advertencia': 'Parámetros provisionales para demostración, no validados ni aprobados por el tutor.'})


@api_view(['GET'])
@publico()
def escalas(request):
    return Response({'version_activa': ESCALA_ACTIVA, 'escalas': ESCALAS})


@api_view(['GET'])
@publico()
def consentimiento(request):
    version, texto = consentimiento_activo()
    if version is None:
        return Response({'detalle': texto, 'bloqueado': True}, status=503)
    return Response({'version': version, 'entorno': settings.ENTORNO_RECOLECCION, **texto})


# ---------------------------------------------------------------- sesión

@api_view(['POST'])
@publico('sesion_nueva')
def crear_sesion(request):
    s = SesionCrearSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    version, texto = consentimiento_activo()
    if version is None:
        return Response({'detalle': texto}, status=503)
    if d['version_consentimiento'] != version:
        return Response({'detalle': 'La versión del consentimiento no coincide con la vigente.'}, status=400)
    entorno = settings.ENTORNO_RECOLECCION
    token, token_hash = nuevo_token()
    ahora = timezone.now()
    with transaction.atomic():
        codigo = d.get('codigo_participante') or ''
        if codigo:
            # Reutilización del mismo código seudónimo en otra sesión (B4). Mensaje genérico si no existe.
            participante = Participante.objects.filter(codigo=codigo, entorno=entorno).first()
            if participante is None:
                return Response({'detalle': 'Código no encontrado. Verifique el código o solicite uno nuevo.'}, status=404)
            nuevo = False
        else:
            participante = None
            for _ in range(5):
                try:
                    with transaction.atomic():
                        participante = Participante.objects.create(codigo=secrets.token_hex(6).upper(), entorno=entorno)
                    break
                except IntegrityError:
                    continue
            if participante is None:
                return Response({'detalle': 'Error al generar código seudónimo'}, status=503)
            nuevo = True
        sesion = Sesion.objects.create(participante=participante, zona_horaria=d['zona_horaria'],
                                       consentimiento_registrado=True, entorno=entorno,
                                       version_consentimiento=version, consentimiento_utc=ahora,
                                       token_hash=token_hash, ultima_actividad_utc=ahora)
    return Response({'id': str(sesion.pk), 'token_sesion': token, 'codigo_participante': participante.codigo,
                     'participante_nuevo': nuevo, 'entorno': entorno, 'version_consentimiento': version,
                     'consentimiento_utc': ahora.isoformat(), 'fecha_inicio_utc': sesion.fecha_inicio_utc.isoformat(),
                     'zona_horaria': sesion.zona_horaria}, status=201)


@api_view(['GET'])
@publico('participante')
def estado_sesion(request, sesion_id):
    """Recuperación tras recargar la página: indica en qué etapa quedó la sesión."""
    sesion = _sesion_del_participante(request, sesion_id)
    bloques = list(sesion.bloques.order_by('orden'))
    ultimo = bloques[-1] if bloques else None
    if ultimo is None:
        etapa = 'tarea'
    elif ultimo.estado == 'en_curso':
        etapa = ('cierre_pendiente' if ultimo.ensayos.count() == len(ultimo.secuencia) else 'bloque_incompleto')
    elif ultimo.estado == 'abandonado':
        etapa = 'tarea'
    elif not ultimo.percepciones.exists():
        etapa = 'cuestionario'
    else:
        etapa = 'cierre'
    return Response({'sesion_id': str(sesion.pk), 'codigo_participante': sesion.participante_id,
                     'entorno': sesion.entorno, 'version_consentimiento': sesion.version_consentimiento,
                     'etapa': etapa, 'bloque_actual': resumen_bloque(ultimo) if ultimo else None,
                     'bloques': [resumen_bloque(b) for b in bloques]})


# ---------------------------------------------------------------- bloques y ensayos

@api_view(['POST'])
@publico('participante')
def crear_bloque(request, sesion_id):
    s = BloqueCrearSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    version = s.validated_data['version_tarea']
    reloj_cliente = s.validated_data.get('reloj_cliente_utc')
    with transaction.atomic():
        # Bloqueo de la sesión: evita dos bloques con el mismo ordinal simultáneos.
        sesion = _sesion_del_participante(request, sesion_id, bloquear=True)
        if Bloque.objects.filter(sesion=sesion, estado='en_curso').exists():
            return Response({'detalle': 'Ya existe un bloque en curso. Ciérrelo o abandónelo primero.'}, status=409)
        siguiente = (Bloque.objects.filter(sesion=sesion).aggregate(m=Max('orden'))['m'] or 0) + 1
        semilla = secrets.randbelow(2_000_000_000)
        secuencia = generar_secuencia(version, semilla)
        ahora = timezone.now()
        desfase = None
        if reloj_cliente is not None:
            desfase = (ahora - reloj_cliente).total_seconds() * 1000
            if abs(desfase) > 86_400_000:
                desfase = None  # reloj del cliente absurdo: no se usa para delimitar
        bloque = Bloque.objects.create(sesion=sesion, orden=siguiente, version_tarea=version, semilla=semilla,
                                       configuracion=VERSIONES[version].copy(), secuencia=secuencia,
                                       desfase_reloj_cliente_ms=desfase)
    _tocar(sesion)
    return Response({'bloque_id': str(bloque.pk), 'orden': siguiente, 'semilla': semilla, 'version_tarea': version,
                     'configuracion': bloque.configuracion, 'secuencia': secuencia}, status=201)


@api_view(['POST'])
@publico('participante')
def registrar_ensayo(request, bloque_id):
    s = EnsayoCrearSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    marca = huella(d)
    with transaction.atomic():
        bloque = _bloque_del_participante(request, bloque_id, bloquear=True)
        existente = Ensayo.objects.filter(bloque=bloque, orden=d['orden']).first()
        if existente is not None:
            # Reintento idempotente: mismo contenido → se confirma sin duplicar; contenido distinto → conflicto.
            if existente.huella_payload and existente.huella_payload == marca:
                return Response({'id': existente.pk, 'orden': existente.orden,
                                 'clasificacion': existente.clasificacion, 'duplicado': True}, status=200)
            return Response({'detalle': 'Ensayo ya registrado con otro contenido. No se sobrescriben resultados.'},
                            status=409)
        if bloque.estado != 'en_curso':
            return Response({'detalle': 'El bloque ya está cerrado o abandonado.'}, status=409)
        if d['orden'] > len(bloque.secuencia):
            return Response({'detalle': 'Número de ensayo fuera de la secuencia.'}, status=400)
        previsto = bloque.secuencia[d['orden'] - 1]
        if previsto['tipo_estimulo'] != d['tipo_estimulo']:
            return Response({'detalle': 'Estímulo diferente al plan de la versión.'}, status=400)
        conf = bloque.configuracion
        reglas = conf if tiene_reglas_de_calidad(conf) else None
        if d['respondio']:
            if reglas is None and d['latencia_ms'] > conf['ventana_respuesta_ms']:
                # Regla histórica de piloto-v1 (se conserva sin cambios).
                return Response({'detalle': 'Respuesta fuera de ventana temporal.'}, status=400)
            if reglas is not None and d['latencia_ms'] > conf['latencia_maxima_registrable_ms']:
                return Response({'detalle': 'Latencia fuera del rango registrable.'}, status=400)
        if reglas is not None and not d.get('interrumpido') and d.get('pintado_ms') is None:
            return Response({'detalle': 'Esta versión exige el instante de pintado estimado.'}, status=400)
        categoria = clasificar(d['tipo_estimulo'], d['respondio'], d.get('interrumpido', False),
                               d.get('latencia_ms'), reglas)
        ensayo = Ensayo.objects.create(
            bloque=bloque, orden=d['orden'], tipo_estimulo=d['tipo_estimulo'],
            solicitado_ms=d['solicitado_ms'], presentado_ms=d.get('presentado_ms'), pintado_ms=d.get('pintado_ms'),
            instante_presentacion_utc=d.get('instante_presentacion_utc'),
            respondio=d['respondio'], respuesta_ms=d.get('respuesta_ms'), latencia_ms=d.get('latencia_ms'),
            referencia_latencia=conf.get('referencia_latencia', 'presentado_raf'),
            interrumpido=d.get('interrumpido', False), motivo_interrupcion=d.get('motivo_interrupcion', ''),
            pulsaciones_extra=d.get('pulsaciones_extra', []), clasificacion=categoria,
            recibido_utc=timezone.now(), huella_payload=marca,
        )
    _tocar(bloque.sesion)
    return Response({'id': ensayo.pk, 'orden': ensayo.orden, 'clasificacion': categoria, 'duplicado': False},
                    status=201)


def _limites_por_estimulos(bloque):
    """Delimitación v2 (B6): primer estímulo pintado → fin de la ventana del último ensayo, en hora del servidor."""
    if bloque.desfase_reloj_cliente_ms is None:
        return None, None
    ensayos = [e for e in bloque.ensayos.all() if e.instante_presentacion_utc is not None]
    if not ensayos:
        return None, None
    desfase = timedelta(milliseconds=bloque.desfase_reloj_cliente_ms)

    def pintado(e):
        extra = (e.pintado_ms - e.presentado_ms) if (e.pintado_ms is not None and e.presentado_ms is not None) else 0
        return e.instante_presentacion_utc + desfase + timedelta(milliseconds=extra)
    primero = min(ensayos, key=lambda e: e.orden)
    ultimo = max(ensayos, key=lambda e: e.orden)
    return pintado(primero), pintado(ultimo) + timedelta(milliseconds=bloque.configuracion['ventana_respuesta_ms'])


@api_view(['POST'])
@publico('participante')
def cerrar_bloque(request, bloque_id):
    with transaction.atomic():
        bloque = _bloque_del_participante(request, bloque_id, bloquear=True)
        if bloque.estado in ESTADOS_CERRADOS:
            return Response({'bloque_id': str(bloque.id), 'estado': bloque.estado, 'ya_cerrado': True,
                             'percepcion_pendiente': not bloque.percepciones.exists()})
        if bloque.estado == 'abandonado':
            return Response({'detalle': 'El bloque fue abandonado y no puede cerrarse.'}, status=409)
        ensayos = list(Ensayo.objects.filter(bloque=bloque).values('orden', 'clasificacion', 'latencia_ms'))
        esperados = set(range(1, len(bloque.secuencia) + 1))
        observados = {x['orden'] for x in ensayos}
        if observados != esperados:
            return Response({'detalle': 'Faltan registros de ensayos',
                             'ordenes_pendientes': sorted(esperados - observados)}, status=409)
        conf = bloque.configuracion
        v2 = tiene_reglas_de_calidad(conf)
        metricas = calcular_metricas(ensayos, REGLA_EXCLUSION_V2 if v2 else REGLA_EXCLUSION_V1)
        bloque.metricas = metricas
        for campo in ('exactitud', 'tasa_omision', 'tasa_falsas_alarmas', 'mediana_latencia_ms'):
            setattr(bloque, campo, metricas[campo])
        bloque.fin_utc = timezone.now()
        campos = ['metricas', 'exactitud', 'tasa_omision', 'tasa_falsas_alarmas', 'mediana_latencia_ms', 'estado',
                  'fin_utc', 'calidad', 'bloque_valido']
        if v2:
            # Estado de ejecución y calidad separados (B5): un bloque completo siempre queda 'finalizado'.
            bloque.estado = 'finalizado'
            bloque.calidad = evaluar_calidad(metricas, conf)
            bloque.bloque_valido = bloque.calidad['bloque_valido']
            bloque.primer_estimulo_utc, bloque.fin_ensayos_utc = _limites_por_estimulos(bloque)
            campos += ['primer_estimulo_utc', 'fin_ensayos_utc']
        else:
            bloque.estado = 'interrumpido' if metricas['n_interrumpidos'] else 'finalizado'
            bloque.calidad = evaluar_calidad(metricas, conf)
        bloque.save(update_fields=campos)
    _tocar(bloque.sesion)
    # No se devuelve desempeño: primero el cuestionario de percepción (F1).
    return Response({'bloque_id': str(bloque.id), 'estado': bloque.estado, 'ya_cerrado': False,
                     'percepcion_pendiente': True})


@api_view(['POST'])
@publico('participante')
def abandonar_bloque(request, bloque_id):
    s = AbandonoSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    with transaction.atomic():
        bloque = _bloque_del_participante(request, bloque_id, bloquear=True)
        try:
            cambio = abandonar(bloque, s.validated_data['motivo'], s.validated_data['detalle'])
        except ValueError as e:
            return Response({'detalle': str(e)}, status=409)
    return Response({'bloque_id': str(bloque.pk), 'estado': 'abandonado', 'motivo': bloque.motivo_abandono,
                     'abandono_utc': bloque.abandono_utc, 'ya_abandonado': not cambio})


# ---------------------------------------------------------------- percepción y resultado

@api_view(['POST'])
@publico('participante')
def registrar_percepcion(request, bloque_id):
    s = PercepcionSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    with transaction.atomic():
        bloque = _bloque_del_participante(request, bloque_id, bloquear=True)
        if bloque.estado not in ESTADOS_CERRADOS:
            return Response({'detalle': 'El cuestionario se responde al terminar el bloque.'}, status=409)
        existente = Percepcion.objects.filter(bloque=bloque).first()
        if existente is not None:
            iguales = all(getattr(existente, k) == d[k] for k in d)
            if iguales:
                return Response({'percepcion_id': existente.pk, 'duplicado': True}, status=200)
            return Response({'detalle': 'El cuestionario de este bloque ya fue respondido y no se modifica.'}, status=409)
        p = Percepcion.objects.create(sesion_id=bloque.sesion_id, bloque=bloque, version=1, momento='post_bloque',
                                      respondido_utc=timezone.now(), **d)
    return Response({'percepcion_id': p.pk, 'duplicado': False}, status=201)


@api_view(['GET'])
@publico('participante')
def resultado_bloque(request, bloque_id):
    bloque = _bloque_del_participante(request, bloque_id)
    if bloque.estado not in ESTADOS_CERRADOS:
        return Response({'detalle': 'El bloque no ha terminado.'}, status=409)
    if not bloque.percepciones.exists():
        return Response({'detalle': 'Complete primero el cuestionario de percepción.'}, status=409)
    return Response({'bloque_id': str(bloque.pk), 'codigo_participante': bloque.sesion.participante_id,
                     'estado': bloque.estado, 'version_tarea': bloque.version_tarea, 'metricas': bloque.metricas,
                     'calidad': bloque.calidad, 'bloque_valido': bloque.bloque_valido,
                     'entorno': bloque.sesion.entorno})
