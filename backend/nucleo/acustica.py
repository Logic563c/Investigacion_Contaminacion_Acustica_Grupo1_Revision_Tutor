"""Importador y cálculo acústico.

CONTRATO PROVISIONAL `provisional-v1` (ver documentacion/CONTRATO_IMPORTACION_PROVISIONAL.md):
primera hoja con encabezados exactos fecha | hora | nivel_dba | unidad; cada fila es el comienzo de un intervalo
de duración fija con su nivel equivalente. NO es el formato del Wintact WT1355A, que aún no se conoce; el adaptador
real se escribirá con un archivo exportado por el equipo. Mientras tanto toda importación es sintética.

INDICADORES
- `indicadores` (método `ventana-servidor-v1`) está CONGELADO: reproduce los resultados del Hito 3.
- `indicadores_v2` añade controles de resolución y cobertura y rotula cada valor como estimado o proxy.
Ninguno es un indicador instrumental: LAmax es un proxy y LA90 una estimación a partir de niveles de intervalo.
"""
import zipfile
from datetime import datetime, date, time, timedelta, timezone
from io import BytesIO
from math import isfinite, log10
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError, available_timezones

import pandas as pd
from openpyxl import Workbook

COLUMNAS = ['fecha', 'hora', 'nivel_dba', 'unidad']
MAX_FILAS = 20000
MAX_BYTES = 2_000_000
MAX_DESCOMPRIMIDO_BYTES = 25_000_000
MAX_ENTRADAS_ZIP = 300
CONTRATO_IMPORTACION = 'provisional-v1'
# El formato real del WT1355A no se conoce: no existe adaptador real. Cambiar SOLO al validar con el equipo.
ADAPTADOR_REAL_DISPONIBLE = False
DESFASE_ARCHIVO_DEMO_S = 2  # Exclusivo del archivo sintético: el generador simula un reloj atrasado 2 s.

METODOS_VINCULACION = {
    'ventana-servidor-v1': {
        'descripcion': 'Ventana = hora del servidor al crear y al cerrar el bloque; cobertura estricta. '
                       'Método del Hito 3, congelado para reproducir sus resultados.',
        'version_indicadores': 'indicadores-v1',
    },
    'ventana-estimulos-v2': {
        'descripcion': 'Ventana = primer estímulo pintado hasta el fin de la ventana del último ensayo, en hora '
                       'del servidor (reloj del navegador corregido con el desfase medido al crear el bloque). '
                       'Exige resolución mínima y cobertura configurables.',
        'version_indicadores': 'indicadores-v2',
    },
}
ETIQUETAS = {
    'laeq_dba': 'LAeq,T estimado a partir de niveles de intervalo',
    'lamax_dba': 'LAmax aproximado (proxy): máximo de niveles de intervalo, no LAFmax instrumental',
    'la90_dba': 'LA90 estimado: percentil 10 inferior ponderado por tiempo de niveles de intervalo',
}


def validar_zona(zona):
    """True si la zona horaria IANA existe (B13)."""
    if not isinstance(zona, str) or not zona or len(zona) > 64:
        return False
    try:
        ZoneInfo(zona)
    except (ZoneInfoNotFoundError, ValueError):
        return False
    return zona in available_timezones() or zona == 'UTC'


def verificar_xlsx(contenido):
    """Protección del archivo antes de abrirlo: tamaño, estructura ZIP y tamaño descomprimido (B18)."""
    if len(contenido) > MAX_BYTES:
        raise ValueError('Archivo superior a 2 MB.')
    if not contenido.startswith(b'PK'):
        raise ValueError('El archivo no es un .xlsx válido.')
    try:
        with zipfile.ZipFile(BytesIO(contenido)) as z:
            entradas = z.infolist()
            total = sum(i.file_size for i in entradas)
            nombres = {i.filename for i in entradas}
    except zipfile.BadZipFile as e:
        raise ValueError('El archivo no es un .xlsx válido.') from e
    if len(entradas) > MAX_ENTRADAS_ZIP or total > MAX_DESCOMPRIMIDO_BYTES:
        raise ValueError('El contenido descomprimido del .xlsx excede el límite permitido.')
    if '[Content_Types].xml' not in nombres or not any(n.startswith('xl/') for n in nombres):
        raise ValueError('El archivo no es un libro de Excel (.xlsx).')


