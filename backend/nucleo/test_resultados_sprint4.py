import csv
import io
from datetime import datetime, timedelta, timezone
from math import log10

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from .acustica import excel_demo, indicadores, indicadores_v2, leer_excel
from .configuracion_tarea import VERSIONES
from .exportacion import ESQUEMAS, celda_csv
from .metricas import calcular_metricas
from .models import (Bloque, Ensayo, FichaSala, ImportacionAcustica, MedicionAcustica, Participante,
                     Percepcion, Sesion, VinculoAcustico)

pytestmark = pytest.mark.django_db
RAIZ = '/api/investigador/'
PREVIO = datetime(2026, 11, 24, 13, 47, 36, 435152, tzinfo=timezone.utc)


@pytest.fixture
def muestra(investigador):
    part = Participante.objects.create(codigo='=DEMOÁ')
    s = Sesion.objects.create(participante=part, zona_horaria='America/Guayaquil')
    b = Bloque.objects.create(sesion=s, orden=1, version_tarea='piloto-v1', semilla=17,
                              configuracion=VERSIONES['piloto-v1'], secuencia=[], estado='finalizado',
                              fin_utc=PREVIO + timedelta(seconds=31.533038))
    ini, fin = PREVIO, b.fin_utc
    categorias = ([('acierto', n) for n in (300.1, 320.4, 330, 340.2, 350, 354, 354.8, 360.5, 370, 380, 390, 400)]
                  + [('falsa_alarma', n) for n in (4.2, 410, 410)] + [('rechazo_correcto', None)] * 5)
    for orden, (clase, latencia) in enumerate(categorias, 1):
        Ensayo.objects.create(bloque=b, orden=orden, tipo_estimulo='objetivo' if clase == 'acierto' else 'no_objetivo',
                              solicitado_ms=1, presentado_ms=2, latencia_ms=latencia, respondio=latencia is not None,
                              clasificacion=clase)
    b.metricas = calcular_metricas(b.ensayos.values('clasificacion', 'latencia_ms'))
    b.inicio_utc = ini
    b.save(update_fields=['inicio_utc', 'metricas'])
    FichaSala.objects.create(sesion=s, tipo_sala='aula', version=1, ocupacion=8)
    FichaSala.objects.create(sesion=s, tipo_sala='aula', version=2, ocupacion=10, fuente_sonora='Conversación')
    Percepcion.objects.create(sesion=s, molestia_ruido=3, concentracion_percibida=4, estado_animo=4,
                              momento='historico_sin_bloque')
    imp = ImportacionAcustica.objects.create(sesion=s, archivo='sintético.xlsx', sha256='a' * 64, zona_horaria='UTC',
                                             desfase_s=2, intervalo_s=1, sintetico=True)
    filas = leer_excel(excel_demo(ini, fin, desfase_s=2), 'UTC', 2, 1)
    MedicionAcustica.objects.bulk_create([MedicionAcustica(sesion=s, importacion=imp, fecha_utc=t, nivel_dba=n)
                                        for t, n in filas])
    v1 = VinculoAcustico.objects.create(bloque=b, importacion=imp, inicio_utc=ini, fin_utc=fin,
                                        indicadores=indicadores(filas, ini, fin, 1))
    ini2, fin2 = ini + timedelta(seconds=1), fin - timedelta(seconds=1)
    v2 = VinculoAcustico.objects.create(bloque=b, importacion=imp, inicio_utc=ini2, fin_utc=fin2,
                                        metodo_ventana='ventana-estimulos-v2', version_indicadores='indicadores-v2',
                                        indicadores=indicadores_v2(filas, ini2, fin2, 1))
    pendiente = Bloque.objects.create(sesion=s, orden=2, version_tarea='piloto-v2-demo', semilla=18,
                                     configuracion=VERSIONES['piloto-v2-demo'], secuencia=[])
    Ensayo.objects.create(bloque=pendiente, orden=1, tipo_estimulo='objetivo', solicitado_ms=1, respondio=False,
                          clasificacion='interrumpido', interrumpido=True, motivo_interrupcion='perdida_foco')
    return s, b, pendiente, v1, v2


