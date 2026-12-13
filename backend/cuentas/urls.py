from django.urls import path

from . import views

urlpatterns = [
    path("auth/registro/", views.registro, name="registro"),
    path("auth/login/", views.Login.as_view(), name="login"),
    path("auth/refresh/", views.Refrescar.as_view(), name="refresh"),
    path("auth/logout/", views.logout, name="logout"),
    path("auth/yo/", views.yo, name="yo"),
    path("perfil/", views.perfil, name="perfil"),
    path("preferencias-audio/", views.preferencias_audio, name="preferencias_audio"),
]
