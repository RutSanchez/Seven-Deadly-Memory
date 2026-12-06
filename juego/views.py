
import json
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.db import connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .niveles import NIVELES
from cuentas.models import PreferenciasAudio

from .models import Partida
from .servicios import (
    ConfirmacionRequerida,
    ErrorJuego,
    abandonar,
    aplicar_accion,
    cerrar_por_tiempo,
    crear_partida,
    estado_publico,
)


def api_login_required(vista):
    """Como login_required, pero responde 401 en JSON (es una API)."""
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {"ok": False, "error": "Debes iniciar sesión."},
                status=401
            )
        return vista(request, *args, **kwargs)

    return envoltura


def _partida_del_usuario(request, pk):
    """Una partida ajena responde 404 en formato JSON."""
    try:
        return Partida.objects.get(pk=pk, usuario=request.user)
    except Partida.DoesNotExist:
        return None


def _leer_json(request):
    try:
        datos = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError):
        return None

    return datos if isinstance(datos, dict) else None


@require_POST
@api_login_required
def nueva(request):
    if request.content_type == "application/json":
        datos = _leer_json(request)

        if datos is None:
            return JsonResponse(
                {"ok": False, "error": "JSON no válido."},
                status=400
            )
    else:
        datos = request.POST

    confirmar = str(datos.get("confirmar", "")).lower() in (
        "1", "true", "si", "sí", "on"
    )

    try:
        partida = crear_partida(
            request.user,
            datos.get("nivel"),
            confirmar=confirmar
        )

    except ConfirmacionRequerida as e:
        return JsonResponse(
            {
                "ok": False,
                "requiere_confirmacion": True,
                "partida_en_curso": str(e.partida_id),
                "error": (
                    "Ya tienes una partida en curso. "
                    "Si continúas, quedará abandonada."
                ),
            },
            status=409,
        )

    except ErrorJuego as e:
        return JsonResponse(
            {"ok": False, "error": e.mensaje},
            status=e.codigo
        )

    if request.content_type != "application/json":
        return redirect("juego:pagina", pk=partida.id)

    return JsonResponse(
        {
            "ok": True,
            "id": str(partida.id),
            "url": f"/partidas/{partida.id}/"
        },
        status=201
    )


@require_GET
@api_login_required
def estado(request, pk):
    partida = _partida_del_usuario(request, pk)

    if partida is None:
        return JsonResponse(
            {"ok": False, "error": "Partida no encontrada."},
            status=404
        )

    cerrar_por_tiempo(partida)

    return JsonResponse(estado_publico(partida))


@require_POST
@api_login_required
def accion(request, pk):
    partida = _partida_del_usuario(request, pk)

    if partida is None:
        return JsonResponse(
            {"ok": False, "error": "Partida no encontrada."},
            status=404
        )

    datos = _leer_json(request)

    if datos is None:
        return JsonResponse(
            {"ok": False, "error": "JSON no válido."},
            status=400
        )

    seq = datos.get("seq")

    if (
        not isinstance(seq, int)
        or isinstance(seq, bool)
        or not 1 <= seq <= 10**9
    ):
        return JsonResponse(
            {"ok": False, "error": "Número de secuencia no válido."},
            status=400
        )

    codigo, cuerpo = aplicar_accion(
        partida,
        seq,
        datos.get("tipo"),
        datos.get("pos")
    )

    return JsonResponse(cuerpo, status=codigo)


@require_POST
@api_login_required
def abandonar_vista(request, pk):
    partida = _partida_del_usuario(request, pk)

    if partida is None:
        return JsonResponse(
            {"ok": False, "error": "Partida no encontrada."},
            status=404
        )

    try:
        partida = abandonar(partida)

    except ErrorJuego as e:
        partida.refresh_from_db()

        return JsonResponse(
            {
                "ok": False,
                "error": e.mensaje,
                "partida": estado_publico(partida)
            },
            status=e.codigo
        )

    return JsonResponse(
        {"ok": True, "partida": estado_publico(partida)}
    )


@require_GET
def salud(request):
    """Responde 200 si la base de datos responde (para monitoreo)."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()

    except Exception:
        return JsonResponse(
            {"ok": False, "base_de_datos": "sin respuesta"},
            status=503
        )

    return JsonResponse(
        {"ok": True, "base_de_datos": "ok"}
    )


@login_required
def pagina_partida(request, pk):
    partida = get_object_or_404(
        Partida,
        pk=pk,
        usuario=request.user
    )

    nivel = NIVELES[partida.dificultad]

    return render(
        request,
        "juego/partida.html",
        {
            "partida": partida,
            "nivel": nivel,
            "preferencias_audio": PreferenciasAudio.objects.get_or_create(usuario=request.user)[0],
        }
    )


@login_required
def resultado(request, pk):
    partida = get_object_or_404(
        Partida,
        pk=pk,
        usuario=request.user
    )

    if partida.estado == "EN_CURSO":
        return redirect("juego:pagina", pk=partida.id)

    return render(
        request,
        "juego/resultado.html",
        {
            "partida": partida,
            "nivel": NIVELES[partida.dificultad],
            "preferencias_audio": PreferenciasAudio.objects.get_or_create(usuario=request.user)[0],
        }
    )