def descarga(cliente, tipo, query=None):
    respuesta = cliente.get(f'{RAIZ}exportaciones/{tipo}.csv', query or {})
    assert respuesta.status_code == 200
    assert respuesta['Content-Type'] == 'text/csv; charset=utf-8'
    assert 'attachment' in respuesta['Content-Disposition']
    assert 'no-store' in respuesta['Cache-Control']
    datos = b''.join(respuesta.streaming_content)
    assert datos.startswith(b'\xef\xbb\xbf') and b'\r\n' in datos
    lector = csv.DictReader(io.StringIO(datos.decode('utf-8-sig')))
    return lector, list(lector)


def test_resultados_protegidos_para_anonimo_y_usuario_sin_rol(muestra):
    s, b, _, v1, _ = muestra
    cliente = APIClient()
    urls = [f'{RAIZ}sesiones/', f'{RAIZ}sesiones/{s.pk}/resultados/',
            f'{RAIZ}sesiones/{s.pk}/importaciones/', f'{RAIZ}bloques/{b.pk}/intervalos/{v1.metodo_ventana}/',
            *(f'{RAIZ}exportaciones/{k}.csv' for k in [*ESQUEMAS, 'diccionario']), f'{RAIZ}exportaciones/resultados.xlsx']
    assert all(cliente.get(url).status_code == 403 for url in urls)
    cliente.force_login(get_user_model().objects.create_user(username='sin_rol'))
    assert all(cliente.get(url).status_code == 403 for url in urls)


def test_panel_conserva_historico_y_presenta_contexto_y_bloque_pendiente(investigador, muestra):
    s, b, pendiente, _, _ = muestra
    resultado = investigador.get(f'{RAIZ}sesiones/{s.pk}/resultados/').json()
    h, p = resultado['bloques']
    assert [h['id'], p['id']] == [str(b.pk), str(pendiente.pk)]
    assert h['estado_calidad'] == 'historico'
    assert p['estado_calidad'] == 'incompleto'
    assert p['metricas']['exactitud'] is None and p['metricas']['n_interrumpidos'] == 1
    assert h['metricas']['n_anticipadas'] is None
    assert [h['metricas'][k] for k in ('exactitud', 'tasa_omision', 'tasa_falsas_alarmas', 'mediana_latencia_ms')] == [
        .85, 0, .375, 354.4]
    assert len(h['vinculos']) == 2 and not p['vinculos']
    assert h['ficha_vigente']['version'] == 2 and h['ficha_vigente']['ocupacion'] == 10
    assert h['percepcion'] is None and resultado['percepciones_historicas'][0]['molestia_ruido'] == 3
    assert 'token_hash' not in str(resultado) and 'registrado_por' not in str(resultado)


def test_filtros_y_separacion_sin_mezclar_entornos(investigador, muestra):
    s, b, _, _, _ = muestra
    persona = Participante.objects.create(codigo='PILOTO', entorno='piloto')
    piloto = Sesion.objects.create(participante=persona, entorno='piloto', zona_horaria='UTC')
    Bloque.objects.create(sesion=piloto, orden=1, version_tarea='piloto-v2-demo', semilla=1, configuracion={}, secuencia=[])
    assert investigador.get(f'{RAIZ}sesiones/', {'buscar': str(s.pk)}).json()['sesiones'][0]['n_bloques'] == 2
    assert investigador.get(f'{RAIZ}sesiones/', {'buscar': 'ausente'}).json()['sesiones'] == []
    assert investigador.get(f'{RAIZ}sesiones/{piloto.pk}/resultados/').status_code == 404
    assert investigador.get(f'{RAIZ}sesiones/{s.pk}/resultados/', {'entorno': 'piloto'}).status_code == 404
    assert investigador.get(f'{RAIZ}sesiones/{s.pk}/resultados/', {'sesion': piloto.pk}).status_code == 400
    assert investigador.get(f'{RAIZ}sesiones/{s.pk}/resultados/', {'version': 'piloto-v1'}).json()['bloques'][0]['id'] == str(b.pk)
    assert investigador.get(f'{RAIZ}exportaciones/bloques.csv?entorno=demo&entorno=piloto').status_code == 400
    assert investigador.get(f'{RAIZ}exportaciones/bloques.csv', {'entorno': 'todos'}).status_code == 400
    assert {r['entorno'] for r in descarga(investigador, 'bloques')[1]} == {'demo'}
    assert {r['entorno'] for r in descarga(investigador, 'bloques', {'entorno': 'piloto'})[1]} == {'piloto'}


