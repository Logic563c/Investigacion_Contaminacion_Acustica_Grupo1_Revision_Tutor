"""Pruebas de regresión de los hallazgos B1–B18 del diagnóstico del 1/12/2026.

Cada prueba reproduce el error descrito en el diagnóstico y comprueba la corrección. El identificador del hallazgo
aparece en el nombre de la prueba.
"""
import zipfile
from datetime import date, datetime, time, timedelta, timezone
from io import BytesIO, StringIO

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.utils import timezone as djtz
from openpyxl import Workbook
from rest_framework.test import APIClient

from .acustica import excel_demo, indicadores_v2, leer_excel
from .conftest import crear_sesion, ensayo_v2
from .metricas import calcular_metricas, clasificar
from .models import Bloque, Ensayo, ImportacionAcustica, Participante, Percepcion, Sesion

T = datetime(2026, 12, 1, 13, tzinfo=timezone.utc)
PERCEPCION = {'version_escala': 'piloto-likert-v1', 'molestia_ruido': 2, 'concentracion_percibida': 3, 'estado_animo': 4}
FICHA = {'tipo_sala': 'aula', 'ocupacion': 12, 'fuente_sonora': 'tráfico', 'puertas_abiertas': False,
         'ventanas_abiertas': True, 'temperatura_c': 21.5, 'iluminacion_lux': None}


def nuevo_bloque(c, sesion_id, **extra):
    r = c.post(f'/api/sesiones/{sesion_id}/bloques/', extra, format='json')
    assert r.status_code == 201, r.data
    return r.data


def completar(c, b, cambios=lambda e: {}):
    for e in b['secuencia']:
        r = c.post(f"/api/bloques/{b['bloque_id']}/ensayos/", ensayo_v2(e, **cambios(e)), format='json')
        assert r.status_code == 201, r.data
    r = c.post(f"/api/bloques/{b['bloque_id']}/cerrar/", {}, format='json')
    assert r.status_code == 200, r.data
    return r.data


def interrumpido():
    return {'interrumpido': True, 'motivo_interrupcion': 'perdida_foco', 'respondio': False, 'latencia_ms': None,
            'respuesta_ms': None, 'presentado_ms': None, 'pintado_ms': None, 'instante_presentacion_utc': None}


# ------------------------------------------------------------------ B1: bloques trabados, abandono, idempotencia

@pytest.mark.django_db
def test_B1_respuesta_fuera_de_ventana_ya_no_traba_el_bloque():
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id'])
    objetivo = next(e for e in b['secuencia'] if e['tipo_estimulo'] == 'objetivo')
    r = c.post(f"/api/bloques/{b['bloque_id']}/ensayos/", ensayo_v2(objetivo, latencia_ms=900.5), format='json')
    assert r.status_code == 201 and r.data['clasificacion'] == 'fuera_de_ventana'
    assert Ensayo.objects.get(bloque_id=b['bloque_id'], orden=objetivo['orden']).latencia_ms == 900.5  # sin recortar


@pytest.mark.django_db
def test_B1_abandono_controlado_libera_la_sesion_y_es_idempotente():
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id'])
    assert c.post(f"/api/sesiones/{s['id']}/bloques/", {}, format='json').status_code == 409
    r = c.post(f"/api/bloques/{b['bloque_id']}/abandonar/", {'motivo': 'recarga_pagina'}, format='json')
    assert r.status_code == 200 and r.data['estado'] == 'abandonado' and r.data['abandono_utc']
    assert c.post(f"/api/bloques/{b['bloque_id']}/abandonar/", {'motivo': 'recarga_pagina'}, format='json').data['ya_abandonado']
    bloque = Bloque.objects.get(pk=b['bloque_id'])
    assert bloque.motivo_abandono == 'recarga_pagina' and bloque.abandono_utc is not None
    assert c.post(f"/api/bloques/{b['bloque_id']}/cerrar/", {}, format='json').status_code == 409
    assert nuevo_bloque(c, s['id'])['orden'] == 2  # la sesión ya no queda bloqueada


