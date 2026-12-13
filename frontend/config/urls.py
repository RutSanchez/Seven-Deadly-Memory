from django.urls import include, path

handler404 = "web.views.error_404"
handler500 = "web.views.error_500"

urlpatterns = [path("", include("web.urls"))]