def test_csv_de_bloques_con_un_metodo_y_ensayos_sin_redondeo(investigador, muestra):
    s, b, _, v1, v2 = muestra
    consulta = {'sesion': s.pk, 'bloque': b.pk, 'version': 'piloto-v1'}
    lector, filas = descarga(investigador, 'bloques', consulta)
    assert lector.fieldnames == list(ESQUEMAS['bloques'])
    assert len(filas) == 1
    fila, = filas
    assert fila['codigo_participante'] == "'=DEMOÁ"
    assert fila['n_vinculos'] == '2' and fila['metodo_ventana'] == v2.metodo_ventana
    assert fila['percepcion_id'] == '' and fila['n_anticipadas'] == ''
    _, historicas = descarga(investigador, 'bloques', {**consulta, 'metodo': v1.metodo_ventana})
    assert historicas[0]['laeq_dba'] == '60.306'
    assert historicas[0]['tasa_omision'] == '0.0'
    assert historicas[0]['ficha_vigente_version'] == '2'
    assert historicas[0]['vinculo_inicio_utc'] == '2026-11-24T13:47:36.435152Z'
    assert historicas[0]['inicio_utc'] == b.inicio_utc.isoformat().replace('+00:00', 'Z')
    _, ensayos = descarga(investigador, 'ensayos', consulta)
    assert len(ensayos) == Ensayo.objects.filter(bloque=b).count() == 20
    assert ensayos[12]['latencia_ms'] == '4.2' and ensayos[12]['clasificacion'] == 'falsa_alarma'
    assert ensayos[12]['anticipada'] == ensayos[12]['pintado_ms'] == ''


def test_csv_de_intervalos_reproduce_postgresql_y_ambos_metodos(investigador, muestra):
    s, b, _, v1, v2 = muestra
    _, resumenes = descarga(investigador, 'vinculos', {'sesion': s.pk})
    assert {f['metodo_ventana'] for f in resumenes} == {v1.metodo_ventana, v2.metodo_ventana}
    for v in (v1, v2):
        _, filas = descarga(investigador, 'intervalos', {'sesion': s.pk, 'metodo': v.metodo_ventana})
        json_filas = investigador.get(f'{RAIZ}bloques/{b.pk}/intervalos/{v.metodo_ventana}/').json()
        assert len(filas) == len(json_filas) == v.indicadores['n_intervalos']
        assert [int(f['medicion_id']) for f in filas] == [f['medicion_id'] for f in json_filas]
        cobertura = sum(float(f['solapamiento_s']) for f in filas)
        assert round(cobertura, 6) == v.indicadores['cobertura_s']
        energetica = sum(float(f['solapamiento_s']) * 10 ** (float(f['nivel_dba']) / 10) for f in filas) / cobertura
        assert round(10 * log10(energetica), 3) == v.indicadores['laeq_dba']
        f = filas[0]
        muestra_db = MedicionAcustica.objects.get(pk=f['medicion_id'])
        assert float(f['nivel_dba']) == muestra_db.nivel_dba
        assert datetime.fromisoformat(f['fecha_original_reconstruida']) + timedelta(seconds=2) == muestra_db.fecha_utc
        assert f['sintetico'] == 'true' and f['importacion_sha256'] == v.importacion.sha256


def test_diccionario_cubre_todas_las_columnas(investigador):
    _, filas = descarga(investigador, 'diccionario')
    for tipo, columnas in ESQUEMAS.items():
        assert [r['columna'] for r in filas if r['archivo'] == tipo] == list(columnas)
    assert all(r['nulo'] and r['regla'] for r in filas)


@pytest.mark.parametrize('texto', ['=1+1', '  +1', '\t=1', '\ufeff@Suma', '\r34', '-1', '＝SUMA'])
def test_proteccion_formula_exportada(texto):
    assert celda_csv(texto) == "'" + texto


