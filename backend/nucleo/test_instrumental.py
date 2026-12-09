from datetime import datetime, timedelta
from hashlib import sha256
import csv
from io import StringIO
import json

from django.core.files.uploadedfile import SimpleUploadedFile
import pytest
from rest_framework.test import APIClient

from .models import ImportacionAcustica, MedicionAcustica, NivelInstrumental, Sesion, TomaInstrumental


RAIZ = '/api/investigador/instrumentacion/'


@pytest.fixture
def banco(settings):
    settings.BANCO_INSTRUMENTAL_HABILITADO = True
    settings.ENTORNO_RECOLECCION = 'demo'


def paquete(cambio=None, nivel='50.25'):
    """Paquete artificial para pruebas del contrato, sin mediciones del estudio."""
    cabecera = ('registro,hora_reloj_instrumento_derivada,nivel_indicado_db,'
                'ponderacion_frecuencial,ponderacion_temporal,intervalo_s\n')
    inicio = datetime(2024, 1, 2, 23, 59, 30)
    filas = [f'{i},{(inicio + timedelta(seconds=i - 1)).isoformat()},{nivel},A,Slow,1\n'
             for i in range(1, 121)]
    if cambio:
        cambio(filas)
    contenido = (cabecera + ''.join(filas)).encode()
    manifiesto = {
        'origen': 'extraccion_directa_hid', 'categoria': 'instrumental_de_prueba',
        'perfil_decodificador': 'soundlab-2.6-primera-toma-v2', 'registros': 120,
        'inicio_reloj_instrumento_original': inicio.isoformat(), 'marcas_derivadas_de_inicio_e_intervalo': True,
        'zona_del_reloj_instrumental': None, 'memoria_posterior_verificada_por_operador': True,
        'sha256_csv': sha256(contenido).hexdigest(), 'sha256_intercambio': 'a' * 64,
        'sha256_entrada_windows': 'b' * 64, 'sha256_entrada_normalizada': 'c' * 64,
    }
    return contenido, manifiesto


def importar(cliente, contenido, manifiesto):
    return cliente.post(RAIZ + 'importaciones/', {
        'archivo': SimpleUploadedFile('prueba.csv', contenido, content_type='text/csv'),
        'procedencia': SimpleUploadedFile('prueba.json', json.dumps(manifiesto).encode(),
                                           content_type='application/json'),
    }, format='multipart')


def test_banco_requiere_acceso_y_habilitacion(investigador, settings):
    contenido, manifiesto = paquete()
    assert investigador.get(RAIZ).status_code == 404
    assert importar(investigador, contenido, manifiesto).status_code == 404
    settings.BANCO_INSTRUMENTAL_HABILITADO = True
    assert APIClient().get(RAIZ).status_code == 403
    assert importar(APIClient(), contenido, manifiesto).status_code == 403
    settings.ENTORNO_RECOLECCION = 'piloto'
    assert investigador.get(RAIZ).status_code == 404
    assert importar(investigador, contenido, manifiesto).status_code == 404
    assert not TomaInstrumental.objects.exists()


def test_importa_consulta_exporta_y_preserva_modelos_originales(investigador, banco):
    contenido, manifiesto = paquete()
    r = importar(investigador, contenido, manifiesto)
    assert r.status_code == 201, r.data
    pk = r.data['id']
    detalle = investigador.get(f'{RAIZ}{pk}/').json()
    assert detalle['registros'] == len(detalle['niveles']) == NivelInstrumental.objects.count() == 120
    assert detalle['zona_del_reloj_instrumental'] is None
    assert detalle['validada_metrologicamente'] is False
    assert detalle['niveles'][0]['hora_reloj_instrumento_derivada'] == '2024-01-02T23:59:30'
    assert detalle['niveles'][-1]['hora_reloj_instrumento_derivada'] == '2024-01-03T00:01:29'
    assert [fila['registro'] for fila in detalle['niveles']] == list(range(1, 121))
    assert all(fila['nivel_indicado_db'] == '50.25' for fila in detalle['niveles'])
    assert investigador.get(RAIZ).json()[0]['id'] == pk
    respuesta = investigador.get(f'{RAIZ}{pk}/serie.csv')
    csv_exportado = b''.join(respuesta.streaming_content).decode('utf-8-sig')
    filas = list(csv.DictReader(StringIO(csv_exportado)))
    assert len(filas) == 120
    assert all(fila['sha256_csv'] == manifiesto['sha256_csv'] and fila['validada_metrologicamente'] == 'false'
               and fila['origen'] == 'extraccion_directa_hid' and fila['zona_del_reloj_instrumental'] == ''
               for fila in filas)
    assert not any(modelo.objects.exists() for modelo in (Sesion, ImportacionAcustica, MedicionAcustica))
    assert importar(investigador, contenido, manifiesto).status_code == 409
    assert importar(investigador, *paquete(nivel='50.30')).status_code == 409


@pytest.mark.parametrize('cambio', [
    lambda filas: filas.pop(),
    lambda filas: filas.reverse(),
    lambda filas: filas.append(filas[-1]),
    lambda filas: filas.__setitem__(2, filas[2].replace(':32,', ':33,')),
    lambda filas: filas.__setitem__(2, filas[2].replace(',Slow,1', ',Fast,1')),
    lambda filas: filas.__setitem__(2, filas[2].replace(',A,', ',C,')),
    lambda filas: filas.__setitem__(2, filas[2].replace(',Slow,1', ',Slow,2')),
    lambda filas: filas.__setitem__(2, filas[2].replace(',50.25,', ',50.21,')),
    lambda filas: filas.__setitem__(2, filas[2].replace(',50.25,', ',NaN,')),
])
def test_rechaza_series_incompatibles_aunque_el_sha_coincida(investigador, banco, cambio):
    assert importar(investigador, *paquete(cambio)).status_code == 400
    assert not TomaInstrumental.objects.exists()
    assert not NivelInstrumental.objects.exists()


@pytest.mark.parametrize(('campo', 'valor'), [
    ('sha256_csv', 'd' * 64),
    ('memoria_posterior_verificada_por_operador', False),
    ('zona_del_reloj_instrumental', 'UTC'),
    ('inicio_reloj_instrumento_original', '2024-01-02T23:59:30Z'),
    ('categoria', 'cientifico'),
    ('perfil_decodificador', 'desconocido'),
])
def test_rechaza_manifiestos_incompatibles(investigador, banco, campo, valor):
    contenido, manifiesto = paquete()
    manifiesto[campo] = valor
    assert importar(investigador, contenido, manifiesto).status_code == 400
    assert not TomaInstrumental.objects.exists()
