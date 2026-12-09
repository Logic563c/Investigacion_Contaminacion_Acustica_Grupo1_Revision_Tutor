"""Módulo acústico y de contexto (solo investigador).

- Ficha de sala versionada: cada POST crea una versión nueva; nada se sobrescribe (B12).
- Importación: archivo protegido, sin duplicados por SHA-256 (B11), documentación instrumental (B10) y bloqueo de
  datos reales hasta disponer de un adaptador validado del WT1355A.
- Vinculación por método: `ventana-servidor-v1` (Hito 3, congelado) y `ventana-estimulos-v2` (B6, B7, B9).
"""
import hashlib

from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, parser_classes, permission_classes, throttle_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from .acustica import (ADAPTADOR_REAL_DISPONIBLE, CONTRATO_IMPORTACION, DESFASE_ARCHIVO_DEMO_S, ETIQUETAS,
                       METODOS_VINCULACION, MAX_BYTES, excel_demo, indicadores, indicadores_v2, leer_excel)
from .models import Bloque, FichaSala, ImportacionAcustica, MedicionAcustica, Sesion, VinculoAcustico
from .seguridad import EsInvestigador, limite
from .serializers import CAMPOS_FICHA, FichaSerializer, ImportacionSerializer, VinculoSerializer
from .views_investigador import investigador


def ficha_dict(f):
    return {'version': f.version, 'registrado_utc': f.registrado_utc, 'registrado_por': f.registrado_por,
            **{k: getattr(f, k) for k in CAMPOS_FICHA}}


@api_view(['GET'])
@investigador
def bloques_disponibles(request):
    """Compatibilidad con el Hito 3: bloques cerrados (ahora solo para el investigador)."""
    consulta = Bloque.objects.filter(estado__in=['finalizado', 'interrumpido']).order_by('-inicio_utc')
    return Response(list(consulta.values('id', 'sesion_id', 'sesion__participante_id', 'estado', 'version_tarea',
                                         'bloque_valido', 'inicio_utc', 'fin_utc')))


