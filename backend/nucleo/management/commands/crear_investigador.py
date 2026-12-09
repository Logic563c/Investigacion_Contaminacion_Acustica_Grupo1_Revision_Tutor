"""Crea o actualiza una cuenta de investigador (is_staff, sin superusuario).

Uso interactivo (pide la clave sin mostrarla):
    docker compose exec api python manage.py crear_investigador --usuario demo_tutor
La clave nunca se guarda en archivos del proyecto.
"""
import getpass
import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Crea o actualiza una cuenta de investigador (is_staff).'

    def add_arguments(self, parser):
        parser.add_argument('--usuario', required=True)
        parser.add_argument('--clave-desde-entorno', action='store_true',
                            help='Lee la clave de la variable INVESTIGADOR_CLAVE (solo automatización local).')

    def handle(self, *args, usuario, clave_desde_entorno, **opciones):
        if clave_desde_entorno:
            clave = os.environ.get('INVESTIGADOR_CLAVE', '')
        else:
            clave = getpass.getpass('Clave: ')
            if clave != getpass.getpass('Repita la clave: '):
                raise CommandError('Las claves no coinciden.')
        if len(clave) < 10:
            raise CommandError('La clave debe tener al menos 10 caracteres.')
        User = get_user_model()
        user, creado = User.objects.get_or_create(username=usuario)
        try:
            validate_password(clave, user)
        except ValidationError as e:
            raise CommandError(' '.join(e.messages))
        user.is_staff = True
        user.is_superuser = False
        user.is_active = True
        user.set_password(clave)
        user.save()
        self.stdout.write(self.style.SUCCESS(f"Investigador {'creado' if creado else 'actualizado'}: {usuario}"))
