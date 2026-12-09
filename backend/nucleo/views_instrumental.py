"""Importación y consulta del banco técnico de instrumentación."""

from datetime import datetime

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from rest_framework.decorators import api_view, parser_classes, permission_classes, throttle_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from .exportacion import respuesta_csv
from .instrumental import (
    CATEGORIA, COLUMNAS, CONTRATO, HUELLAS_FUENTE, INTERVALO_S, MAX_CSV, MAX_MANIFIESTO, ORIGEN,
    PONDERACION_FRECUENCIAL, PONDERACION_TEMPORAL, TOTAL, leer_paquete, marca_derivada,
)
from .models import NivelInstrumental, TomaInstrumental
from .seguridad import EsInvestigador, limite
from .views_investigador import investigador


CAMPOS_PROCEDENCIA = ('contrato', 'origen', 'categoria', 'perfil_decodificador',
                      'validada_metrologicamente', 'zona_del_reloj_instrumental',
                      'marcas_derivadas_de_inicio_e_intervalo', *HUELLAS_FUENTE, 'sha256_manifiesto')


def exigir_banco():
    if not settings.BANCO_INSTRUMENTAL_HABILITADO or settings.ENTORNO_RECOLECCION != 'demo':
        raise Http404


def resumen(toma):
    return {
        'id': toma.pk, 'equipo_modelo': 'WT1355A', 'contrato': CONTRATO, 'origen': ORIGEN,
        'categoria': CATEGORIA, 'perfil_decodificador': toma.perfil_decodificador,
        'validada_metrologicamente': False, 'zona_del_reloj_instrumental': None,
        'marcas_derivadas_de_inicio_e_intervalo': True, 'registros': TOTAL, 'intervalo_s': INTERVALO_S,
        'inicio_reloj_instrumento': toma.inicio_reloj_instrumento,
        'ponderacion_frecuencial': PONDERACION_FRECUENCIAL, 'ponderacion_temporal': PONDERACION_TEMPORAL,
        'sha256_manifiesto': toma.sha256_manifiesto, **{campo: getattr(toma, campo) for campo in HUELLAS_FUENTE},
    }


def serie(toma):
    inicio = datetime.fromisoformat(toma.inicio_reloj_instrumento)
    for orden, nivel in toma.niveles.values_list('registro', 'nivel_indicado_db'):
        yield {
            'registro': orden, 'hora_reloj_instrumento_derivada': marca_derivada(inicio, orden),
            'nivel_indicado_db': format(nivel, 'f'), 'ponderacion_frecuencial': PONDERACION_FRECUENCIAL,
            'ponderacion_temporal': PONDERACION_TEMPORAL, 'intervalo_s': INTERVALO_S,
        }


def leer_carga(request, campo, limite_bytes, extension):
    archivos = request.FILES.getlist(campo)
    if len(archivos) != 1 or not archivos[0].name.lower().endswith(extension):
        raise ValueError(f'Cargue un solo archivo {extension} para {campo}.')
    archivo = archivos[0]
    if archivo.size > limite_bytes:
        raise ValueError(f'El archivo {extension} excede el límite para este contrato.')
    return archivo.read(limite_bytes + 1)


@never_cache
@api_view(['GET'])
@investigador
def tomas(request):
    exigir_banco()
    return Response([resumen(toma) for toma in TomaInstrumental.objects.order_by('-pk')[:100]])


@never_cache
@api_view(['POST'])
@parser_classes([MultiPartParser])
@permission_classes([EsInvestigador])
@throttle_classes([limite('investigador'), limite('importacion')])
def importar(request):
    exigir_banco()
    try:
        contenido = leer_carga(request, 'archivo', MAX_CSV, '.csv')
        procedencia = leer_carga(request, 'procedencia', MAX_MANIFIESTO, '.json')
        metadatos, niveles = leer_paquete(contenido, procedencia)
    except ValueError as exc:
        return Response({'detalle': str(exc)}, status=400)
    try:
        with transaction.atomic():
            toma = TomaInstrumental.objects.create(registrado_por=request.user.get_username(), **metadatos)
            NivelInstrumental.objects.bulk_create(
                [NivelInstrumental(toma=toma, registro=i, nivel_indicado_db=nivel)
                 for i, nivel in enumerate(niveles, start=1)])
    except IntegrityError:
        anterior = TomaInstrumental.objects.filter(
            Q(sha256_csv=metadatos['sha256_csv']) | Q(sha256_intercambio=metadatos['sha256_intercambio'])
            | Q(sha256_entrada_windows=metadatos['sha256_entrada_windows'])).first()
        if anterior is None:
            raise
        return Response({'detalle': 'La toma o su evidencia ya están registradas.', 'id': anterior.pk}, status=409)
    return Response(resumen(toma), status=201)


@never_cache
@api_view(['GET'])
@investigador
def detalle(request, toma_id):
    exigir_banco()
    toma = get_object_or_404(TomaInstrumental, pk=toma_id)
    return Response({**resumen(toma), 'niveles': list(serie(toma))})


@never_cache
@api_view(['GET'])
@investigador
def descargar(request, toma_id):
    exigir_banco()
    toma = get_object_or_404(TomaInstrumental, pk=toma_id)
    meta = resumen(toma)
    procedencia = {campo: meta[campo] for campo in CAMPOS_PROCEDENCIA}
    filas = ({**fila, **procedencia} for fila in serie(toma))
    return respuesta_csv(f'toma-instrumental-{toma_id}', ORIGEN, (*COLUMNAS, *CAMPOS_PROCEDENCIA), filas)
