from django.urls import path

from . import views, clasificacion

app_name = "juego"

urlpatterns = [
    path("clasificacion/", clasificacion.clasificacion, name="clasificacion"),
    path("partidas/nueva/", views.nueva, name="nueva"),
    path("partidas/<uuid:pk>/", views.pagina_partida, name="pagina"),
    path("partidas/<uuid:pk>/resultado/", views.resultado, name="resultado"),
    path("api/partidas/<uuid:pk>/estado/", views.estado, name="estado"),
    path("api/partidas/<uuid:pk>/accion/", views.accion, name="accion"),
    path("api/partidas/<uuid:pk>/abandonar/", views.abandonar_vista, name="abandonar"),
    path("salud/", views.salud, name="salud"),
]
