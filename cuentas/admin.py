from django.contrib import admin

from .models import PreferenciasAudio


@admin.register(PreferenciasAudio)
class PreferenciasAudioAdmin(admin.ModelAdmin):
    list_display = ("usuario", "musica_activada", "efectos_activados", "volumen_musica", "volumen_efectos")
    search_fields = ("usuario__username", "usuario__email")
