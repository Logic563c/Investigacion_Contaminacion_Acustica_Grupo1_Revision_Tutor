"""Utilidades compartidas por las pruebas de la API."""
import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from .consentimiento import CONSENTIMIENTOS

VERSION_CONSENTIMIENTO = 'demo-tecnica-v1'
assert VERSION_CONSENTIMIENTO in CONSENTIMIENTOS


@pytest.fixture(autouse=True)
def limpiar_limites():
    """Los límites de peticiones usan la caché; se limpia entre pruebas para que no se contaminen."""
    cache.clear()
    yield
    cache.clear()


def crear_sesion(cliente=None, **extra):
    cliente = cliente or APIClient()
    datos = {'zona_horaria': 'America/Guayaquil', 'consentimiento': True,
             'version_consentimiento': VERSION_CONSENTIMIENTO, **extra}
    r = cliente.post('/api/sesiones/', datos, format='json')
    assert r.status_code == 201, r.data
    cliente.credentials(HTTP_X_SESION_TOKEN=r.data['token_sesion'])
    return cliente, r.data


def ensayo_v2(e, **cambios):
    """Ensayo válido de piloto-v2-demo: objetivo respondido a 300 ms, no objetivo inhibido."""
    objetivo = e['tipo_estimulo'] == 'objetivo'
    base = 1000.0 * e['orden']
    d = {'orden': e['orden'], 'tipo_estimulo': e['tipo_estimulo'], 'solicitado_ms': base,
         'presentado_ms': base + 2, 'pintado_ms': base + 18, 'instante_presentacion_utc': '2026-12-01T13:00:00Z',
         'respondio': objetivo, 'respuesta_ms': base + 318 if objetivo else None,
         'latencia_ms': 300.0 if objetivo else None, 'interrumpido': False, 'pulsaciones_extra': []}
    d.update(cambios)
    return d


@pytest.fixture
def investigador(db):
    User = get_user_model()
    u = User.objects.create_user('investigador_prueba', password='clave-de-prueba-123', is_staff=True)
    c = APIClient()
    c.force_authenticate(u)
    return c
