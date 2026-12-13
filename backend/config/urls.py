from django.urls import include, path

urlpatterns = [
    path("api/", include("cuentas.urls")),
    path("api/", include("juego.urls")),
]
