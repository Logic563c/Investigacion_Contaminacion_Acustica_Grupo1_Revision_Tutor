"""Identifica los registros previos a esta actualización como datos históricos de demostración.

No reclasifica ensayos, no recalcula métricas ni indicadores y no cambia el estado de ningún bloque.
Solo completa metadatos que antes no existían:
- entorno = 'demo' (lo aplicó 0004 por defecto; aquí se verifica);
- version_consentimiento = 'demo-historica-sin-version' en sesiones previas (no se guardó el texto);
- momento = 'historico_sin_bloque' en percepciones previas (se registraron por sesión, sin bloque);
- versión 1 de las fichas previas; vínculos previos con método 'ventana-servidor-v1' (lo aplicó 0004 por defecto).
"""
from django.db import migrations

VERSION_HISTORICA = 'demo-historica-sin-version'


def marcar(apps, schema_editor):
    Sesion = apps.get_model('nucleo', 'Sesion')
    Percepcion = apps.get_model('nucleo', 'Percepcion')
    Participante = apps.get_model('nucleo', 'Participante')
    ImportacionAcustica = apps.get_model('nucleo', 'ImportacionAcustica')
    Participante.objects.exclude(entorno='demo').update(entorno='demo')
    Sesion.objects.filter(version_consentimiento='', token_hash='').update(
        version_consentimiento=VERSION_HISTORICA, entorno='demo')
    Percepcion.objects.filter(bloque__isnull=True, respondido_utc__isnull=True).update(momento='historico_sin_bloque')
    for imp in ImportacionAcustica.objects.filter(metodo_desfase='', sintetico=True):
        imp.metodo_desfase = (f'Histórico: desfase de {imp.desfase_s:g} s introducido manualmente para un archivo '
                              f'sintético; no medido en un equipo físico.')
        imp.save(update_fields=['metodo_desfase'])


def revertir(apps, schema_editor):
    Sesion = apps.get_model('nucleo', 'Sesion')
    Percepcion = apps.get_model('nucleo', 'Percepcion')
    Sesion.objects.filter(version_consentimiento=VERSION_HISTORICA).update(version_consentimiento='')
    Percepcion.objects.filter(momento='historico_sin_bloque').update(momento='post_bloque')


class Migration(migrations.Migration):
    dependencies = [('nucleo', '0004_correcciones_sprint3')]
    operations = [migrations.RunPython(marcar, revertir)]
