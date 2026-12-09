"""Ajustes solo para pytest: clave de prueba y host del cliente de pruebas. No usar en ejecución."""
import os

os.environ.setdefault('DJANGO_SECRET_KEY', 'clave-exclusiva-de-pruebas-automatizadas')

from .settings import *  # noqa: E402,F401,F403

ALLOWED_HOSTS = [*ALLOWED_HOSTS, 'testserver']  # noqa: F405
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']  # acelera la creación de usuarios en pruebas
