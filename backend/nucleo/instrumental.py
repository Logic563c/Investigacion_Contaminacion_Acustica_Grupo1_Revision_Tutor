"""Contrato versionado para la toma técnica generada por el capturador HID."""

import csv
from datetime import datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from io import StringIO
import json
import re


CONTRATO = 'wt1355a-hid-120-v1'
PERFIL = 'soundlab-2.6-primera-toma-v2'
TOTAL = 120
INTERVALO_S = 1
PONDERACION_FRECUENCIAL = 'A'
PONDERACION_TEMPORAL = 'Slow'
ORIGEN = 'extraccion_directa_hid'
CATEGORIA = 'instrumental_de_prueba'
COLUMNAS = ('registro', 'hora_reloj_instrumento_derivada', 'nivel_indicado_db',
            'ponderacion_frecuencial', 'ponderacion_temporal', 'intervalo_s')
HUELLAS_FUENTE = ('sha256_csv', 'sha256_intercambio', 'sha256_entrada_windows', 'sha256_entrada_normalizada')
MAX_CSV = 16_384
MAX_MANIFIESTO = 8192
MAX_NIVEL = Decimal('191.15')  # Último código de muestra antes de 0xEF0, dividido por 20.


def reloj_original(texto):
    if not isinstance(texto, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}', texto):
        raise ValueError('Se requiere la marca original del reloj sin zona ni desfase.')
    try:
        fecha = datetime.fromisoformat(texto)
        fecha + timedelta(seconds=(TOTAL - 1) * INTERVALO_S)
    except (ValueError, OverflowError) as exc:
        raise ValueError('La marca inicial del reloj instrumental es inválida para esta serie.') from exc
    return fecha


def marca_derivada(inicio, registro):
    return (inicio + timedelta(seconds=(registro - 1) * INTERVALO_S)).isoformat()


def leer_paquete(contenido, manifiesto_original):
    if len(contenido) > MAX_CSV or len(manifiesto_original) > MAX_MANIFIESTO:
        raise ValueError('Los archivos exceden el tamaño permitido para una toma de 120 registros.')
    try:
        manifiesto = json.loads(manifiesto_original.decode('utf-8'))
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise ValueError('Se requiere el manifiesto JSON técnico en UTF-8.') from exc
    if not isinstance(manifiesto, dict):
        raise ValueError('El manifiesto debe ser un objeto JSON.')
    esperado = {'origen': ORIGEN, 'categoria': CATEGORIA, 'perfil_decodificador': PERFIL}
    if any(manifiesto.get(campo) != valor for campo, valor in esperado.items()):
        raise ValueError('Origen, categoría o perfil incompatibles con el contrato instrumental.')
    if (type(manifiesto.get('registros')) is not int or manifiesto['registros'] != TOTAL
            or manifiesto.get('memoria_posterior_verificada_por_operador') is not True
            or manifiesto.get('marcas_derivadas_de_inicio_e_intervalo') is not True
            or manifiesto.get('zona_del_reloj_instrumental', '') is not None):
        raise ValueError('El manifiesto debe acreditar la cantidad, el cotejo posterior y el reloj sin zona.')
    for campo in HUELLAS_FUENTE:
        valor = manifiesto.get(campo)
        if not isinstance(valor, str) or not re.fullmatch(r'[0-9a-f]{64}', valor):
            raise ValueError(f'Huella SHA-256 inválida en {campo}.')
    if sha256(contenido).hexdigest() != manifiesto['sha256_csv']:
        raise ValueError('El SHA-256 del CSV difiere del manifiesto.')
    inicio = reloj_original(manifiesto.get('inicio_reloj_instrumento_original'))
    try:
        filas = csv.reader(StringIO(contenido.decode('utf-8'), newline=''), strict=True)
        if tuple(next(filas, ())) != COLUMNAS:
            raise ValueError('La cabecera del CSV difiere del contrato instrumental.')
        niveles = []
        for numero, fila in enumerate(filas, start=1):
            if numero > TOTAL or len(fila) != len(COLUMNAS):
                raise ValueError('El CSV debe contener exactamente 120 registros completos.')
            orden, marca, valor, frecuencial, temporal, intervalo = fila
            if orden != str(numero) or marca != marca_derivada(inicio, numero):
                raise ValueError(f'Orden, marca del reloj o intervalo incompatibles en el registro {numero}.')
            if (frecuencial, temporal, intervalo) != (PONDERACION_FRECUENCIAL, PONDERACION_TEMPORAL, '1'):
                raise ValueError(f'Ponderación o periodo incompatibles en el registro {numero}.')
            if not re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,2})?', valor):
                raise ValueError(f'Nivel no decimal en el registro {numero}.')
            nivel = Decimal(valor)
            if nivel > MAX_NIVEL or (nivel * 20) % 1:
                raise ValueError(f'Nivel fuera de la escala codificable en el registro {numero}.')
            niveles.append(nivel)
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError('El CSV debe estar en UTF-8 y respetar el formato técnico.') from exc
    if len(niveles) != TOTAL:
        raise ValueError('El CSV debe contener exactamente 120 registros completos.')
    metadatos = {campo: manifiesto[campo] for campo in HUELLAS_FUENTE}
    metadatos.update(inicio_reloj_instrumento=inicio.isoformat(), perfil_decodificador=PERFIL,
                     sha256_manifiesto=sha256(manifiesto_original).hexdigest())
    return metadatos, niveles
