from django.conf import settings
from rest_framework.permissions import BasePermission


def es_usuario_servicio(usuario):
    return usuario.groups.filter(name=settings.GRUPO_SERVICIO).exists()


class EsJugador(BasePermission):
    """Jugadores reales. El usuario de servicio del frontend NO puede jugar ni ver perfiles."""

    message = "Esta cuenta de servicio no tiene permiso para esta operación."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and not es_usuario_servicio(u))
