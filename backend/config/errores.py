"""Formato único de error para toda la API: {"ok": false, "error": "...", "campos": {...}}."""
from rest_framework.views import exception_handler


def manejador_excepciones(exc, context):
    respuesta = exception_handler(exc, context)
    if respuesta is None:
        return None

    datos = respuesta.data
    if isinstance(datos, dict) and "detail" in datos:
        respuesta.data = {"ok": False, "error": str(datos["detail"])}
    elif isinstance(datos, dict):
        respuesta.data = {"ok": False, "error": "Datos no válidos.", "campos": datos}
    else:
        respuesta.data = {"ok": False, "error": "Solicitud no válida.", "campos": datos}
    return respuesta
