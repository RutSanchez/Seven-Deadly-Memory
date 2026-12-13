from django.db.models import Avg, Count, Max, Q
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from juego.models import Dificultad, Estado, Partida
from juego.servicios import cerrar_vencidas

from .models import PreferenciasAudio
from .permisos import EsJugador
from .serializers import (
    LoginSerializer,
    PreferenciasSerializer,
    RegistroSerializer,
    datos_preferencias,
    datos_usuario,
)


def _tokens(usuario):
    refresh = RefreshToken.for_user(usuario)
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


@api_view(["POST"])
@permission_classes([AllowAny])
def registro(request):
    """Crea la cuenta (validadores de contraseña de Django) y devuelve los JWT."""
    s = RegistroSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    usuario = s.save()
    p, _ = PreferenciasAudio.objects.get_or_create(usuario=usuario)
    return Response(
        {
            "ok": True,
            "usuario": datos_usuario(usuario),
            "preferencias_audio": datos_preferencias(p),
            **_tokens(usuario),
        },
        status=status.HTTP_201_CREATED,
    )


class Login(TokenObtainPairView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = LoginSerializer


class Refrescar(TokenRefreshView):
    permission_classes = [AllowAny]
    authentication_classes = []


@api_view(["POST"])
@permission_classes([AllowAny])
def logout(request):
    """Invalida el refresh token (lista negra). Es idempotente."""
    token = request.data.get("refresh") if isinstance(request.data, dict) else None
    if token:
        try:
            RefreshToken(token).blacklist()
        except TokenError:
            pass  # ya vencido o ya invalidado: el resultado buscado se cumple
    return Response({"ok": True})


@api_view(["GET"])
def yo(request):
    datos = {"ok": True, "usuario": datos_usuario(request.user)}
    if not datos["usuario"]["servicio"]:
        p, _ = PreferenciasAudio.objects.get_or_create(usuario=request.user)
        datos["preferencias_audio"] = datos_preferencias(p)
    return Response(datos)


@api_view(["GET", "PUT", "PATCH"])
@permission_classes([EsJugador])
def preferencias_audio(request):
    p, _ = PreferenciasAudio.objects.get_or_create(usuario=request.user)
    if request.method != "GET":
        s = PreferenciasSerializer(p, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        p.refresh_from_db()
    return Response({"ok": True, "preferencias": datos_preferencias(p)})


@api_view(["GET"])
@permission_classes([EsJugador])
def perfil(request):
    """Estadísticas personales: partidas jugadas, ganadas, perdidas, % y mejor puntaje por nivel."""
    cerrar_vencidas(request.user)
    partidas = Partida.objects.filter(usuario=request.user).exclude(estado=Estado.EN_CURSO)
    ganadas_q = Q(estado=Estado.GANADA)

    total = partidas.count()
    ganadas = partidas.filter(ganadas_q).count()
    # ABANDONADA cuenta como derrota en las estadísticas (guía, sección 4.4).
    perdidas = total - ganadas
    agregados = partidas.filter(ganadas_q).aggregate(mejor=Max("puntaje"), prom=Avg("duracion_segundos"))

    niveles = []
    for codigo, nombre in Dificultad.choices:
        d = partidas.filter(dificultad=codigo).aggregate(
            jugadas=Count("id"),
            ganadas=Count("id", filter=ganadas_q),
            mejor=Max("puntaje", filter=ganadas_q),
            promedio=Avg("duracion_segundos", filter=ganadas_q),
        )
        niveles.append(
            {
                "codigo": codigo,
                "nombre": nombre,
                "jugadas": d["jugadas"],
                "ganadas": d["ganadas"],
                "mejor_puntaje": d["mejor"] or 0,
                "tiempo_promedio": round(d["promedio"], 1) if d["promedio"] is not None else None,
            }
        )

    return Response(
        {
            "ok": True,
            "usuario": datos_usuario(request.user),
            "jugadas": total,
            "ganadas": ganadas,
            "perdidas": perdidas,
            "porcentaje_victorias": round(ganadas / total * 100, 1) if total else 0,
            "mejor_puntaje": agregados["mejor"] or 0,
            "tiempo_promedio": round(agregados["prom"], 1) if agregados["prom"] is not None else None,
            "niveles": niveles,
        }
    )
