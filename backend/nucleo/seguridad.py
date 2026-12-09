"""Separación de permisos (seguridad y privacidad).

- Participante: no tiene cuenta. Al crear la sesión recibe un token aleatorio que solo se muestra una vez; la base
  guarda su SHA-256. Cada petición del participante envía la cabecera `X-Sesion-Token` y solo puede actuar sobre
  su propia sesión y sus bloques. Si el token no corresponde se responde 404 (no se revela si el recurso existe).
- Investigador: usuario de Django con `is_staff`, autenticado por sesión (cookie HttpOnly + CSRF).
"""
import hashlib
import secrets

from django.utils.cache import add_never_cache_headers
from rest_framework.exceptions import NotFound
from rest_framework.permissions import BasePermission
from rest_framework.throttling import SimpleRateThrottle

CABECERA_TOKEN = 'HTTP_X_SESION_TOKEN'


def sin_cache_api(get_response):
    def responder(request):
        respuesta = get_response(request)
        if request.path_info.startswith('/api/'):
            add_never_cache_headers(respuesta)
        return respuesta

    return responder


def nuevo_token():
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def token_valido(request, sesion):
    token = request.META.get(CABECERA_TOKEN, '')
    if not token or not sesion.token_hash or len(token) > 200:
        return False
    return secrets.compare_digest(hash_token(token), sesion.token_hash)


def exigir_token(request, sesion):
    """Sesiones históricas (sin token) no son accesibles desde el módulo del participante."""
    if not token_valido(request, sesion):
        raise NotFound('No encontrado.')


class EsInvestigador(BasePermission):
    message = 'Acceso exclusivo del investigador autenticado.'

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_staff)


class LimitePorIP(SimpleRateThrottle):
    """Límite de peticiones por dirección IP y ámbito."""
    def get_cache_key(self, request, view):
        return self.cache_format % {'scope': self.scope, 'ident': self.get_ident(request)}


def limite(ambito):
    return type(f'Limite_{ambito}', (LimitePorIP,), {'scope': ambito})