def _fecha(valor):
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    return date.fromisoformat(str(valor).strip())


def _hora(valor, fecha):
    # Una celda de hora nativa llega como time; si llega como fecha-hora solo se acepta la misma fecha de la fila.
    if isinstance(valor, datetime):
        if valor.date() != fecha:
            raise ValueError
        valor = valor.time()
    if not isinstance(valor, time):
        valor = time.fromisoformat(str(valor).strip())
    if valor.tzinfo is not None:
        raise ValueError
    return valor


def _nivel(valor):
    if isinstance(valor, bool):
        raise ValueError
    nivel = float(valor)
    if not isfinite(nivel) or not 30 <= nivel <= 130:
        raise ValueError
    return nivel


class HoraLocalIndeterminada(ValueError):
    """Una marca local no determina un instante único por una transición de zona."""


def leer_excel(contenido, zona, desfase_s, intervalo_s):
    if not 0 < intervalo_s <= 60 or not isfinite(desfase_s) or abs(desfase_s) > 86400:
        raise ValueError('Intervalo (1–60 s) o desfase inválido.')
    verificar_xlsx(contenido)
    if not validar_zona(zona):
        raise ValueError('Zona horaria no reconocida.')
    try:
        z = ZoneInfo(zona)
        datos = pd.read_excel(BytesIO(contenido), engine='openpyxl', dtype=object, nrows=MAX_FILAS + 1)
    except Exception as e:
        raise ValueError('No se pudo leer el Excel.') from e
    if list(datos.columns) != COLUMNAS or not 1 <= len(datos) <= MAX_FILAS:
        raise ValueError('Se requieren 1–20000 filas y columnas exactas: ' + ', '.join(COLUMNAS))
    filas = []
    for i, (f, h, n, u) in enumerate(datos.itertuples(index=False, name=None), 2):
        campo = 'fecha'
        try:
            f = _fecha(f)
            campo = 'hora'
            h = _hora(h, f)
            campo = 'nivel_dba'
            nivel = _nivel(n)
            campo = 'unidad'
            if u != 'dB(A)':
                raise ValueError
            local = datetime.combine(f, h)
            primera = local.replace(tzinfo=z, fold=0)
            segunda = local.replace(tzinfo=z, fold=1)
            if primera.utcoffset() != segunda.utcoffset():
                raise HoraLocalIndeterminada
            dt = primera.astimezone(timezone.utc)
            filas.append((dt + timedelta(seconds=desfase_s), nivel))
        except HoraLocalIndeterminada as e:
            raise ValueError(f'Fila {i}: hora local ambigua o inexistente en {zona}. '
                             'Documente la equivalencia UTC antes de importar.') from e
        except (ValueError, TypeError, OverflowError) as e:
            raise ValueError(f'Fila {i}, columna «{campo}»: se esperaba fecha AAAA-MM-DD, hora HH:MM:SS, '
                             f'nivel 30–130 con punto decimal y unidad exacta dB(A) (contrato provisional).') from e
    filas.sort()
    if any((b[0] - a[0]).total_seconds() < intervalo_s for a, b in zip(filas, filas[1:])):
        raise ValueError('Intervalos duplicados o superpuestos.')
    return filas


def solapamiento_segundos(fecha, inicio, fin, intervalo_s):
    return (min(fin, fecha + timedelta(seconds=intervalo_s)) - max(inicio, fecha)).total_seconds()


def _pares(filas, inicio, fin, intervalo_s):
    pares = []
    for t, n in filas:
        w = solapamiento_segundos(t, inicio, fin, intervalo_s)
        if w > 0:
            pares.append((n, w))
    return pares


def _la90(pares, cobertura):
    umbral = 0.1 * cobertura
    acumulado = 0
    for n, w in sorted(pares):
        acumulado += w
        if acumulado >= umbral:
            return n
    return None


