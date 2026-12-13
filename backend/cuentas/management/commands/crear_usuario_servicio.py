"""Crea (o actualiza) el usuario de servicio con el que el frontend se conecta a la API.

Privilegios básicos a propósito:
  - NO es staff ni superusuario y no tiene ningún permiso de modelo.
  - Pertenece al grupo `servicio_frontend`, que la API reconoce para permitirle SOLO
    lectura de datos públicos (catálogo de niveles y clasificación).
  - No puede crear partidas, jugar ni ver perfiles de jugadores.

Es idempotente: ejecutarlo de nuevo rota la contraseña a la del entorno.
Variables: API_SERVICE_USER y API_SERVICE_PASSWORD.
"""
import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Crea o actualiza el usuario de servicio (privilegios mínimos) usado por el frontend."

    def add_arguments(self, parser):
        parser.add_argument("--usuario", default=os.environ.get("API_SERVICE_USER"))
        parser.add_argument("--password", default=os.environ.get("API_SERVICE_PASSWORD"))

    def handle(self, *args, **opciones):
        nombre, clave = opciones["usuario"], opciones["password"]
        if not nombre or not clave:
            raise CommandError("Define API_SERVICE_USER y API_SERVICE_PASSWORD (o usa --usuario/--password).")

        User = get_user_model()
        usuario, creado = User.objects.get_or_create(username=nombre)
        usuario.set_password(clave)
        usuario.is_staff = False
        usuario.is_superuser = False
        usuario.is_active = True
        usuario.save()
        usuario.user_permissions.clear()

        grupo, _ = Group.objects.get_or_create(name=settings.GRUPO_SERVICIO)
        grupo.permissions.clear()
        usuario.groups.set([grupo])

        self.stdout.write(
            self.style.SUCCESS(
                f"Usuario de servicio '{nombre}' {'creado' if creado else 'actualizado'} "
                f"(grupo {settings.GRUPO_SERVICIO}, sin staff, sin permisos)."
            )
        )
