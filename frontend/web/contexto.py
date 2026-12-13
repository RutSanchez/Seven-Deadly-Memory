"""Datos disponibles en todas las plantillas: usuario de la sesión y preferencias de audio."""

AUDIO_POR_DEFECTO = {
    "musica_activada": True,
    "efectos_activados": True,
    "volumen_musica": 25,
    "volumen_efectos": 65,
}


def sesion(request):
    s = getattr(request, "session", None)
    usuario = s.get("usuario") if s is not None else None
    audio = dict(AUDIO_POR_DEFECTO)
    if usuario and s.get("audio"):
        audio.update(s["audio"])
    return {"usuario": usuario, "audio": audio, "audio_guardable": bool(usuario)}
