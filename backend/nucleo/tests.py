"""Pruebas originales del Sprint 2, adaptadas al Sprint 3 corregido.

Cambios respecto del Hito 3 (mismas comprobaciones de fondo):
- la sesión se crea con la versión del consentimiento y el participante envía su token (X-Sesion-Token);
- los ensayos de piloto-v2-demo incluyen el instante de pintado estimado;
- el desempeño se consulta después de responder el cuestionario de percepción (F1).
"""
from django.test import TestCase
from rest_framework.test import APIClient

from .conftest import crear_sesion, ensayo_v2
from .metricas import calcular_metricas


class PruebasAPI(TestCase):
    def setUp(self):
        self.cliente = APIClient()

    def test_salud(self):
        r = self.cliente.get('/api/health/')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data['ok'])

    def test_creacion_sesion_exige_consentimiento(self):
        r = self.cliente.post('/api/sesiones/', {'zona_horaria': 'America/Guayaquil', 'consentimiento': False,
                                                 'version_consentimiento': 'demo-tecnica-v1'}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_flujo_completo_persistencia_y_metricas(self):
        c, s = crear_sesion(self.cliente)
        sesion = s['id']
        r = c.post(f'/api/sesiones/{sesion}/bloques/', {}, format='json')
        self.assertEqual(r.status_code, 201)
        b = r.data['bloque_id']
        self.assertEqual(len(r.data['secuencia']), 20)
        categorias = []
        for e in r.data['secuencia']:
            x = c.post(f'/api/bloques/{b}/ensayos/', ensayo_v2(e, latencia_ms=250.0 if e['tipo_estimulo'] == 'objetivo' else None),
                       format='json')
            self.assertEqual(x.status_code, 201, x.data)
            categorias.append(x.data['clasificacion'])
        self.assertEqual(categorias.count('acierto'), 12)
        self.assertEqual(categorias.count('rechazo_correcto'), 8)
        r = c.post(f'/api/bloques/{b}/cerrar/', {}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertNotIn('metricas', r.data)  # no se muestra desempeño antes del cuestionario
        r = c.post(f'/api/bloques/{b}/percepcion/', {'version_escala': 'piloto-likert-v1', 'molestia_ruido': 2,
                                                     'concentracion_percibida': 4, 'estado_animo': 4}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        q = c.get(f'/api/bloques/{b}/resultado/')
        self.assertEqual(q.status_code, 200, q.data)
        self.assertEqual(q.data['metricas']['exactitud'], 1.0)
        self.assertEqual(q.data['metricas']['mediana_latencia_ms'], 250)
        self.assertEqual(q.data['metricas']['tasa_omision'], 0.0)
        self.assertEqual(q.data['metricas']['tasa_falsas_alarmas'], 0.0)
        self.assertTrue(q.data['bloque_valido'])

    def test_interrupcion_es_excluida(self):
        r = calcular_metricas([
            {'clasificacion': 'interrumpido', 'latencia_ms': None},
            {'clasificacion': 'omision', 'latencia_ms': None},
            {'clasificacion': 'rechazo_correcto', 'latencia_ms': None},
        ])
        self.assertEqual(r['n_ensayos_validos'], 2)
        self.assertEqual(r['exactitud'], 0.5)
        self.assertEqual(r['tasa_omision'], 1.0)
        self.assertEqual(r['tasa_falsas_alarmas'], 0.0)
        self.assertIsNone(r['mediana_latencia_ms'])
