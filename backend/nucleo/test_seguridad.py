"""Separación de permisos participante / investigador, CSRF y límites de peticiones."""
import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from rest_framework.test import APIClient

from .conftest import crear_sesion, ensayo_v2
from .test_regresion_sprint3 import FICHA, PERCEPCION, completar, nuevo_bloque

RUTAS_INVESTIGADOR_GET = ['/api/bloques/disponibles/', '/api/investigador/bloques/']


@pytest.mark.django_db
def test_participante_sin_token_o_con_token_ajeno_no_accede():
    a, sa = crear_sesion()
    b, sb = crear_sesion()
    bloque_a = nuevo_bloque(a, sa['id'])
    sin_token = APIClient()
    e = bloque_a['secuencia'][0]
    for cliente in (sin_token, b):
        assert cliente.get(f"/api/sesiones/{sa['id']}/estado/").status_code == 404
        assert cliente.post(f"/api/sesiones/{sa['id']}/bloques/", {}, format='json').status_code == 404
        assert cliente.post(f"/api/bloques/{bloque_a['bloque_id']}/ensayos/", ensayo_v2(e), format='json').status_code == 404
        assert cliente.post(f"/api/bloques/{bloque_a['bloque_id']}/cerrar/", {}, format='json').status_code == 404
        assert cliente.post(f"/api/bloques/{bloque_a['bloque_id']}/abandonar/", {'motivo': 'otro'}, format='json').status_code == 404
        assert cliente.get(f"/api/bloques/{bloque_a['bloque_id']}/resultado/").status_code == 404
        assert cliente.post(f"/api/bloques/{bloque_a['bloque_id']}/percepcion/", PERCEPCION, format='json').status_code == 404
    falso = APIClient(); falso.credentials(HTTP_X_SESION_TOKEN='x' * 43)
    assert falso.get(f"/api/sesiones/{sa['id']}/estado/").status_code == 404


@pytest.mark.django_db
def test_resultado_solo_despues_del_cuestionario():
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id']); completar(c, b)
    assert c.get(f"/api/bloques/{b['bloque_id']}/resultado/").status_code == 409
    c.post(f"/api/bloques/{b['bloque_id']}/percepcion/", PERCEPCION, format='json')
    r = c.get(f"/api/bloques/{b['bloque_id']}/resultado/")
    assert r.status_code == 200 and 'exactitud' in r.data['metricas']


@pytest.mark.django_db
def test_rutas_del_investigador_rechazan_anonimos_participantes_y_no_staff():
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id']); completar(c, b)
    rutas_get = RUTAS_INVESTIGADOR_GET + [f"/api/bloques/{b['bloque_id']}/metricas/",
                                          f"/api/bloques/{b['bloque_id']}/excel-demo/",
                                          f"/api/bloques/{b['bloque_id']}/vinculos/",
                                          f"/api/sesiones/{s['id']}/ficha/"]
    rutas_post = [(f"/api/sesiones/{s['id']}/ficha/", FICHA), (f"/api/bloques/{b['bloque_id']}/vinculo/", {'importacion_id': 1}),
                  (f"/api/sesiones/{s['id']}/importaciones/", {}),
                  (f"/api/investigador/bloques/{b['bloque_id']}/abandonar/", {'motivo': 'otro'})]
    no_staff = APIClient()
    no_staff.force_authenticate(get_user_model().objects.create_user('estudiante', password='clave-123456789'))
    for cliente in (APIClient(), c, no_staff):  # anónimo, participante con token válido, usuario sin is_staff
        for ruta in rutas_get:
            assert cliente.get(ruta).status_code in (401, 403), ruta
        for ruta, datos in rutas_post:
            assert cliente.post(ruta, datos, format='json').status_code in (401, 403), ruta


@pytest.mark.django_db
def test_login_del_investigador_exige_csrf_y_credenciales():
    get_user_model().objects.create_user('investigadora', password='clave-segura-2026', is_staff=True)
    c = Client(enforce_csrf_checks=True)
    assert c.get('/api/investigador/sesion/').json()['autenticado'] is False
    token = c.cookies['csrftoken'].value
    assert c.post('/api/investigador/login/', {'usuario': 'investigadora', 'clave': 'clave-segura-2026'},
                  content_type='application/json').status_code == 403  # sin cabecera CSRF
    assert c.post('/api/investigador/login/', {'usuario': 'investigadora', 'clave': 'otra'},
                  content_type='application/json', HTTP_X_CSRFTOKEN=token).status_code == 400
    r = c.post('/api/investigador/login/', {'usuario': 'investigadora', 'clave': 'clave-segura-2026'},
               content_type='application/json', HTTP_X_CSRFTOKEN=token)
    assert r.status_code == 200 and r.json()['autenticado']
    token = c.cookies['csrftoken'].value  # Django rota el token al iniciar sesión
    privado = c.get('/api/investigador/bloques/')
    assert privado.status_code == 200
    assert {'private', 'no-store'} <= {regla.strip() for regla in privado['Cache-Control'].split(',')}
    _, s = crear_sesion()
    assert c.post(f"/api/sesiones/{s['id']}/ficha/", FICHA, content_type='application/json').status_code == 403
    assert c.post(f"/api/sesiones/{s['id']}/ficha/", FICHA, content_type='application/json',
                  HTTP_X_CSRFTOKEN=token).status_code == 201
    assert c.post('/api/investigador/logout/', {}, content_type='application/json', HTTP_X_CSRFTOKEN=token).status_code == 200
    assert c.get('/api/investigador/bloques/').status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize('reenviado', [False, True])
def test_limite_de_intentos_de_login(reenviado):
    c = Client()
    codigos = []
    for intento in range(11):
        cabeceras = {'HTTP_X_FORWARDED_FOR': f'192.0.2.{intento + 1}'} if reenviado else {}
        respuesta = c.post('/api/investigador/login/', {'usuario': 'x', 'clave': 'y'},
                           content_type='application/json', **cabeceras)
        codigos.append(respuesta.status_code)
    assert codigos[-1] == 429 and 429 not in codigos[:10]


@pytest.mark.django_db
def test_consentimiento_demo_no_habilita_recoleccion_piloto(settings):
    from .models import Sesion

    settings.ENTORNO_RECOLECCION = 'piloto'
    settings.RECOLECCION_PILOTO_HABILITADA = True
    settings.CONSENTIMIENTO_PILOTO_VERSION = 'demo-tecnica-v1'
    cliente = APIClient()
    assert cliente.get('/api/consentimiento/').status_code == 503
    r = cliente.post('/api/sesiones/', {'zona_horaria': 'America/Guayaquil', 'consentimiento': True,
                                       'version_consentimiento': 'demo-tecnica-v1'}, format='json')
    assert r.status_code == 503
    assert not Sesion.objects.exists()


@pytest.mark.django_db
def test_sesion_no_guarda_datos_personales_ni_token_en_claro():
    _, s = crear_sesion()
    from .models import Sesion
    sesion = Sesion.objects.get(pk=s['id'])
    assert sesion.token_hash and s['token_sesion'] not in sesion.token_hash
    campos = {f.name for f in Sesion._meta.get_fields()} | {f.name for f in sesion.participante._meta.get_fields()}
    assert not campos & {'nombre', 'nombres', 'cedula', 'correo', 'email'}


@pytest.mark.django_db
def test_respuestas_json_declaran_utf8():
    r = APIClient().get('/api/versiones/')
    assert r['Content-Type'] == 'application/json; charset=utf-8'
