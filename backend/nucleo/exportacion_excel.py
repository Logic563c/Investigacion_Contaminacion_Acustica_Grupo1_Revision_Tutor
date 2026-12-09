"""Libro de resultados autorizados, con el mismo esquema y filas de CSV."""
from datetime import datetime, timezone
from decimal import Decimal
from tempfile import SpooledTemporaryFile

from django.http import FileResponse
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .exportacion import COLUMNAS_DICCIONARIO, ESQUEMAS, ID, filas_diccionario, filas_ensayos, filas_resultados, valor_exportable

MIME_XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
HOJAS = {'bloques': 'Bloques', 'ensayos': 'Ensayos', 'intervalos': 'Intervalos acústicos', 'vinculos': 'Vinculaciones'}
COLUMNAS_ANCHAS = {'configuracion', 'calidad', 'pulsaciones_extra', 'regla_exclusion', 'regla', 'nulo'}
FUENTE_ENCABEZADO = Font(bold=True, color='FFFFFF')
FONDO_ENCABEZADO = PatternFill(fill_type='solid', fgColor='17334D')
MINIMO_EXCEL = Decimal('2.2250738585072014e-308')
MAXIMO_EXCEL = Decimal('9.99999999999999e307')
FILAS_EXCEL = 1_048_576


class LimiteExcel(ValueError):
    """Dato o dimensión fuera de la capacidad del formato."""


def texto_excel(hoja, texto):
    if len(texto.encode('utf-16-le', errors='surrogatepass')) // 2 > 32767:
        raise LimiteExcel('Un campo supera el límite de texto de Excel. Descargue los CSV para conservarlo.')
    if ILLEGAL_CHARACTERS_RE.search(texto):
        raise LimiteExcel('Un campo contiene caracteres que XLSX no admite. Descargue los CSV para conservarlo.')
    celda = WriteOnlyCell(hoja, value=texto)
    # El tipo explícito evita fórmulas, errores de Excel y conversiones de identificadores.
    celda.data_type = 's'
    celda.number_format = '@'
    return celda


def valor_excel(hoja, valor, identificador=False):
    if valor is None or valor == '':
        return None
    if identificador:
        return texto_excel(hoja, str(valor))
    valor = valor_exportable(valor)
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float, Decimal)):
        numero = Decimal(str(valor))
        # Excel maneja 15 cifras significativas. El texto conserva las que exceden esa capacidad.
        if (numero.is_finite() and (numero == 0 or MINIMO_EXCEL <= numero.copy_abs() <= MAXIMO_EXCEL)
                and not (numero.is_zero() and numero.is_signed())
                and Decimal(format(valor, '.15g')) == numero):
            return valor
    return texto_excel(hoja, str(valor))


def escribir_hoja(libro, titulo, columnas, filas, identificadores=(), *, metadatos=False):
    hoja = libro.create_sheet(titulo)
    hoja.freeze_panes = 'A2'
    hoja.sheet_view.showGridLines = False
    encabezados = []
    for i, nombre in enumerate(columnas, 1):
        letra = get_column_letter(i)
        ancho = 72 if metadatos and i == 2 else 42 if nombre in COLUMNAS_ANCHAS else min(34, max(18, len(nombre) + 2))
        hoja.column_dimensions[letra].width = ancho
        celda = texto_excel(hoja, nombre)
        celda.font = FUENTE_ENCABEZADO
        celda.fill = FONDO_ENCABEZADO
        celda.alignment = Alignment(vertical='center')
        encabezados.append(celda)
    hoja.row_dimensions[1].height = 22
    hoja.append(encabezados)
    ultima = 1
    for i, fila in enumerate(filas, 2):
        if i > FILAS_EXCEL:
            raise LimiteExcel('Una hoja supera el límite de filas de Excel. Reduzca el alcance o descargue los CSV.')
        hoja.append([valor_excel(hoja, fila.get(k), k in identificadores) for k in columnas])
        ultima = i
    hoja.auto_filter.ref = f'A1:{get_column_letter(len(columnas))}{ultima}'


def metadatos_exportacion(filtros):
    return [
        {'campo': 'Generado (UTC)', 'valor': datetime.now(timezone.utc)},
        *({'campo': nombre, 'valor': str(filtros.get(clave, 'Sin filtro'))}
          for clave, nombre in (('entorno', 'Entorno'), ('sesion', 'Sesión'), ('bloque', 'Bloque'),
                                ('version', 'Versión'), ('estado', 'Estado'), ('metodo', 'Método acústico'))),
        {'campo': 'Alcance', 'valor': 'El método filtra Vinculaciones e Intervalos y determina el resumen de Bloques.'},
        {'campo': 'Procedencia', 'valor': 'Consulte entorno, sintetico, método y SHA-256 de importación en las hojas de datos.'},
        {'campo': 'Banco instrumental', 'valor': 'Las tomas del banco técnico se consultan y exportan por separado.'},
        {'campo': 'Precisión', 'valor': 'Las cifras que exceden la capacidad de Excel, los identificadores y las fechas ISO se guardan como texto.'},
        {'campo': 'Valores vacíos', 'valor': 'Sin dato o no aplicable. En el panel pueden aparecer como NC.'},
    ]


def respuesta_excel(filtros):
    libro = Workbook(write_only=True)
    archivo = SpooledTemporaryFile(max_size=4 * 1024 * 1024)
    try:
        for tipo, titulo in HOJAS.items():
            esquema = ESQUEMAS[tipo]
            identificadores = {k for k, (tipo_columna, _, _) in esquema.items() if tipo_columna == ID}
            filas = filas_ensayos(filtros) if tipo == 'ensayos' else filas_resultados(tipo, filtros)
            escribir_hoja(libro, titulo, esquema, filas, identificadores)
        escribir_hoja(libro, 'Diccionario', COLUMNAS_DICCIONARIO, filas_diccionario())
        escribir_hoja(libro, 'Metadatos', ('campo', 'valor'), metadatos_exportacion(filtros), metadatos=True)
        libro.save(archivo)
        archivo.seek(0)
        return FileResponse(archivo, as_attachment=True, filename=f"resultados-{filtros['entorno']}.xlsx",
                            content_type=MIME_XLSX)
    except Exception:
        archivo.close()
        # Las hojas de solo escritura crean XML temporales antes de generar el ZIP.
        for hoja in libro.worksheets:
            if hoja._writer is not None:
                if not hoja.closed:
                    hoja.close()
                try:
                    hoja._writer.cleanup()
                except FileNotFoundError:
                    pass
        raise
