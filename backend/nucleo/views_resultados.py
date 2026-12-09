"""Panel descriptivo y descargas privadas del investigador."""
from django.db import connection, transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .exportacion import COLUMNAS_DICCIONARIO, ESQUEMAS, filas_diccionario, filas_ensayos, filas_resultados, respuesta_csv
from .exportacion_excel import LimiteExcel, respuesta_excel
from .models import ImportacionAcustica, Percepcion, Sesion, VinculoAcustico
from .resultados import (FiltrosSesiones, bloques_consulta, conteos_pendientes, intervalos_vinculados,
                         resumen_bloque, resumen_percepcion, resumen_sesion, sesiones_consulta, validar_filtros)
from .views_investigador import investigador

TAMANO_PAGINA = 25


@never_cache
@api_view(['GET'])
@investigador
def sesiones(request):
    filtros = validar_filtros(request, FiltrosSesiones)
    pagina = filtros['pagina']
    inicio = (pagina - 1) * TAMANO_PAGINA
    lote = list(sesiones_consulta(filtros)[inicio:inicio + TAMANO_PAGINA + 1])
    return Response({'pagina': pagina, 'hay_siguiente': len(lote) > TAMANO_PAGINA,
                     'sesiones': [{**resumen_sesion(s), 'n_bloques': s.n_bloques} for s in lote[:TAMANO_PAGINA]]})


@never_cache
@api_view(['GET'])
@investigador
def resultados_sesion(request, sesion_id):
    filtros = validar_filtros(request)
    s = get_object_or_404(Sesion, pk=sesion_id, entorno=filtros['entorno'])
    if filtros.get('sesion', sesion_id) != sesion_id:
        return Response({'detalle': 'La sesión de la ruta y el filtro deben coincidir.'}, status=400)
    bloques = list(bloques_consulta({**filtros, 'sesion': sesion_id}))
    pendientes = conteos_pendientes(bloques)
    historicas = Percepcion.objects.filter(sesion=s, bloque__isnull=True).order_by('pk')
    return Response({'sesion': resumen_sesion(s), 'bloques': [resumen_bloque(b, pendientes) for b in bloques],
                     'percepciones_historicas': [resumen_percepcion(p) for p in historicas]})


@never_cache
@api_view(['GET'])
@investigador
def intervalos(request, bloque_id, metodo):
    filtros = validar_filtros(request)
    if filtros.get('bloque', bloque_id) != bloque_id or filtros.get('metodo', metodo) != metodo:
        return Response({'detalle': 'El bloque y el método de la ruta y los filtros deben coincidir.'}, status=400)
    consulta = VinculoAcustico.objects.select_related('importacion', 'bloque').filter(
        bloque__sesion__entorno=filtros['entorno'], importacion__entorno=filtros['entorno'],
        importacion__sesion_id=F('bloque__sesion_id'))
    filtros_opcionales = {'sesion': 'bloque__sesion_id', 'version': 'bloque__version_tarea', 'estado': 'bloque__estado'}
    v = get_object_or_404(consulta, bloque_id=bloque_id, metodo_ventana=metodo,
                          **{campo: filtros[k] for k, campo in filtros_opcionales.items() if k in filtros})
    return Response(list(intervalos_vinculados(v)))


@never_cache
@api_view(['GET'])
@investigador
def importaciones_sesion(request, sesion_id):
    s = get_object_or_404(Sesion, pk=sesion_id)
    consulta = ImportacionAcustica.objects.filter(sesion=s, entorno=s.entorno).order_by('-creado_utc', '-pk')
    return Response(list(consulta.values('id', 'sintetico', 'desfase_s', 'intervalo_s', 'creado_utc',
                                         'contrato_importacion', 'sha256')))


@never_cache
@api_view(['GET'])
@investigador
def descargar(request, tipo):
    filtros = validar_filtros(request)
    entorno = filtros['entorno']
    if tipo == 'diccionario':
        return respuesta_csv(tipo, entorno, COLUMNAS_DICCIONARIO, filas_diccionario())
    if tipo not in ESQUEMAS:
        return Response({'detalle': 'Archivo CSV desconocido.'}, status=404)
    filas = filas_ensayos(filtros) if tipo == 'ensayos' else filas_resultados(tipo, filtros)
    return respuesta_csv(tipo, entorno, ESQUEMAS[tipo], filas)


@never_cache
@api_view(['GET'])
@investigador
def descargar_excel(request):
    filtros = validar_filtros(request)
    try:
        with transaction.atomic():
            # Las hojas deben consultar la misma instantánea aunque cambie una sesión durante la descarga.
            with connection.cursor() as cursor:
                cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            return respuesta_excel(filtros)
    except LimiteExcel as error:
        return Response({'detalle': str(error)}, status=422)
