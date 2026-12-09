"""Recalcula cada vínculo `ventana-servidor-v1` desde las muestras guardadas y lo compara con el valor persistido.

No modifica la base. Sirve para demostrar que los resultados históricos (p. ej. Hito 3: LAeq 60,306 dB(A),
LAmax proxy 65, LA90 50, cobertura 31,533038 s, 32 intervalos) siguen siendo reproducibles con su método original.
    docker compose exec api python manage.py verificar_vinculos_historicos
"""
from django.core.management.base import BaseCommand, CommandError

from nucleo.acustica import indicadores
from nucleo.models import VinculoAcustico

CLAVES = ('laeq_dba', 'lamax_dba', 'la90_dba', 'cobertura_s', 'duracion_s', 'n_intervalos')


class Command(BaseCommand):
    help = 'Verifica que los vínculos v1 se reproducen exactamente desde las muestras guardadas.'

    def handle(self, *args, **opciones):
        vinculos = VinculoAcustico.objects.filter(metodo_ventana='ventana-servidor-v1').select_related('importacion')
        diferencias = 0
        for v in vinculos.order_by('id'):
            muestras = list(v.importacion.muestras.order_by('fecha_utc').values_list('fecha_utc', 'nivel_dba'))
            r = indicadores(muestras, v.inicio_utc, v.fin_utc, v.importacion.intervalo_s)
            iguales = all(r[k] == v.indicadores.get(k) for k in CLAVES)
            diferencias += not iguales
            self.stdout.write(f"Vínculo {v.id} · bloque {v.bloque_id} · "
                              + ' · '.join(f'{k}={r[k]}' for k in CLAVES)
                              + (' · COINCIDE' if iguales else f' · DIFIERE (guardado: {v.indicadores})'))
        self.stdout.write(f'Vínculos v1 revisados: {vinculos.count()} · diferencias: {diferencias}')
        if diferencias:
            raise CommandError('Hay vínculos que no se reproducen.')