def indicadores(filas, inicio, fin, intervalo_s):
    """Método `ventana-servidor-v1` (Hito 3). CONGELADO: no modificar."""
    duracion = (fin - inicio).total_seconds()
    if duracion <= 0:
        raise ValueError('Intervalo del bloque inválido.')
    pares = _pares(filas, inicio, fin, intervalo_s)
    cobertura = sum(w for _, w in pares)
    if abs(cobertura - duracion) > 0.00001:
        raise ValueError(f'Cobertura incompleta: {cobertura:.3f} de {duracion:.3f} segundos.')
    la90 = _la90(pares, cobertura)
    return {'laeq_dba': round(10 * log10(sum(w * 10 ** (n / 10) for n, w in pares) / cobertura), 3),
            'lamax_dba': max(n for n, w in pares), 'la90_dba': la90,
            'cobertura_s': round(cobertura, 6), 'duracion_s': round(duracion, 6), 'n_intervalos': len(pares),
            'metodo': 'LAeq energético ponderado por solapamiento; máximo de niveles de intervalo (proxy LAmax); '
                      'LA90 percentil inferior 10 ponderado de niveles de intervalo.'}


def indicadores_v2(filas, inicio, fin, intervalo_s, min_intervalos=10, cobertura_minima=1.0):
    """Método `ventana-estimulos-v2`: mismas fórmulas, con controles de resolución (B7) y cobertura (B9)."""
    duracion = (fin - inicio).total_seconds()
    if duracion <= 0:
        raise ValueError('Intervalo del bloque inválido.')
    if not 0 < cobertura_minima <= 1:
        raise ValueError('Cobertura mínima inválida.')
    if duracion / intervalo_s < min_intervalos:
        raise ValueError(f'Resolución insuficiente: el bloque ({duracion:.1f} s) abarca menos de {min_intervalos} '
                         f'intervalos de {intervalo_s} s. No se atribuye a un bloque breve un registro más agregado.')
    pares = _pares(filas, inicio, fin, intervalo_s)
    cobertura = sum(w for _, w in pares)
    proporcion = cobertura / duracion
    if proporcion + 1e-9 < cobertura_minima:
        raise ValueError(f'Cobertura insuficiente: {cobertura:.3f} de {duracion:.3f} s '
                         f'({proporcion:.1%}; mínimo {cobertura_minima:.0%}).')
    laeq = 10 * log10(sum(w * 10 ** (n / 10) for n, w in pares) / cobertura)
    return {'laeq_dba': round(laeq, 3), 'lamax_dba': max(n for n, _ in pares), 'la90_dba': _la90(pares, cobertura),
            'cobertura_s': round(cobertura, 6), 'duracion_s': round(duracion, 6),
            'cobertura_proporcion': round(proporcion, 6), 'n_intervalos': len(pares),
            'min_intervalos': min_intervalos, 'cobertura_minima': cobertura_minima,
            'etiquetas': ETIQUETAS, 'instrumental': False,
            'metodo': 'LAeq energético ponderado por solapamiento (supone nivel uniforme dentro de cada intervalo); '
                      'LAmax proxy; LA90 estimado. No son indicadores instrumentales del sonómetro.'}


def excel_demo(inicio, fin, desfase_s=0):
    """Datos SINTÉTICOS, intervalos de 1 s en UTC que cubren un bloque existente. Sin cambios desde el Hito 3."""
    w = Workbook(); s = w.active; s.title = 'SINTETICO'; s.append(COLUMNAS)
    t = inicio.astimezone(timezone.utc).replace(microsecond=0); i = 0
    while t < fin:
        reloj = t - timedelta(seconds=desfase_s)
        s.append([reloj.date().isoformat(), reloj.time().isoformat(), [50, 55, 60, 65, 60][i % 5], 'dB(A)'])
        t += timedelta(seconds=1); i += 1
        if i > MAX_FILAS:
            raise ValueError('Bloque demasiado largo para la demostración.')
    buf = BytesIO(); w.save(buf); return buf.getvalue()
