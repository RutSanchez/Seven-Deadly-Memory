from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.db.models import Count, Q, Max, Avg
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_POST
import json

from .models import PreferenciasAudio

from juego.models import Partida
from .forms import RegistroForm


def registro(request):
    if request.user.is_authenticated:
        return redirect("cuentas:inicio")

    if request.method == "POST":
        formulario = RegistroForm(request.POST)

        if formulario.is_valid():
            usuario = formulario.save()
            login(request, usuario)
            messages.success(request, "¡Tu cuenta se creó correctamente!")
            return redirect("cuentas:inicio")
    else:
        formulario = RegistroForm()

    return render(request, "cuentas/registro.html", {"formulario": formulario})


def iniciar_sesion(request):
    if request.user.is_authenticated:
        return redirect("cuentas:inicio")

    if request.method == "POST":
        formulario = AuthenticationForm(request, data=request.POST)

        if formulario.is_valid():
            usuario = formulario.get_user()
            login(request, usuario)
            messages.success(request, "¡Bienvenido de nuevo!")
            return redirect("cuentas:inicio")
    else:
        formulario = AuthenticationForm()

    return render(request, "cuentas/login.html", {"formulario": formulario})


def obtener_preferencias_audio(usuario):
    preferencias, _ = PreferenciasAudio.objects.get_or_create(usuario=usuario)
    return preferencias


@login_required
@login_required
def inicio(request):
    preferencias_audio = obtener_preferencias_audio(request.user)
    return render(request, "cuentas/inicio.html", {"preferencias_audio": preferencias_audio})


@login_required
def perfil(request):
    preferencias_audio = obtener_preferencias_audio(request.user)
    partidas = Partida.objects.filter(usuario=request.user)

    total = partidas.count()
    ganadas = partidas.filter(estado="GANADA").count()
    perdidas = partidas.filter(
        estado__in=["PERDIDA", "TIEMPO_AGOTADO"]
    ).count()

    porcentaje = round(ganadas / total * 100, 2) if total else 0

    mejor_puntaje = (
        partidas.filter(estado="GANADA")
        .aggregate(mejor=Max("puntaje"))["mejor"] or 0
    )

    duracion_promedio = (
        partidas.filter(estado="GANADA")
        .aggregate(promedio=Avg("duracion_segundos"))["promedio"]
    )

    estadisticas_nivel = []

    for codigo, nombre in Partida._meta.get_field("dificultad").choices:
        datos = partidas.filter(dificultad=codigo).aggregate(
            jugadas=Count("id"),
            ganadas=Count("id", filter=Q(estado="GANADA")),
            mejor=Max("puntaje", filter=Q(estado="GANADA")),
            promedio=Avg("duracion_segundos", filter=Q(estado="GANADA")),
        )

        estadisticas_nivel.append({
            "codigo": codigo,
            "nivel": nombre,
            "jugadas": datos["jugadas"],
            "ganadas": datos["ganadas"],
            "mejor": datos["mejor"] or 0,
            "duracion_promedio": datos["promedio"],
        })

    paginador = Paginator(
        partidas.order_by("-inicio_servidor"),
        10
    )
    historial = paginador.get_page(request.GET.get("pagina"))

    return render(
        request,
        "cuentas/perfil.html",
        {
            "total": total,
            "ganadas": ganadas,
            "perdidas": perdidas,
            "porcentaje": porcentaje,
            "mejor_puntaje": mejor_puntaje,
            "duracion_promedio": duracion_promedio,
            "estadisticas_nivel": estadisticas_nivel,
            "historial": historial,
            "preferencias_audio": preferencias_audio,
        }
    )


@require_POST
def cerrar_sesion(request):
    logout(request)
    messages.success(request, "Has cerrado sesión correctamente.")
    return redirect("cuentas:login")


@login_required
@require_POST
def guardar_preferencias_audio(request):
    try:
        datos = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Solicitud no válida."}, status=400)

    preferencias = obtener_preferencias_audio(request.user)
    for campo in ("musica_activada", "efectos_activados"):
        if campo in datos:
            if not isinstance(datos[campo], bool):
                return JsonResponse({"ok": False, "error": "Valor de audio no válido."}, status=400)
            setattr(preferencias, campo, datos[campo])

    for campo in ("volumen_musica", "volumen_efectos"):
        if campo in datos:
            valor = datos[campo]
            if not isinstance(valor, int) or isinstance(valor, bool) or not 0 <= valor <= 100:
                return JsonResponse({"ok": False, "error": "El volumen debe estar entre 0 y 100."}, status=400)
            setattr(preferencias, campo, valor)

    preferencias.save()
    return JsonResponse({
        "ok": True,
        "preferencias": {
            "musica_activada": preferencias.musica_activada,
            "efectos_activados": preferencias.efectos_activados,
            "volumen_musica": preferencias.volumen_musica,
            "volumen_efectos": preferencias.volumen_efectos,
        },
    })