@pytest.mark.django_db
def test_B1_no_se_abandona_un_bloque_terminado():
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id']); completar(c, b)
    assert c.post(f"/api/bloques/{b['bloque_id']}/abandonar/", {'motivo': 'otro'}, format='json').status_code == 409


@pytest.mark.django_db
def test_B1_reintentos_idempotentes_de_ensayo_y_de_cierre():
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id'])
    e = b['secuencia'][0]
    url = f"/api/bloques/{b['bloque_id']}/ensayos/"
    assert c.post(url, ensayo_v2(e), format='json').status_code == 201
    r = c.post(url, ensayo_v2(e), format='json')
    assert r.status_code == 200 and r.data['duplicado'] is True
    assert c.post(url, ensayo_v2(e, solicitado_ms=1.0, presentado_ms=2.0, pintado_ms=3.0), format='json').status_code == 409
    assert Ensayo.objects.filter(bloque_id=b['bloque_id']).count() == 1
    for x in b['secuencia'][1:]:
        assert c.post(url, ensayo_v2(x), format='json').status_code == 201
    assert c.post(f"/api/bloques/{b['bloque_id']}/cerrar/", {}, format='json').data['ya_cerrado'] is False
    assert c.post(f"/api/bloques/{b['bloque_id']}/cerrar/", {}, format='json').data['ya_cerrado'] is True
    assert c.post(url, ensayo_v2(b['secuencia'][-1]), format='json').status_code == 200  # reintento tras cierre


@pytest.mark.django_db
def test_B1_investigador_abandona_bloque_huerfano_historico(investigador):
    p = Participante.objects.create(codigo='HUERFANO')
    s = Sesion.objects.create(participante=p, zona_horaria='UTC')
    b = Bloque.objects.create(sesion=s, orden=1, version_tarea='piloto-v1', semilla=1, configuracion={}, secuencia=[])
    r = investigador.post(f'/api/investigador/bloques/{b.pk}/abandonar/', {'motivo': 'decision_investigador',
                          'detalle': 'Sesión del Hito 2 sin token'}, format='json')
    assert r.status_code == 200
    assert Bloque.objects.get(pk=b.pk).estado == 'abandonado'


# ------------------------------------------------------------------ Recuperación de sesión (F4 en el servidor)

@pytest.mark.django_db
def test_recuperacion_indica_la_etapa_correcta():
    c, s = crear_sesion()
    etapa = lambda: c.get(f"/api/sesiones/{s['id']}/estado/").data['etapa']
    assert etapa() == 'tarea'
    b = nuevo_bloque(c, s['id'])
    assert etapa() == 'bloque_incompleto'
    c.post(f"/api/bloques/{b['bloque_id']}/abandonar/", {'motivo': 'recarga_pagina'}, format='json')
    assert etapa() == 'tarea'
    b = nuevo_bloque(c, s['id'])
    for e in b['secuencia']:
        c.post(f"/api/bloques/{b['bloque_id']}/ensayos/", ensayo_v2(e), format='json')
    assert etapa() == 'cierre_pendiente'
    c.post(f"/api/bloques/{b['bloque_id']}/cerrar/", {}, format='json')
    assert etapa() == 'cuestionario'
    c.post(f"/api/bloques/{b['bloque_id']}/percepcion/", PERCEPCION, format='json')
    assert etapa() == 'cierre'


# ------------------------------------------------------------------ B2: respuestas anticipadas

def test_B2_clasificacion_anticipada_y_regla_historica_intacta():
    from .configuracion_tarea import VERSIONES
    v2 = VERSIONES['piloto-v2-demo']
    assert clasificar('no_objetivo', True, False, 4.2, v2) == 'anticipada'
    assert clasificar('objetivo', True, False, 0.0, v2) == 'anticipada'
    assert clasificar('objetivo', True, False, 100.0, v2) == 'acierto'
    assert clasificar('no_objetivo', True, False, 4.2) == 'falsa_alarma'  # piloto-v1 sin cambios


