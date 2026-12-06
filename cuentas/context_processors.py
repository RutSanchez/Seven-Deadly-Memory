from .models import PreferenciasAudio

def preferencias_audio(request):
    """Comparte preferencias de audio con las plantillas para usuarios autenticados."""
    if not request.user.is_authenticated:
        return {"preferencias_audio": None}
    preferencias, _ = PreferenciasAudio.objects.get_or_create(usuario=request.user)
    return {"preferencias_audio": preferencias}
