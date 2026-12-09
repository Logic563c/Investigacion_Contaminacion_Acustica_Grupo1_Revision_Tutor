"""API del INVESTIGADOR: requiere usuario de Django con is_staff (sesión + CSRF)."""
from uuid import UUID

from django.conf import settings
from django.db.models import Q

from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Bloque
from .resultados import estado_calidad
from .seguridad import EsInvestigador, limite
from .serializers import AbandonoSerializer
from .views import abandonar


def investigador(funcion):
    funcion = permission_classes([EsInvestigador])(funcion)
    funcion = throttle_classes([limite('investigador')])(funcion)
    return funcion


def datos_acceso(usuario):
    autenticado = bool(usuario and usuario.is_authenticated and usuario.is_staff)
    datos = {'autenticado': autenticado, 'usuario': usuario.get_username() if autenticado else None}
    if autenticado and settings.BANCO_INSTRUMENTAL_HABILITADO and settings.ENTORNO_RECOLECCION == 'demo':
        datos['banco_instrumental'] = True
    return datos


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def sesion_investigador(request):
    return Response(datos_acceso(request.user))


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([limite('login')])
def iniciar_sesion(request):
    SessionAuthentication().enforce_csrf(request)  # también se protege el formulario de inicio de sesión
    usuario = authenticate(request, username=str(request.data.get('usuario', ''))[:150],
                           password=str(request.data.get('clave', ''))[:200])
    if usuario is None or not usuario.is_staff:
        return Response({'detalle': 'Credenciales inválidas.'}, status=400)
    login(request, usuario)
    return Response(datos_acceso(usuario))


@api_view(['POST'])
@investigador
def cerrar_sesion(request):
    logout(request)
    return Response({'autenticado': False})


@api_view(['GET'])
@investigador
def listar_bloques(request):
    """Bloques para la vista del investigador. ?estado=finalizado,interrumpido (por defecto: cerrados)."""
    estados = [e for e in request.query_params.get('estado', 'finalizado,interrumpido').split(',') if e]
    consulta = Bloque.objects.filter(estado__in=estados, sesion__entorno=request.query_params.get('entorno', 'demo'))
    version = request.query_params.get('version')
    if version:
        consulta = consulta.filter(version_tarea=version)
    buscar = request.query_params.get('buscar', '')[:36].strip()
    if buscar:
        criterio = Q(sesion__participante__codigo__icontains=buscar)
        try:
            identificador = UUID(buscar)
        except ValueError:
            pass
        else:
            criterio |= Q(pk=identificador) | Q(sesion_id=identificador)
        consulta = consulta.filter(criterio)
    consulta = (consulta.select_related('sesion')
                .prefetch_related('vinculos_acusticos').order_by('-inicio_utc', 'pk'))[:500]
    datos = [{'id': str(b.id), 'sesion_id': str(b.sesion_id), 'codigo_participante': b.sesion.participante_id,
              'entorno': b.sesion.entorno, 'estado': b.estado, 'version_tarea': b.version_tarea, 'orden': b.orden,
              'bloque_valido': b.bloque_valido, 'inicio_utc': b.inicio_utc, 'fin_utc': b.fin_utc,
              'primer_estimulo_utc': b.primer_estimulo_utc, 'fin_ensayos_utc': b.fin_ensayos_utc,
              'estado_calidad': estado_calidad(b),
              'vinculos': sorted(v.metodo_ventana for v in b.vinculos_acusticos.all())} for b in consulta]
    return Response(datos)


@api_view(['GET'])
@investigador
def metricas_bloque(request, bloque_id):
    bloque = get_object_or_404(Bloque.objects.select_related('sesion'), pk=bloque_id)
    registros = list(bloque.ensayos.values(
        'orden', 'tipo_estimulo', 'solicitado_ms', 'presentado_ms', 'pintado_ms', 'instante_presentacion_utc',
        'respondio', 'respuesta_ms', 'latencia_ms', 'referencia_latencia', 'interrumpido', 'motivo_interrupcion',
        'pulsaciones_extra', 'clasificacion'))
    return Response({'bloque_id': str(bloque.id), 'sesion_id': str(bloque.sesion_id),
                     'codigo_participante': bloque.sesion.participante_id, 'entorno': bloque.sesion.entorno,
                     'version_tarea': bloque.version_tarea, 'estado': bloque.estado,
                     'bloque_valido': bloque.bloque_valido, 'calidad': bloque.calidad,
                     'configuracion': bloque.configuracion, 'metricas': bloque.metricas,
                     'motivo_abandono': bloque.motivo_abandono or None, 'abandono_utc': bloque.abandono_utc,
                     'ensayos': registros})


@api_view(['POST'])
@investigador
def abandonar_bloque_investigador(request, bloque_id):
    """Permite cerrar como abandonados bloques huérfanos (p. ej. sesiones históricas sin token)."""
    s = AbandonoSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    with transaction.atomic():
        bloque = get_object_or_404(Bloque.objects.select_for_update(), pk=bloque_id)
        try:
            cambio = abandonar(bloque, s.validated_data['motivo'], s.validated_data['detalle'])
        except ValueError as e:
            return Response({'detalle': str(e)}, status=409)
    return Response({'bloque_id': str(bloque.pk), 'estado': 'abandonado', 'ya_abandonado': not cambio})