@pytest.mark.django_db
def test_B2_anticipadas_se_registran_y_excluyen_de_metricas():
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id'])
    objetivos = [e['orden'] for e in b['secuencia'] if e['tipo_estimulo'] == 'objetivo']
    completar(c, b, lambda e: {'latencia_ms': 4.2} if e['orden'] == objetivos[0] else {})
    c.post(f"/api/bloques/{b['bloque_id']}/percepcion/", PERCEPCION, format='json')
    m = c.get(f"/api/bloques/{b['bloque_id']}/resultado/").data['metricas']
    assert m['n_anticipadas'] == 1 and m['n_ensayos_validos'] == 19 and m['n_aciertos'] == 11
    assert m['mediana_latencia_ms'] == 300.0  # la anticipada no entra en la mediana
    assert Ensayo.objects.get(bloque_id=b['bloque_id'], orden=objetivos[0]).latencia_ms == 4.2


# ------------------------------------------------------------------ B3 y B5: calidad separada del estado

@pytest.mark.django_db
def test_B3_B5_bloque_con_un_valido_queda_finalizado_pero_no_valido():
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id'])
    completar(c, b, lambda e: {} if e['orden'] == 1 else interrumpido())
    bloque = Bloque.objects.get(pk=b['bloque_id'])
    assert bloque.estado == 'finalizado'
    assert bloque.bloque_valido is False and bloque.calidad['evaluada'] and bloque.calidad['motivos']
    assert bloque.metricas['n_interrumpidos'] == 19 and bloque.metricas['n_ensayos_validos'] == 1


@pytest.mark.django_db
def test_B3_bloque_completo_es_valido():
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id']); completar(c, b)
    bloque = Bloque.objects.get(pk=b['bloque_id'])
    assert bloque.bloque_valido is True and bloque.calidad['provisional'] is True


# ------------------------------------------------------------------ B4: participante seudonimizado reutilizable

@pytest.mark.django_db
def test_B4_mismo_codigo_en_varias_sesiones():
    _, s1 = crear_sesion()
    _, s2 = crear_sesion(codigo_participante=s1['codigo_participante'])
    assert s2['codigo_participante'] == s1['codigo_participante'] and s2['participante_nuevo'] is False
    assert Sesion.objects.filter(participante_id=s1['codigo_participante']).count() == 2
    r = APIClient().post('/api/sesiones/', {'zona_horaria': 'UTC', 'consentimiento': True,
                         'version_consentimiento': 'demo-tecnica-v1', 'codigo_participante': 'ABCDEF123456'}, format='json')
    assert r.status_code == 404
    r = APIClient().post('/api/sesiones/', {'zona_horaria': 'UTC', 'consentimiento': True,
                         'version_consentimiento': 'demo-tecnica-v1', 'codigo_participante': 'x; DROP'}, format='json')
    assert r.status_code == 400


# ------------------------------------------------------------------ B6: delimitación por estímulos

@pytest.mark.django_db
def test_B6_limites_por_estimulos_con_desfase_del_reloj_cliente():
    c, s = crear_sesion()
    # Reloj del cliente 10 s atrasado respecto del servidor.
    b = nuevo_bloque(c, s['id'], reloj_cliente_utc=(djtz.now() - timedelta(seconds=10)).isoformat())
    bloque = Bloque.objects.get(pk=b['bloque_id'])
    assert bloque.desfase_reloj_cliente_ms == pytest.approx(10_000, abs=2_000)
    completar(c, b, lambda e: {'instante_presentacion_utc': (T + timedelta(seconds=e['orden'])).isoformat()})
    bloque.refresh_from_db()
    desfase = timedelta(milliseconds=bloque.desfase_reloj_cliente_ms)
    assert bloque.primer_estimulo_utc == T + timedelta(seconds=1) + desfase + timedelta(milliseconds=16)
    assert bloque.fin_ensayos_utc == T + timedelta(seconds=20) + desfase + timedelta(milliseconds=16 + 900)


