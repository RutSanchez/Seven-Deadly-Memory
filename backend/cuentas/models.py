from django.conf import settings
from django.db import models


class PreferenciasAudio(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="preferencias_audio"
    )
    musica_activada = models.BooleanField(default=True)
    efectos_activados = models.BooleanField(default=True)
    volumen_musica = models.PositiveSmallIntegerField(default=25)
    volumen_efectos = models.PositiveSmallIntegerField(default=65)

    def __str__(self):
        return f"Preferencias de audio de {self.usuario.username}"
