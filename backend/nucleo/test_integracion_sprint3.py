"""Prueba de integración del Hito 3, adaptada: investigador autenticado, ficha versionada (POST), importación con
metadatos y marcado sintético explícito, vinculación con el método v1. Mismas comprobaciones de fondo."""
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from .models import Bloque, MedicionAcustica, Participante, Sesion, VinculoAcustico

FICHA = {'tipo_sala': 'aula', 'ocupacion': None, 'fuente_sonora': '', 'puertas_abiertas': None,
         'ventanas_abiertas': None, 'temperatura_c': None, 'iluminacion_lux': None}


@pytest.mark.django_db
def test_flujo_acustico(investigador):
    c = investigador
    p = Participante.objects.create(codigo='DEMO')
    s = Sesion.objects.create(participante=p, zona_horaria='UTC', consentimiento_registrado=True)
    b = Bloque.objects.create(sesion=s, orden=1, version_tarea='piloto-v1', semilla=1, configuracion={}, secuencia=[],
                              estado='finalizado', fin_utc=timezone.now() + timedelta(seconds=5), metricas={'exactitud': .85})
    r = c.get(f'/api/bloques/{b.pk}/excel-demo/'); assert r.status_code == 200
    archivo = SimpleUploadedFile('SINTETICO.xlsx', r.content)
    r = c.post(f'/api/sesiones/{s.pk}/importaciones/', {'archivo': archivo, 'zona_horaria': 'UTC', 'desfase_s': 2,
               'intervalo_s': 1, 'sintetico': True, 'metodo_desfase': 'Desfase simulado del archivo sintético'},
               format='multipart')
    assert r.status_code == 201, r.data
    imp = r.data['importacion_id']; assert MedicionAcustica.objects.filter(importacion_id=imp).exists()
    v1 = {'importacion_id': imp, 'metodo_ventana': 'ventana-servidor-v1'}
    assert c.post(f'/api/bloques/{b.pk}/vinculo/', v1, format='json').status_code == 400  # sin ficha
    r = c.post(f'/api/sesiones/{s.pk}/ficha/', FICHA, format='json'); assert r.status_code == 201, r.data
    r = c.post(f'/api/bloques/{b.pk}/vinculo/', v1, format='json'); assert r.status_code == 201, r.data
    assert r.data['sintetico'] and r.data['indicadores']['cobertura_s'] == r.data['indicadores']['duracion_s']
    assert VinculoAcustico.objects.filter(bloque=b).exists()
    assert c.get(f'/api/bloques/{b.pk}/vinculo/').data['indicadores'] == r.data['indicadores']
    assert c.post(f'/api/bloques/{b.pk}/vinculo/', v1, format='json').status_code == 409