# ------------------------------------------------------------------ B7, B9: resolución y cobertura

def test_B7_intervalo_largo_en_bloque_corto_se_rechaza():
    with pytest.raises(ValueError, match='Resolución insuficiente'):
        indicadores_v2([(T, 70.0)], T + timedelta(seconds=10), T + timedelta(seconds=41), 60)


def test_B9_cobertura_configurable_y_reportada():
    filas = [(T + timedelta(seconds=i), 60.0) for i in range(31) if i != 15]
    with pytest.raises(ValueError, match='Cobertura insuficiente'):
        indicadores_v2(filas, T, T + timedelta(seconds=31), 1)
    r = indicadores_v2(filas, T, T + timedelta(seconds=31), 1, cobertura_minima=0.95)
    assert r['cobertura_proporcion'] == pytest.approx(30 / 31) and r['laeq_dba'] == 60.0
    assert r['instrumental'] is False and 'proxy' in r['etiquetas']['lamax_dba']


# ------------------------------------------------------------------ B8: formatos de Excel

def _xlsx(filas):
    w = Workbook(); s = w.active; s.append(['fecha', 'hora', 'nivel_dba', 'unidad'])
    for f in filas:
        s.append(f)
    b = BytesIO(); w.save(b); return b.getvalue()


def test_B8_celdas_nativas_de_fecha_y_hora_se_aceptan():
    esperado = [(T, 60.0)]
    assert leer_excel(_xlsx([(date(2026, 12, 1), time(8, 0, 0), 60.0, 'dB(A)')]), 'America/Guayaquil', 0, 1) == esperado
    assert leer_excel(_xlsx([(date(2026, 12, 1), datetime(2026, 12, 1, 8, 0), 60.0, 'dB(A)')]), 'America/Guayaquil', 0, 1) == esperado


@pytest.mark.parametrize('fila,columna', [
    (('2026-12-01', '08:00:00', '60,5', 'dB(A)'), 'nivel_dba'),
    (('2026-12-01', '08:00:00', 60, 'dBA'), 'unidad'),
    (('01/12/2026', '08:00:00', 60, 'dB(A)'), 'fecha'),
    ((date(2026, 12, 1), datetime(2026, 12, 2, 8, 0), 60, 'dB(A)'), 'hora'),
])
def test_B8_contrato_provisional_indica_la_columna(fila, columna):
    with pytest.raises(ValueError, match=f'columna «{columna}»'):
        leer_excel(_xlsx([fila]), 'UTC', 0, 1)


# ------------------------------------------------------------------ B10, B11, B18: importación

def _sesion_con_bloque_cerrado():
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id'], reloj_cliente_utc=djtz.now().isoformat()); completar(c, b)
    return c, s, b


def _importar(cliente, sesion_id, contenido, **extra):
    datos = {'archivo': SimpleUploadedFile('SINTETICO.xlsx', contenido), 'zona_horaria': 'UTC', 'desfase_s': 2,
             'intervalo_s': 1, 'sintetico': True, 'metodo_desfase': 'simulado', **extra}
    return cliente.post(f'/api/sesiones/{sesion_id}/importaciones/', datos, format='multipart')


