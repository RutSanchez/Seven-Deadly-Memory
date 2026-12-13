from functools import wraps
from urllib.parse import quote

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render

from .api import ApiError, ApiNoDisponible, SesionExpirada


def login_requerido(vista):
    """Páginas del juego: exigen sesión; traduce los fallos de la API a algo legible."""

    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.session.get("tokens"):
            return redirect(f"/cuentas/login/?siguiente={quote(request.get_full_path())}")
        try:
            return vista(request, *args, **kwargs)
        except SesionExpirada:
            messages.warning(request, "Tu sesión terminó. Inicia sesión de nuevo.")
            return redirect(f"/cuentas/login/?siguiente={quote(request.get_full_path())}")
        except ApiNoDisponible as e:
            return render(request, "web/503.html", {"detalle": e.detalle}, status=503)
        except ApiError as e:
            return render(request, "web/503.html", {"detalle": e.mensaje}, status=e.status)

    return envoltura


def publica_con_api(vista):
    """Páginas públicas que consultan la API con el usuario de servicio."""

    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        try:
            return vista(request, *args, **kwargs)
        except ApiError as e:
            return render(request, "web/503.html", {"detalle": e.mensaje}, status=503)

    return envoltura


def login_requerido_json(vista):
    """Proxys JSON que usa el JavaScript del juego: errores en JSON, nunca HTML."""

    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.session.get("tokens"):
            return JsonResponse({"ok": False, "error": "Debes iniciar sesión.", "login": "/cuentas/login/"}, status=401)
        try:
            return vista(request, *args, **kwargs)
        except SesionExpirada as e:
            return JsonResponse({"ok": False, "error": e.mensaje, "login": "/cuentas/login/"}, status=401)
        except ApiError as e:
            return JsonResponse({"ok": False, "error": e.mensaje}, status=e.status)

    return envoltura
