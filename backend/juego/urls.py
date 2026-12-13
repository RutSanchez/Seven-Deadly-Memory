from django.urls import path

from . import views

urlpatterns = [
    path("salud/", views.salud, name="salud"),
    path("niveles/", views.niveles, name="niveles"),
    path("clasificacion/", views.clasificacion, name="clasificacion"),
    path("historial/", views.historial, name="historial"),
    path("partidas/nueva/", views.nueva, name="nueva"),
    path("partidas/en-curso/", views.en_curso, name="en_curso"),
    path("partidas/<uuid:pk>/estado/", views.estado, name="estado"),
    path("partidas/<uuid:pk>/accion/", views.accion, name="accion"),
    path("partidas/<uuid:pk>/abandonar/", views.abandonar_vista, name="abandonar"),
]