@pytest.mark.django_db
def test_B10_metadatos_instrumentales_y_bloqueo_de_datos_reales(investigador):
    _, s, b = _sesion_con_bloque_cerrado()
    contenido = investigador.get(f"/api/bloques/{b['bloque_id']}/excel-demo/").content
    r = _importar(investigador, s['id'], contenido, sintetico=False)
    assert r.status_code == 403
    r = _importar(investigador, s['id'], contenido, metodo_desfase='')
    assert r.status_code == 400  # el método del desfase es obligatorio
    r = _importar(investigador, s['id'], contenido, posicion='Centro del aula', altura_m=1.2, ponderacion_temporal='S',
                  verificacion_realizada=False, verificacion_detalle='Sin calibrador (demo)')
    assert r.status_code == 201, r.data
    imp = ImportacionAcustica.objects.get(pk=r.data['importacion_id'])
    assert (imp.posicion, imp.altura_m, imp.ponderacion_temporal, imp.verificacion_realizada) == ('Centro del aula', 1.2, 'S', False)
    assert imp.sintetico and imp.entorno == 'demo' and imp.contrato_importacion == 'provisional-v1' and imp.clase_iec == ''


@pytest.mark.django_db
def test_B11_importacion_duplicada_devuelve_409(investigador):
    _, s, b = _sesion_con_bloque_cerrado()
    contenido = investigador.get(f"/api/bloques/{b['bloque_id']}/excel-demo/").content
    primera = _importar(investigador, s['id'], contenido)
    segunda = _importar(investigador, s['id'], contenido)
    assert primera.status_code == 201 and segunda.status_code == 409
    assert segunda.data['importacion_id'] == primera.data['importacion_id']
    assert ImportacionAcustica.objects.filter(sesion_id=s['id']).count() == 1