def test_numeros_firmados_y_nulos_no_se_convierten_en_texto_o_cero():
    assert celda_csv(-2.0) == -2.0
    assert celda_csv(None) == ''
    assert celda_csv('Aula, conversación "de prueba"') == 'Aula, conversación "de prueba"'


@pytest.mark.django_db(transaction=True)
def test_xlsx_equivale_a_csv_y_api_con_filtros(investigador, muestra):
    from decimal import Decimal
    from zipfile import ZipFile

    from openpyxl import load_workbook

    sesion, bloque, _, vinculo, _ = muestra
    filtros = {'sesion': sesion.pk, 'bloque': bloque.pk, 'metodo': vinculo.metodo_ventana}
    respuesta = investigador.get(f'{RAIZ}exportaciones/resultados.xlsx', filtros)
    assert respuesta.status_code == 200
    assert respuesta['Content-Type'] == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    assert respuesta['Content-Disposition'] == 'attachment; filename="resultados-demo.xlsx"'
    assert 'no-store' in respuesta['Cache-Control']
    archivo = b''.join(respuesta.streaming_content)
    with ZipFile(io.BytesIO(archivo)) as zip_xlsx:
        assert not any('vba' in nombre.lower() or nombre.startswith('xl/externalLinks/') for nombre in zip_xlsx.namelist())
    libro = load_workbook(io.BytesIO(archivo))
    correspondencia = {'bloques': 'Bloques', 'ensayos': 'Ensayos', 'intervalos': 'Intervalos acústicos',
                       'vinculos': 'Vinculaciones', 'diccionario': 'Diccionario'}
    assert libro.sheetnames == [*correspondencia.values(), 'Metadatos']
    for tipo, hoja in correspondencia.items():
        lector, csv_original = descarga(investigador, tipo, filtros)
        datos = list(libro[hoja].values)
        assert list(datos[0]) == lector.fieldnames
        assert len(datos) - 1 == len(csv_original)
        assert libro[hoja].freeze_panes == 'A2' and libro[hoja].auto_filter.ref == libro[hoja].dimensions
        assert all(c.data_type != 'f' for fila in libro[hoja].iter_rows() for c in fila)
        for valores, fila_csv in zip(datos[1:], csv_original, strict=True):
            for columna, xlsx in zip(datos[0], valores, strict=True):
                original = fila_csv[columna]
                if xlsx is None:
                    assert original == ''
                elif isinstance(xlsx, bool):
                    assert str(xlsx).lower() == original
                elif isinstance(xlsx, (int, float)):
                    assert Decimal(str(xlsx)) == Decimal(original)
                else:
                    assert original in (xlsx, "'" + xlsx)
    datos = dict(zip(next(libro['Bloques'].values), list(libro['Bloques'].values)[1], strict=True))
    api = investigador.get(f'/api/bloques/{bloque.pk}/metricas/').json()
    assert datos['codigo_participante'] == '=DEMOÁ'
    assert datos['bloque_id'] == str(bloque.pk) and isinstance(datos['importacion_id'], str)
    assert datos['inicio_utc'] == '2026-11-24T13:47:36.435152Z'
    assert datos['percepcion_id'] is None and datos['laeq_dba'] == 60.306
    assert Decimal(str(datos['mediana_latencia_ms'])) == Decimal(str(api['metricas']['mediana_latencia_ms']))
    meta = dict(list(libro['Metadatos'].values)[1:])
    assert meta['Entorno'] == 'demo' and meta['Método acústico'] == vinculo.metodo_ventana


@pytest.mark.django_db(transaction=True)
def test_xlsx_sin_datos_y_con_entorno_independiente(investigador, muestra):
    from openpyxl import load_workbook

    url = f'{RAIZ}exportaciones/resultados.xlsx'
    assert investigador.get(url, {'entorno': 'todos'}).status_code == 400
    assert investigador.get(f'{url}?entorno=demo&entorno=piloto').status_code == 400
    respuesta = investigador.get(url, {'entorno': 'piloto'})
    assert respuesta.status_code == 200
    assert 'resultados-piloto.xlsx' in respuesta['Content-Disposition']
    libro = load_workbook(io.BytesIO(b''.join(respuesta.streaming_content)))
    assert all(hoja.max_row == 1 for hoja in libro.worksheets[:4])