@api_view(['GET'])
@investigador
def archivo_demo(request, bloque_id):
    b = get_object_or_404(Bloque, pk=bloque_id, estado__in=['finalizado', 'interrumpido'], fin_utc__isnull=False)
    try:
        contenido = excel_demo(b.inicio_utc, b.fin_utc, desfase_s=DESFASE_ARCHIVO_DEMO_S)
    except ValueError as e:
        return Response({'detalle': str(e)}, status=400)
    r = HttpResponse(contenido, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    r['Content-Disposition'] = 'attachment; filename="SINTETICO_WT1355A.xlsx"'
    return r


@api_view(['POST'])
@parser_classes([MultiPartParser])
@permission_classes([EsInvestigador])
@throttle_classes([limite('investigador'), limite('importacion')])
def importar(request, sesion_id):
    s = get_object_or_404(Sesion, pk=sesion_id)
    archivo = request.FILES.get('archivo')
    if archivo is not None and archivo.size > MAX_BYTES:
        return Response({'detalle': 'Archivo superior a 2 MB.'}, status=400)
    v = ImportacionSerializer(data=request.data)
    v.is_valid(raise_exception=True)
    d = v.validated_data
    archivo = d['archivo']
    if not archivo.name.lower().endswith('.xlsx'):
        return Response({'detalle': 'Solo .xlsx'}, status=400)
    if not d['sintetico']:
        # Bloqueo explícito: no hay adaptador validado del WT1355A ni entorno piloto autorizado.
        if not ADAPTADOR_REAL_DISPONIBLE or s.entorno != 'piloto':
            return Response({'detalle': 'Importación de datos reales bloqueada hasta validar el formato y el equipo '
                                        'WT1355A y autorizar el piloto. Marque el archivo como sintético.'}, status=403)
    contenido = archivo.read(MAX_BYTES + 1)
    huella = hashlib.sha256(contenido).hexdigest()
    previa = ImportacionAcustica.objects.filter(sesion=s, sha256=huella).first()
    if previa is not None:
        return Response({'detalle': 'Este archivo ya fue importado en la sesión.', 'importacion_id': previa.pk},
                        status=409)
    try:
        filas = leer_excel(contenido, d['zona_horaria'], d['desfase_s'], d['intervalo_s'])
    except ValueError as e:
        return Response({'detalle': str(e)}, status=400)
    meta = {k: d[k] for k in ('equipo_modelo', 'equipo_serie', 'clase_iec', 'ponderacion_frecuencial',
                              'ponderacion_temporal', 'posicion', 'altura_m', 'verificacion_realizada',
                              'verificacion_detalle', 'metodo_desfase')}
    try:
        with transaction.atomic():
            imp = ImportacionAcustica.objects.create(
                sesion=s, archivo=archivo.name[:160], sha256=huella, zona_horaria=d['zona_horaria'],
                desfase_s=d['desfase_s'], intervalo_s=d['intervalo_s'], sintetico=d['sintetico'], entorno=s.entorno,
                contrato_importacion=CONTRATO_IMPORTACION, registrado_por=request.user.get_username(), **meta)
            etiqueta_equipo = f"{d['equipo_modelo']}-{'sintetico' if d['sintetico'] else 'real'}"[:80]
            MedicionAcustica.objects.bulk_create([
                MedicionAcustica(sesion=s, importacion=imp, fecha_utc=t, nivel_dba=n, equipo=etiqueta_equipo,
                                 origen_archivo=imp.archivo) for t, n in filas])
    except IntegrityError:
        return Response({'detalle': 'Este archivo ya fue importado en la sesión.'}, status=409)
    return Response({'importacion_id': imp.pk, 'n_muestras': len(filas), 'sintetico': imp.sintetico,
                     'desfase_s': imp.desfase_s, 'contrato_importacion': imp.contrato_importacion}, status=201)


@api_view(['GET', 'POST', 'PUT'])
@investigador
def ficha(request, sesion_id):
    s = get_object_or_404(Sesion, pk=sesion_id)
    if request.method == 'PUT':
        return Response({'detalle': 'La ficha ya no se sobrescribe: use POST para registrar una versión nueva. '
                                    'La percepción la responde el participante al terminar cada bloque.'}, status=405)
    if request.method == 'GET':
        versiones = [ficha_dict(f) for f in s.fichas_sala.order_by('version')]
        return Response({'sesion_id': str(s.pk), 'vigente': versiones[-1] if versiones else None, 'historial': versiones})
    v = FichaSerializer(data=request.data)
    v.is_valid(raise_exception=True)
    with transaction.atomic():
        Sesion.objects.select_for_update().get(pk=s.pk)
        ultima = s.fichas_sala.order_by('-version').first()
        f = FichaSala.objects.create(sesion=s, version=(ultima.version + 1) if ultima else 1,
                                     registrado_utc=timezone.now(), registrado_por=request.user.get_username(),
                                     **v.validated_data)
    return Response({'sesion_id': str(s.pk), 'ficha': ficha_dict(f)}, status=201)


def vinculo_dict(v, b):
    return {'bloque_id': str(b.pk), 'sesion_id': str(b.sesion_id), 'codigo_participante': b.sesion.participante_id,
            'importacion_id': v.importacion_id, 'sintetico': v.importacion.sintetico,
            'metodo_ventana': v.metodo_ventana, 'version_indicadores': v.version_indicadores,
            'inicio_utc': v.inicio_utc, 'fin_utc': v.fin_utc, 'indicadores': v.indicadores, 'etiquetas': ETIQUETAS,
            'metricas_go_nogo': b.metricas, 'bloque_valido': b.bloque_valido, 'estado_bloque': b.estado}


@api_view(['GET'])
@investigador
def vinculos(request, bloque_id):
    b = get_object_or_404(Bloque.objects.select_related('sesion'), pk=bloque_id)
    return Response([vinculo_dict(v, b) for v in b.vinculos_acusticos.select_related('importacion').order_by('creado_utc')])


@api_view(['GET', 'POST'])
@investigador
def vincular(request, bloque_id):
    b = get_object_or_404(Bloque.objects.select_related('sesion'), pk=bloque_id)
    if request.method == 'GET':
        metodo = request.query_params.get('metodo', 'ventana-servidor-v1')
        v = get_object_or_404(VinculoAcustico.objects.select_related('importacion'), bloque=b, metodo_ventana=metodo)
        return Response(vinculo_dict(v, b))
    s = VinculoSerializer(data=request.data)
    if not s.is_valid():
        return Response({'detalle': 'Importación o método inválido.', 'errores': s.errors}, status=400)
    metodo = s.validated_data['metodo_ventana']
    imp = get_object_or_404(ImportacionAcustica, pk=s.validated_data['importacion_id'], sesion=b.sesion)
    if not b.sesion.fichas_sala.exists():
        return Response({'detalle': 'Registre primero la ficha de sala de la sesión.'}, status=400)
    muestras = list(imp.muestras.order_by('fecha_utc').values_list('fecha_utc', 'nivel_dba'))
    if metodo == 'ventana-servidor-v1':
        # Regla y cálculo del Hito 3 sin cambios.
        if b.estado != 'finalizado' or not b.fin_utc:
            return Response({'detalle': 'Solo bloques finalizados (regla del método v1).'}, status=400)
        inicio, fin = b.inicio_utc, b.fin_utc
        try:
            m = indicadores(muestras, inicio, fin, imp.intervalo_s)
        except ValueError as e:
            return Response({'detalle': str(e)}, status=400)
    else:
        if b.estado not in ('finalizado', 'interrumpido') or not b.fin_utc:
            return Response({'detalle': 'Solo bloques terminados (no en curso ni abandonados).'}, status=400)
        if b.primer_estimulo_utc is None or b.fin_ensayos_utc is None:
            return Response({'detalle': 'El bloque no tiene delimitación por estímulos (versión histórica). '
                                        'Use el método ventana-servidor-v1.'}, status=400)
        conf = b.configuracion
        inicio, fin = b.primer_estimulo_utc, b.fin_ensayos_utc
        try:
            m = indicadores_v2(muestras, inicio, fin, imp.intervalo_s,
                               min_intervalos=conf.get('vinculacion_min_intervalos', 10),
                               cobertura_minima=conf.get('vinculacion_cobertura_minima', 1.0))
        except ValueError as e:
            return Response({'detalle': str(e)}, status=400)
    with transaction.atomic():
        Bloque.objects.select_for_update().get(pk=b.pk)
        if VinculoAcustico.objects.filter(bloque=b, metodo_ventana=metodo).exists():
            return Response({'detalle': 'Bloque ya vinculado con este método; no se reemplazan resultados.'}, status=409)
        v = VinculoAcustico.objects.create(bloque=b, importacion=imp, metodo_ventana=metodo,
                                           version_indicadores=METODOS_VINCULACION[metodo]['version_indicadores'],
                                           inicio_utc=inicio, fin_utc=fin, indicadores=m,
                                           registrado_por=request.user.get_username())
    return Response(vinculo_dict(v, b), status=201)