@pytest.mark.django_db
def test_B18_archivos_invalidos_o_peligrosos(investigador):
    _, s, _ = _sesion_con_bloque_cerrado()
    assert _importar(investigador, s['id'], b'no es un zip').status_code == 400
    bomba = BytesIO()
    with zipfile.ZipFile(bomba, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<x/>')
        z.writestr('xl/relleno.xml', '0' * 30_000_000)
    r = _importar(investigador, s['id'], bomba.getvalue())
    assert r.status_code == 400 and 'descomprimido' in r.data['detalle']
    assert _importar(investigador, s['id'], b'PK' + b'0' * 2_100_000).status_code == 400


# ------------------------------------------------------------------ B5, B6, B7: vinculación v2 y v1

@pytest.mark.django_db
def test_vinculacion_v2_en_bloque_con_interrupciones_y_v1_conservado(investigador):
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id'], reloj_cliente_utc=djtz.now().isoformat())
    completar(c, b, lambda e: interrumpido() if e['orden'] == 3 else {
        'instante_presentacion_utc': (djtz.now() + timedelta(milliseconds=1500 * e['orden'])).isoformat()})
    contenido = excel_demo(djtz.now() - timedelta(minutes=2), djtz.now() + timedelta(minutes=2), desfase_s=0)
    imp = _importar(investigador, s['id'], contenido, desfase_s=0).data['importacion_id']
    investigador.post(f"/api/sesiones/{s['id']}/ficha/", FICHA, format='json')
    r = investigador.post(f"/api/bloques/{b['bloque_id']}/vinculo/", {'importacion_id': imp,
                          'metodo_ventana': 'ventana-estimulos-v2'}, format='json')
    assert r.status_code == 201, r.data
    assert r.data['indicadores']['instrumental'] is False and r.data['indicadores']['n_intervalos'] >= 10
    r1 = investigador.post(f"/api/bloques/{b['bloque_id']}/vinculo/", {'importacion_id': imp,
                           'metodo_ventana': 'ventana-servidor-v1'}, format='json')
    assert r1.status_code == 201  # ambos métodos conviven para el mismo bloque
    assert len(investigador.get(f"/api/bloques/{b['bloque_id']}/vinculos/").data) == 2


@pytest.mark.django_db
def test_vinculacion_v2_rechaza_bloque_historico_sin_delimitacion(investigador):
    p = Participante.objects.create(codigo='HIST')
    s = Sesion.objects.create(participante=p, zona_horaria='UTC')
    b = Bloque.objects.create(sesion=s, orden=1, version_tarea='piloto-v1', semilla=1, configuracion={}, secuencia=[],
                              estado='finalizado', fin_utc=djtz.now() + timedelta(seconds=30))
    contenido = excel_demo(b.inicio_utc, b.fin_utc)
    imp = _importar(investigador, s.pk, contenido, desfase_s=0).data['importacion_id']
    investigador.post(f'/api/sesiones/{s.pk}/ficha/', FICHA, format='json')
    r = investigador.post(f'/api/bloques/{b.pk}/vinculo/', {'importacion_id': imp, 'metodo_ventana': 'ventana-estimulos-v2'},
                          format='json')
    assert r.status_code == 400 and 'ventana-servidor-v1' in r.data['detalle']


# ------------------------------------------------------------------ B12: ficha versionada y percepción por bloque

@pytest.mark.django_db
def test_B12_ficha_versionada_sin_sobrescritura(investigador):
    _, s, _ = _sesion_con_bloque_cerrado()
    url = f"/api/sesiones/{s['id']}/ficha/"
    assert investigador.post(url, FICHA, format='json').data['ficha']['version'] == 1
    assert investigador.post(url, {**FICHA, 'ventanas_abiertas': False}, format='json').data['ficha']['version'] == 2
    h = investigador.get(url).data
    assert [f['version'] for f in h['historial']] == [1, 2] and h['vigente']['ventanas_abiertas'] is False
    assert h['historial'][0]['ventanas_abiertas'] is True and h['historial'][0]['registrado_utc']
    assert investigador.put(url, FICHA, format='json').status_code == 405


@pytest.mark.django_db
def test_B12_percepcion_por_bloque_inmutable_y_con_sello_temporal():
    c, s = crear_sesion()
    b = nuevo_bloque(c, s['id'])
    url = f"/api/bloques/{b['bloque_id']}/percepcion/"
    assert c.post(url, PERCEPCION, format='json').status_code == 409  # antes de terminar el bloque
    completar(c, b)
    assert c.post(url, PERCEPCION, format='json').status_code == 201
    assert c.post(url, PERCEPCION, format='json').data['duplicado'] is True
    assert c.post(url, {**PERCEPCION, 'concentracion_percibida': 5}, format='json').status_code == 409
    p = Percepcion.objects.get(bloque_id=b['bloque_id'])
    assert p.concentracion_percibida == 3 and p.respondido_utc is not None and p.momento == 'post_bloque'


# ------------------------------------------------------------------ B13, B14: zona horaria y consentimiento

@pytest.mark.django_db
def test_B13_zona_horaria_invalida_se_rechaza():
    r = APIClient().post('/api/sesiones/', {'zona_horaria': 'Marte/Olympus', 'consentimiento': True,
                         'version_consentimiento': 'demo-tecnica-v1'}, format='json')
    assert r.status_code == 400


@pytest.mark.django_db
def test_B14_consentimiento_versionado_con_sello_temporal():
    _, s = crear_sesion()
    sesion = Sesion.objects.get(pk=s['id'])
    assert sesion.version_consentimiento == 'demo-tecnica-v1' and sesion.consentimiento_utc is not None
    assert sesion.entorno == 'demo'
    r = APIClient().post('/api/sesiones/', {'zona_horaria': 'UTC', 'consentimiento': True,
                         'version_consentimiento': 'otra-version'}, format='json')
    assert r.status_code == 400


@pytest.mark.django_db
@override_settings(ENTORNO_RECOLECCION='piloto', RECOLECCION_PILOTO_HABILITADA=False, CONSENTIMIENTO_PILOTO_VERSION='')
def test_B14_piloto_bloqueado_sin_consentimiento_aprobado():
    assert APIClient().get('/api/consentimiento/').status_code == 503
    r = APIClient().post('/api/sesiones/', {'zona_horaria': 'UTC', 'consentimiento': True,
                         'version_consentimiento': 'demo-tecnica-v1'}, format='json')
    assert r.status_code == 503  # el consentimiento de demostración no autoriza el piloto


# ------------------------------------------------------------------ B15: restricciones en PostgreSQL

@pytest.mark.django_db
def test_B15_restricciones_de_integridad_en_la_base():
    p = Participante.objects.create(codigo='RESTR')
    s = Sesion.objects.create(participante=p, zona_horaria='UTC')
    b = Bloque.objects.create(sesion=s, orden=1, version_tarea='piloto-v1', semilla=1, configuracion={}, secuencia=[])
    casos = [
        lambda: Percepcion.objects.create(sesion=s, molestia_ruido=7, concentracion_percibida=3, estado_animo=3),
        lambda: Ensayo.objects.create(bloque=b, orden=1, tipo_estimulo='objetivo', solicitado_ms=1, respondio=True,
                                      latencia_ms=-1, clasificacion='acierto'),
        lambda: Ensayo.objects.create(bloque=b, orden=2, tipo_estimulo='objetivo', solicitado_ms=1, respondio=True,
                                      latencia_ms=10, clasificacion='inventada'),
        lambda: Bloque.objects.filter(pk=b.pk).update(estado='abandonado'),  # abandono sin fecha
        lambda: Participante.objects.create(codigo='ENT', entorno='produccion'),
    ]
    for caso in casos:
        with pytest.raises(IntegrityError), transaction.atomic():
            caso()


# ------------------------------------------------------------------ B16, B17

@pytest.mark.django_db
def test_B16_modelos_y_migraciones_alineados():
    salida = StringIO()
    call_command('makemigrations', '--check', '--dry-run', stdout=salida)
    assert 'No changes detected' in salida.getvalue()


@pytest.mark.django_db
def test_B17_salud_informa_la_version_configurada():
    r = APIClient().get('/api/health/')
    assert r.data['version'] == settings.VERSION_PROTOTIPO and r.data['entorno'] == 'demo'


# ------------------------------------------------------------------ Conservación de la regla histórica piloto-v1

def test_metricas_piloto_v1_sin_cambios():
    """Mismas claves y valores que el código del Hito 3 para el bloque finalizado (12/5/3)."""
    ensayos = ([{'clasificacion': 'acierto', 'latencia_ms': x} for x in
                [300.1, 320.4, 330.0, 340.2, 350.0, 354.0, 354.8, 360.5, 370.0, 380.0, 390.0, 400.0]]
               + [{'clasificacion': 'falsa_alarma', 'latencia_ms': x} for x in (4.2, 410.0, 410.0)]
               + [{'clasificacion': 'rechazo_correcto', 'latencia_ms': None}] * 5)
    m = calcular_metricas(ensayos)
    assert set(m) == {'n_ensayos_recibidos', 'n_ensayos_validos', 'n_interrumpidos', 'n_objetivos_validos',
                      'n_no_objetivos_validos', 'n_aciertos', 'n_omisiones', 'n_falsas_alarmas', 'n_rechazos_correctos',
                      'exactitud', 'tasa_omision', 'tasa_falsas_alarmas', 'mediana_latencia_ms', 'unidad_latencia',
                      'regla_exclusion'}
    assert (m['exactitud'], m['tasa_omision'], m['tasa_falsas_alarmas'], m['mediana_latencia_ms']) == (0.85, 0.0, 0.375, 354.4)


def test_hito3_se_reproduce_con_el_metodo_v1():
    from .acustica import indicadores
    ini = datetime(2026, 11, 24, 13, 47, 36, 435152, tzinfo=timezone.utc)
    fin = datetime(2026, 11, 24, 13, 48, 7, 968190, tzinfo=timezone.utc)
    r = indicadores(leer_excel(excel_demo(ini, fin, desfase_s=2), 'UTC', 2, 1), ini, fin, 1)
    assert (r['laeq_dba'], r['lamax_dba'], r['la90_dba'], r['cobertura_s'], r['duracion_s'], r['n_intervalos']) == \
           (60.306, 65.0, 50.0, 31.533038, 31.533038, 32)
