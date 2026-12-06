from django.contrib import admin

from .models import Movimiento, Partida


@admin.register(Partida)
class PartidaAdmin(admin.ModelAdmin):
    list_display = ("id", "usuario", "dificultad", "estado", "puntaje", "errores", "inicio_servidor")
    list_filter = ("dificultad", "estado")
    readonly_fields = ("estado_juego",)  # contiene el orden privado del tablero


@admin.register(Movimiento)
class MovimientoAdmin(admin.ModelAdmin):
    list_display = ("partida", "numero", "tipo", "aceptado", "codigo", "creado_en")
