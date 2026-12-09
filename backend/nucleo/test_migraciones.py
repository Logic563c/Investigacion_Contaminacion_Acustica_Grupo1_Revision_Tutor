"""La actualización se aplica sobre una base con datos del Hito 3 sin perder ni reclasificar registros.

Reconstruye el esquema de 0002_sprint3, inserta registros con los modelos históricos y aplica 0003–0005.
(La misma comprobación se hizo con un volcado pg_dump completo; ver documentacion/INFORME_PRUEBAS.md.)
"""
from datetime import datetime, timedelta, timezone

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

ANTES = [('nucleo', '0002_sprint3')]


def _ultima():
    return MigrationExecutor(connection).loader.graph.leaf_nodes('nucleo')


@pytest.mark.django_db(transaction=True)
def test_actualizacion_conserva_datos_historicos():
    executor = MigrationExecutor(connection)
    executor.migrate(ANTES)
    viejos = executor.loader.project_state(ANTES).apps
    Participante, Sesion, Bloque, Ensayo = (viejos.get_model('nucleo', n) for n in ('Participante', 'Sesion', 'Bloque', 'Ensayo'))
    FichaSala, Percepcion = viejos.get_model('nucleo', 'FichaSala'), viejos.get_model('nucleo', 'Percepcion')
    Importacion, Medicion, Vinculo = (viejos.get_model('nucleo', n) for n in ('ImportacionAcustica', 'MedicionAcustica', 'VinculoAcustico'))
    p = Participante.objects.create(codigo='4B98F2D2D6B6')
    s = Sesion.objects.create(participante=p, zona_horaria='America/Guayaquil', consentimiento_registrado=True)
    ini = datetime(2026, 11, 24, 13, 47, 36, 435152, tzinfo=timezone.utc)
    b = Bloque.objects.create(sesion=s, orden=1, version_tarea='piloto-v1', semilla=7, configuracion={'ventana_respuesta_ms': 900},
                              secuencia=[{'orden': 1, 'tipo_estimulo': 'no_objetivo'}], estado='finalizado',
                              fin_utc=ini + timedelta(seconds=31.533038), metricas={'exactitud': 0.85}, exactitud=0.85)
    Ensayo.objects.create(bloque=b, orden=1, tipo_estimulo='no_objetivo', solicitado_ms=1, presentado_ms=2,
                          instante_presentacion_utc=ini, respondio=True, latencia_ms=4.2, clasificacion='falsa_alarma')
    FichaSala.objects.create(sesion=s, tipo_sala='aula', ocupacion=10)
    Percepcion.objects.create(sesion=s, molestia_ruido=3, concentracion_percibida=4, estado_animo=4)
    imp = Importacion.objects.create(sesion=s, archivo='SINTETICO_WT1355A.xlsx', sha256='a' * 64, zona_horaria='UTC',
                                     desfase_s=2, intervalo_s=1, sintetico=True)
    Medicion.objects.create(sesion=s, importacion=imp, fecha_utc=ini, nivel_dba=50)
    indicadores = {'laeq_dba': 60.306, 'lamax_dba': 65.0, 'la90_dba': 50.0}
    Vinculo.objects.create(bloque=b, importacion=imp, inicio_utc=ini, fin_utc=ini + timedelta(seconds=31.533038),
                           indicadores=indicadores)

    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(_ultima())

    from .models import Bloque as B, Ensayo as E, FichaSala as F, Percepcion as P, Sesion as S, VinculoAcustico as V
    sesion = S.objects.get(pk=s.pk)
    assert (sesion.entorno, sesion.version_consentimiento, sesion.token_hash) == ('demo', 'demo-historica-sin-version', '')
    bloque = B.objects.get(pk=b.pk)
    assert (bloque.estado, bloque.version_tarea, bloque.bloque_valido, bloque.exactitud) == ('finalizado', 'piloto-v1', None, 0.85)
    ensayo = E.objects.get(bloque_id=b.pk)
    assert (ensayo.clasificacion, ensayo.latencia_ms, ensayo.referencia_latencia) == ('falsa_alarma', 4.2, 'presentado_raf')
    assert F.objects.get(sesion_id=s.pk).version == 1
    assert P.objects.get(sesion_id=s.pk).momento == 'historico_sin_bloque'
    v = V.objects.get(bloque_id=b.pk)
    assert (v.metodo_ventana, v.indicadores) == ('ventana-servidor-v1', indicadores)
