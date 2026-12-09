from django.urls import path

from . import views, views_acustica, views_instrumental, views_investigador, views_resultados

# Participante (token de sesión) y consulta pública
rutas_participante = [
    path('health/', views.salud),
    path('versiones/', views.versiones),
    path('escalas/', views.escalas),
    path('consentimiento/', views.consentimiento),
    path('sesiones/', views.crear_sesion),
    path('sesiones/<uuid:sesion_id>/estado/', views.estado_sesion),
    path('sesiones/<uuid:sesion_id>/bloques/', views.crear_bloque),
    path('bloques/<uuid:bloque_id>/ensayos/', views.registrar_ensayo),
    path('bloques/<uuid:bloque_id>/cerrar/', views.cerrar_bloque),
    path('bloques/<uuid:bloque_id>/abandonar/', views.abandonar_bloque),
    path('bloques/<uuid:bloque_id>/percepcion/', views.registrar_percepcion),
    path('bloques/<uuid:bloque_id>/resultado/', views.resultado_bloque),
]

# Investigador (usuario is_staff). Se conservan las rutas del Hito 3, ahora protegidas.
rutas_investigador = [
    path('investigador/sesiones/', views_resultados.sesiones),
    path('investigador/sesiones/<uuid:sesion_id>/resultados/', views_resultados.resultados_sesion),
    path('investigador/sesiones/<uuid:sesion_id>/importaciones/', views_resultados.importaciones_sesion),
    path('investigador/bloques/<uuid:bloque_id>/intervalos/<slug:metodo>/', views_resultados.intervalos),
    path('investigador/exportaciones/resultados.xlsx', views_resultados.descargar_excel),
    path('investigador/exportaciones/<slug:tipo>.csv', views_resultados.descargar),
    path('investigador/instrumentacion/', views_instrumental.tomas),
    path('investigador/instrumentacion/importaciones/', views_instrumental.importar),
    path('investigador/instrumentacion/<int:toma_id>/', views_instrumental.detalle),
    path('investigador/instrumentacion/<int:toma_id>/serie.csv', views_instrumental.descargar),
    path('investigador/sesion/', views_investigador.sesion_investigador),
    path('investigador/login/', views_investigador.iniciar_sesion),
    path('investigador/logout/', views_investigador.cerrar_sesion),
    path('investigador/bloques/', views_investigador.listar_bloques),
    path('investigador/bloques/<uuid:bloque_id>/abandonar/', views_investigador.abandonar_bloque_investigador),
    path('bloques/<uuid:bloque_id>/metricas/', views_investigador.metricas_bloque),
    path('bloques/disponibles/', views_acustica.bloques_disponibles),
    path('bloques/<uuid:bloque_id>/excel-demo/', views_acustica.archivo_demo),
    path('sesiones/<uuid:sesion_id>/importaciones/', views_acustica.importar),
    path('sesiones/<uuid:sesion_id>/ficha/', views_acustica.ficha),
    path('bloques/<uuid:bloque_id>/vinculo/', views_acustica.vincular),
    path('bloques/<uuid:bloque_id>/vinculos/', views_acustica.vinculos),
]

urlpatterns = rutas_participante + rutas_investigador
