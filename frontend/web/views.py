"""Vistas del frontend. No hay lógica de juego aquí: el servidor (backend) decide todo."""
import json

from django.conf import settings
from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from . import api
from .decoradores import login_requerido, login_requerido_json, publica_con_api

NIVELES = ("facil", "normal", "dificil")


# ------------------------------------------------------------------ utilidades
def _iniciar_sesion(request, datos):
    """Guarda los JWT y los datos del usuario en la sesión del SERVIDOR (cookie HttpOnly)."""
    request.session.cycle_key()  # evita la fijación de sesión
    request.session["tokens"] = {"access": datos["access"], "refresh": datos["refresh"]}
    request.session["usuario"] = {"username": datos["usuario"]["username"], "email": datos["usuario"]["email"]}
    request.session["audio"] = datos.get("preferencias_audio") or {}


def _destino_seguro(request, valor):
    if valor and url_has_allowed_host_and_scheme(valor, allowed_hosts={request.get_host()}):
        return valor
    return "/jugar/"


def _json(status, datos):
    return JsonResponse(datos, status=status, safe=False)


# ------------------------------------------------------------------ públicas
def inicio(request):
    return render(request, "web/inicio.html")


def instrucciones(request):
    """La tabla de niveles se lee de la API (única fuente de verdad); si no responde, se omite."""
    try:
        status, datos = api.como_servicio("GET", "niveles/")
        niveles = datos.get("niveles", []) if status == 200 else []
    except api.ApiError:
        niveles = []
    return render(request, "web/instrucciones.html", {"niveles": niveles})


@require_GET
def salud(request):
    """Comprobación de salud del frontend. Con ?profundo=1 también verifica Nginx → backend → base."""
    cuerpo = {"ok": True, "frontend": "ok"}
    status = 200
    if request.GET.get("profundo"):
        try:
            st, datos = api.anonimo("GET", "salud/")
            cuerpo["api"] = "ok" if st == 200 else "error"
            if st != 200:
                cuerpo["ok"], status = False, 503
        except api.ApiError:
            cuerpo["api"], cuerpo["ok"], status = "sin respuesta", False, 503
    return JsonResponse(cuerpo, status=status)


@require_GET
@publica_con_api
def clasificacion(request):
    nivel = request.GET.get("nivel", "facil")
    if nivel not in NIVELES:
        nivel = "facil"
    status, datos = api.como_servicio("GET", "clasificacion/", params={"nivel": nivel})
    if status != 200:
        raise api.ApiError(503, "La clasificación no está disponible por ahora.")
    return render(request, "web/clasificacion.html", {"nivel": nivel, "datos": datos["niveles"][0], "niveles": NIVELES})


# ------------------------------------------------------------------ cuentas
def registro(request):
    if request.session.get("tokens"):
        return redirect("/jugar/")
    errores, valores = {}, {}
    if request.method == "POST":
        valores = {k: request.POST.get(k, "").strip() for k in ("username", "email")}
        cuerpo = {**valores, "password": request.POST.get("password", ""), "password2": request.POST.get("password2", "")}
        try:
            status, datos = api.anonimo("POST", "auth/registro/", cuerpo=cuerpo)
        except api.ApiError as e:
            messages.error(request, e.mensaje)
        else:
            if status == 201:
                _iniciar_sesion(request, datos)
                messages.success(request, "¡Tu cuenta se creó correctamente! Ya puedes jugar.")
                return redirect("/jugar/")
            errores = datos.get("campos") or {"general": [datos.get("error", "No se pudo crear la cuenta.")]}
    return render(request, "web/registro.html", {"errores": errores, "valores": valores})


def iniciar_sesion(request):
    if request.session.get("tokens"):
        return redirect("/jugar/")
    siguiente = request.POST.get("siguiente") or request.GET.get("siguiente", "")
    error = None
    if request.method == "POST":
        try:
            status, datos = api.anonimo(
                "POST",
                "auth/login/",
                cuerpo={"username": request.POST.get("username", "").strip(), "password": request.POST.get("password", "")},
            )
        except api.ApiError as e:
            error = e.mensaje
        else:
            # La cuenta de servicio es solo para el frontend: nunca inicia sesión como jugador.
            if status == 200 and not datos["usuario"].get("servicio"):
                _iniciar_sesion(request, datos)
                messages.success(request, "¡Bienvenido de nuevo!")
                return redirect(_destino_seguro(request, siguiente))
            error = "Usuario o contraseña incorrectos."
    return render(request, "web/login.html", {"error": error, "siguiente": siguiente})


@require_POST
def cerrar_sesion(request):
    tokens = request.session.get("tokens")
    if tokens:
        try:  # invalida el refresh token en el backend (si no responde, igual se cierra aquí)
            api.anonimo("POST", "auth/logout/", cuerpo={"refresh": tokens["refresh"]})
        except api.ApiError:
            pass
    request.session.flush()
    messages.success(request, "Has cerrado sesión correctamente.")
    return redirect("/cuentas/login/")


