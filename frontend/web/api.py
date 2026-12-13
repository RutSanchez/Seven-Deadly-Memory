"""Cliente del BACKEND. Único lugar del frontend que habla con la API (vía Nginx).

- Como jugador: usa el JWT guardado en la sesión del servidor; si el access token venció,
  lo renueva con el refresh token y reintenta una vez.
- Como servicio: usa el usuario de servicio (privilegios básicos) para datos públicos,
  p. ej. la clasificación visible sin iniciar sesión.
"""
import base64
import json
import logging
import threading
import time

import requests
from django.conf import settings
from requests.adapters import HTTPAdapter

log = logging.getLogger(__name__)


class ApiError(Exception):
    def __init__(self, status, mensaje, datos=None):
        super().__init__(mensaje)
        self.status = status
        self.mensaje = mensaje
        self.datos = datos or {}


class ApiNoDisponible(ApiError):
    """Nginx o el backend no responden (red, caída, tiempo agotado)."""

    def __init__(self, detalle=""):
        super().__init__(503, "El servidor del juego no responde. Intenta de nuevo en unos segundos.")
        self.detalle = detalle


class SesionExpirada(ApiError):
    def __init__(self):
        super().__init__(401, "Tu sesión terminó. Inicia sesión de nuevo.")


_http = requests.Session()
_adaptador = HTTPAdapter(pool_connections=4, pool_maxsize=32)
_http.mount("http://", _adaptador)
_http.mount("https://", _adaptador)


def _url(ruta):
    return f"{settings.API_BASE_URL}/{ruta.lstrip('/')}"


def _peticion(metodo, ruta, token=None, cuerpo=None, params=None):
    cabeceras = {"Accept": "application/json"}
    if token:
        cabeceras["Authorization"] = f"Bearer {token}"
    try:
        r = _http.request(
            metodo,
            _url(ruta),
            headers=cabeceras,
            json=cuerpo,
            params=params,
            timeout=(settings.API_TIMEOUT_CONEXION, settings.API_TIMEOUT_LECTURA),
        )
    except requests.RequestException as e:
        log.warning("API sin respuesta (%s %s): %s", metodo, ruta, e)
        raise ApiNoDisponible(str(e)) from e
    try:
        datos = r.json()
    except ValueError:
        datos = {"ok": False, "error": "Respuesta no válida del servidor."}
    if r.status_code in (502, 503, 504):
        raise ApiNoDisponible(f"HTTP {r.status_code}")
    return r.status_code, datos


# ------------------------------------------------------------------ sin autenticar
def anonimo(metodo, ruta, cuerpo=None, params=None):
    return _peticion(metodo, ruta, None, cuerpo, params)


# ------------------------------------------------------------------ como jugador
def _refrescar(request):
    tokens = request.session.get("tokens") or {}
    if not tokens.get("refresh"):
        return False
    status, datos = _peticion("POST", "auth/refresh/", cuerpo={"refresh": tokens["refresh"]})
    if status == 200 and datos.get("access"):
        tokens["access"] = datos["access"]
        request.session["tokens"] = tokens
        return True
    return False


def como_usuario(request, metodo, ruta, cuerpo=None, params=None):
    """Llamada con el JWT del jugador. Lanza SesionExpirada si ya no hay forma de autenticar."""
    tokens = request.session.get("tokens")
    if not tokens:
        raise SesionExpirada()
    status, datos = _peticion(metodo, ruta, tokens["access"], cuerpo, params)
    if status == 401:
        if _refrescar(request):
            status, datos = _peticion(metodo, ruta, request.session["tokens"]["access"], cuerpo, params)
        if status == 401:
            request.session.flush()
            raise SesionExpirada()
    return status, datos


# ------------------------------------------------------------------ como servicio
_cerrojo = threading.Lock()
_servicio = {"access": None, "exp": 0.0}


def _exp_del_jwt(token):
    try:
        carga = token.split(".")[1]
        carga += "=" * (-len(carga) % 4)
        return float(json.loads(base64.urlsafe_b64decode(carga))["exp"])
    except Exception:
        return time.time() + 60


def _token_servicio(forzar=False):
    with _cerrojo:
        if not forzar and _servicio["access"] and _servicio["exp"] - time.time() > 30:
            return _servicio["access"]
        if not settings.API_SERVICE_USER or not settings.API_SERVICE_PASSWORD:
            raise ApiError(503, "El usuario de servicio del frontend no está configurado.")
        status, datos = _peticion(
            "POST",
            "auth/login/",
            cuerpo={"username": settings.API_SERVICE_USER, "password": settings.API_SERVICE_PASSWORD},
        )
        if status != 200 or not datos.get("access"):
            log.error("No se pudo autenticar el usuario de servicio (HTTP %s).", status)
            raise ApiError(503, "No se pudo autenticar el usuario de servicio del frontend.")
        _servicio["access"] = datos["access"]
        _servicio["exp"] = _exp_del_jwt(datos["access"])
        return _servicio["access"]


def como_servicio(metodo, ruta, cuerpo=None, params=None):
    status, datos = _peticion(metodo, ruta, _token_servicio(), cuerpo, params)
    if status == 401:
        status, datos = _peticion(metodo, ruta, _token_servicio(forzar=True), cuerpo, params)
    return status, datos
