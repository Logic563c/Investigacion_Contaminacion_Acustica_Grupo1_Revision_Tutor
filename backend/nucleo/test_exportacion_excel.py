import io
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from openpyxl import Workbook, load_workbook

from .exportacion_excel import LimiteExcel, escribir_hoja, texto_excel


def test_xlsx_literal_y_precision_sin_conversiones():
    libro = Workbook(write_only=True)
    columnas = ('uuid', 'identificador', 'literal', 'tildes', 'fecha', 'largo', 'precision', 'normal', 'nulo', 'bandera')
    fila = dict(zip(columnas, ('00001234', 42, '=DEMOÁ', 'Ñandú, "á"\nsegunda línea',
                                datetime(2026, 9, 12, 13, 3, 2, 10, timezone.utc),
                                1234567890123456, Decimal('0.1234567890123456789'), Decimal('-2.50'), None, False),
                    strict=True))
    escribir_hoja(libro, 'Muestra', columnas, [fila, {**fila, 'literal': '#N/A'}], {'identificador'})
    archivo = io.BytesIO()
    libro.save(archivo)
    archivo.seek(0)
    hoja = load_workbook(archivo).active
    assert list(hoja.values)[1] == ('00001234', '42', '=DEMOÁ', 'Ñandú, "á"\nsegunda línea',
                                      '2026-09-12T13:03:02.000010Z', '1234567890123456',
                                      '0.1234567890123456789', -2.5, None, False)
    assert hoja['C2'].data_type == hoja['C3'].data_type == 's'


@pytest.mark.parametrize('texto', ['x' * 32768, 'texto\x00incompatible'])
def test_xlsx_rechaza_texto_que_perderia_datos(texto):
    with pytest.raises(LimiteExcel):
        texto_excel(Workbook().active, texto)


def test_csv_sigue_separando_texto_con_coma_comillas_y_salto():
    import csv

    from .exportacion import respuesta_csv

    original = 'Aula, "Ñandú"\r\nsegunda línea'
    respuesta = respuesta_csv('prueba', 'demo', ('texto', 'valor', 'nulo'),
                              [{'texto': original, 'valor': -1.25, 'nulo': None}])
    bytes_csv = b''.join(respuesta.streaming_content)
    assert bytes_csv.startswith(b'\xef\xbb\xbf')
    assert b'""' in bytes_csv
    assert list(csv.reader(io.StringIO(bytes_csv.decode('utf-8-sig'), newline=''))) == [
        ['texto', 'valor', 'nulo'], [original, '-1.25', ''],
    ]
