"""Configuración del prototipo. Todos los secretos llegan por variables de entorno (archivo .env local, nunca versionado)."""
import os
import secrets
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured


def env_bool(nombre, defecto='0'):
    return os.environ.get(nombre, defecto).strip() == '1'


def env_lista(nombre, defecto):
    return [x.strip() for x in os.environ.get(nombre, defecto).split(',') if x.strip()]


BASE_DIR = Path(__file__).resolve().parent.parent
VERSION_PROTOTIPO = '0.5.0-sprint4'

DEBUG = env_bool('DJANGO_DEBUG')
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '').strip()
if not SECRET_KEY:
    if DEBUG:
        # Solo desarrollo: clave efímera; las sesiones del investigador caducan al reiniciar.
        SECRET_KEY = secrets.token_urlsafe(50)
    else:
        raise ImproperlyConfigured('Defina DJANGO_SECRET_KEY en el archivo .env.')

ALLOWED_HOSTS = env_lista('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,api')

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'rest_framework',
    'corsheaders',
    'nucleo',
]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'nucleo.seguridad.sin_cache_api',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
X_FRAME_OPTIONS = 'DENY'
# Solo con HTTPS (despliegue fuera de 127.0.0.1): COOKIES_SEGURAS=1 y, si corresponde, HSTS_SEGUNDOS/REDIRIGIR_HTTPS.
SECURE_SSL_REDIRECT = env_bool('REDIRIGIR_HTTPS')
SECURE_HSTS_SECONDS = int(os.environ.get('HSTS_SEGUNDOS', '0'))
ROOT_URLCONF = 'config.urls'
TEMPLATES = []
WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME', 'investigacion_acustica'),
        'USER': os.environ.get('DB_USER', 'investigador'),
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '5433'),
        'CONN_MAX_AGE': 0,
    }
}
LANGUAGE_CODE = 'es-ec'
TIME_ZONE = 'America/Guayaquil'
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# --- Cookies del investigador (autenticación por sesión de Django) ---
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = 8 * 3600
SESSION_COOKIE_SECURE = env_bool('COOKIES_SEGURAS')
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SECURE = env_bool('COOKIES_SEGURAS')
CSRF_TRUSTED_ORIGINS = env_lista('CSRF_TRUSTED_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173')

# --- CORS: el frontend usa el proxy de Vite/nginx (mismo origen); CORS solo para pruebas directas ---
CORS_ALLOWED_ORIGINS = env_lista('CORS_ALLOWED_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173')
CORS_ALLOW_CREDENTIALS = False
CORS_ALLOW_HEADERS = ['accept', 'content-type', 'x-sesion-token']

# --- Límites de carga (B18) ---
LIMITE_ARCHIVO_BYTES = 2_000_000
DATA_UPLOAD_MAX_MEMORY_SIZE = 2_500_000
FILE_UPLOAD_MAX_MEMORY_SIZE = 2_500_000
DATA_UPLOAD_MAX_NUMBER_FIELDS = 200

# --- Entorno de recolección: demostración por defecto; el piloto está bloqueado ---
ENTORNO_RECOLECCION = os.environ.get('ENTORNO_RECOLECCION', 'demo').strip()
if ENTORNO_RECOLECCION not in ('demo', 'piloto'):
    raise ImproperlyConfigured('ENTORNO_RECOLECCION debe ser demo o piloto.')
RECOLECCION_PILOTO_HABILITADA = env_bool('RECOLECCION_PILOTO_HABILITADA')
# Versión del consentimiento aprobado para el piloto. Vacío = piloto bloqueado (no existe todavía).
CONSENTIMIENTO_PILOTO_VERSION = os.environ.get('CONSENTIMIENTO_PILOTO_VERSION', '').strip()
BANCO_INSTRUMENTAL_HABILITADO = env_bool('BANCO_INSTRUMENTAL_HABILITADO') and ENTORNO_RECOLECCION == 'demo'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework.authentication.SessionAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_RENDERER_CLASSES': ['nucleo.renderers.JSONRendererUTF8'],
    # El perfil local aplica los límites a la conexión inmediata.
    'NUM_PROXIES': 0,
    'DEFAULT_THROTTLE_RATES': {
        'sesion_nueva': os.environ.get('LIMITE_SESIONES', '60/hour'),
        'participante': os.environ.get('LIMITE_PARTICIPANTE', '3000/hour'),
        'investigador': os.environ.get('LIMITE_INVESTIGADOR', '2000/hour'),
        'importacion': os.environ.get('LIMITE_IMPORTACIONES', '60/hour'),
        'login': os.environ.get('LIMITE_LOGIN', '10/min'),
    },
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 10}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