# ------------------------------------------------------------------ juego
@require_GET
@login_requerido
def jugar(request):
    _, niveles = api.como_usuario(request, "GET", "niveles/")
    _, en_curso = api.como_usuario(request, "GET", "partidas/en-curso/")
    return render(request, "web/jugar.html", {"niveles": niveles.get("niveles", []), "en_curso": en_curso.get("partida")})


@require_POST
@login_requerido
def nueva_partida(request):
    cuerpo = {"nivel": request.POST.get("nivel"), "confirmar": request.POST.get("confirmar") == "1"}
    status, datos = api.como_usuario(request, "POST", "partidas/nueva/", cuerpo=cuerpo)
    if status == 201:
        return redirect(f"/partidas/{datos['id']}/")
    if status == 409 and datos.get("requiere_confirmacion"):
        return render(request, "web/confirmar_nueva.html", {"nivel": cuerpo["nivel"], "en_curso": datos["partida_en_curso"]})
    messages.error(request, datos.get("error", "No se pudo crear la partida."))
    return redirect("/jugar/")


def _estado_o_404(request, pk):
    status, datos = api.como_usuario(request, "GET", f"partidas/{pk}/estado/")
    if status == 404:
        raise Http404()  # partida ajena o inexistente
    if status != 200:
        raise api.ApiError(status, datos.get("error", "No se pudo cargar la partida."))
    return datos


@require_GET
@login_requerido
def pagina_partida(request, pk):
    estado = _estado_o_404(request, pk)
    if estado["estado"] != "EN_CURSO":
        return redirect(f"/partidas/{pk}/resultado/")
    return render(request, "web/partida.html", {"p": estado, "pk": str(pk)})


@require_GET
@login_requerido
def resultado(request, pk):
    estado = _estado_o_404(request, pk)
    if estado["estado"] == "EN_CURSO":
        return redirect(f"/partidas/{pk}/")
    tablero = estado.get("tablero", [])
    cols = estado["columnas"]
    emparejadas = {c["pos"] for c in estado["emparejadas"]}
    celdas = [{"simbolo": s, "ok": i in emparejadas} for i, s in enumerate(tablero)]
    return render(request, "web/resultado.html", {"p": estado, "celdas": celdas, "cols": cols, "pk": str(pk)})


# ------------------------------------------------------------------ perfil, historial, audio
@require_GET
@login_requerido
def perfil(request):
    _, datos = api.como_usuario(request, "GET", "perfil/")
    return render(request, "web/perfil.html", {"d": datos})


@require_GET
@login_requerido
def historial(request):
    pagina = request.GET.get("pagina", "1")
    _, datos = api.como_usuario(request, "GET", "historial/", params={"pagina": pagina})
    return render(request, "web/historial.html", {"d": datos})


@require_POST
@login_requerido_json
def guardar_audio(request):
    try:
        cuerpo = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError):
        return _json(400, {"ok": False, "error": "Solicitud no válida."})
    permitido = ("musica_activada", "efectos_activados", "volumen_musica", "volumen_efectos")
    cuerpo = {k: cuerpo[k] for k in permitido if isinstance(cuerpo, dict) and k in cuerpo}
    status, datos = api.como_usuario(request, "PUT", "preferencias-audio/", cuerpo=cuerpo)
    if status == 200:
        request.session["audio"] = datos["preferencias"]
    return _json(status, datos)


# ------------------------------------------------------------------ proxys JSON del juego
# El navegador solo habla con el frontend (mismo origen). Aquí se añade el JWT de la sesión.
@require_GET
@login_requerido_json
def api_estado(request, pk):
    status, datos = api.como_usuario(request, "GET", f"partidas/{pk}/estado/")
    return _json(status, datos)


@require_POST
@login_requerido_json
def api_accion(request, pk):
    try:
        cuerpo = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError):
        return _json(400, {"ok": False, "error": "JSON no válido."})
    if not isinstance(cuerpo, dict):
        return _json(400, {"ok": False, "error": "JSON no válido."})
    cuerpo = {k: cuerpo.get(k) for k in ("seq", "tipo", "pos")}
    status, datos = api.como_usuario(request, "POST", f"partidas/{pk}/accion/", cuerpo=cuerpo)
    return _json(status, datos)


@require_POST
@login_requerido_json
def api_abandonar(request, pk):
    status, datos = api.como_usuario(request, "POST", f"partidas/{pk}/abandonar/")
    return _json(status, datos)


# ------------------------------------------------------------------ errores
def error_404(request, exception=None):
    return render(request, "web/404.html", status=404)


def error_500(request):
    return render(request, "web/500.html", status=500)
