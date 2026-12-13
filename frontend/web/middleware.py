"""Cabeceras de seguridad extra: política de contenido estricta (sin scripts ni estilos en línea)."""

CSP = (
    "default-src 'self'; img-src 'self' data:; script-src 'self'; style-src 'self'; "
    "connect-src 'self'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)


class CabecerasSeguridad:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        respuesta = self.get_response(request)
        respuesta.setdefault("Content-Security-Policy", CSP)
        respuesta.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return respuesta
