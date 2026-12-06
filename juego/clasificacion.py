from django.shortcuts import render
from django.views.decorators.http import require_GET

from .models import Partida, Dificultad


@require_GET
def clasificacion(request):
    """Top 10 por dificultad: solo victorias y un resultado por jugador."""
    niveles = []
    for codigo, nombre in Dificultad.choices:
        partidas = (
            Partida.objects.filter(
                dificultad=codigo,
                estado="GANADA",
                puntaje__gt=0,
                duracion_segundos__isnull=False,
            )
            .select_related("usuario")
            .order_by("-puntaje", "duracion_segundos", "fin_servidor", "inicio_servidor")
        )
        mejores_por_usuario = {}
        for partida in partidas:
            if partida.usuario_id not in mejores_por_usuario:
                mejores_por_usuario[partida.usuario_id] = {
                    "usuario": partida.usuario.username,
                    "puntaje": partida.puntaje,
                    "duracion": partida.duracion_segundos,
                    "fecha": partida.fin_servidor or partida.inicio_servidor,
                }
        niveles.append({
            "codigo": codigo,
            "nombre": nombre,
            "jugadores": list(mejores_por_usuario.values())[:10],
        })
    return render(request, "juego/clasificacion.html", {"niveles": niveles})
