from django.urls import path

from . import views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("instrucciones/", views.instrucciones, name="instrucciones"),
    path("salud/", views.salud, name="salud"),
    path("clasificacion/", views.clasificacion, name="clasificacion"),
    # cuentas
    path("cuentas/registro/", views.registro, name="registro"),
    path("cuentas/login/", views.iniciar_sesion, name="login"),
    path("cuentas/logout/", views.cerrar_sesion, name="logout"),
    # juego
    path("jugar/", views.jugar, name="jugar"),
    path("partidas/nueva/", views.nueva_partida, name="nueva"),
    path("partidas/<uuid:pk>/", views.pagina_partida, name="partida"),
    path("partidas/<uuid:pk>/resultado/", views.resultado, name="resultado"),
    # perfil
    path("perfil/", views.perfil, name="perfil"),
    path("historial/", views.historial, name="historial"),
    path("preferencias-audio/", views.guardar_audio, name="preferencias_audio"),
    # proxys JSON hacia el backend (con el JWT de la sesión)
    path("api/partidas/<uuid:pk>/estado/", views.api_estado, name="api_estado"),
    path("api/partidas/<uuid:pk>/accion/", views.api_accion, name="api_accion"),
    path("api/partidas/<uuid:pk>/abandonar/", views.api_abandonar, name="api_abandonar"),
]
