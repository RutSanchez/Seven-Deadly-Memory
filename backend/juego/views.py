"""Endpoints JSON del juego. El navegador propone; los servicios de `servicios.py` deciden."""
from django.core.paginator import EmptyPage, Paginator
from django.db import connection
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from cuentas.permisos import EsJugador

from .models import Dificultad, Estado, Partida
from .niveles import NIVELES
from .servicios import (
    ConfirmacionRequerida,
    ErrorJuego,
    abandonar,
    aplicar_accion,
    cerrar_por_tiempo,
    cerrar_vencidas,
    crear_partida,
    estado_publico,
)

ESTADOS_NOMBRE = dict(Estado.choices)
NIVELES_NOMBRE = dict(Dificultad.choices)


def _error(mensaje, codigo, **extra):
    return Response({"ok": False, "error": mensaje, **extra}, status=codigo)


def _partida_del_usuario(request, pk):
    """Una partida ajena responde 404 (nunca se revela que existe)."""
    return Partida.objects.filter(pk=pk, usuario=request.user).first()


def _cuerpo(request):
    return request.data if isinstance(request.data, dict) else {}


# ------------------------------------------------------------------ públicos / catálogo

@api_view(["GET"])
@permission_classes([AllowAny])
def salud(request):
    """Responde 200 si la base de datos responde (monitoreo y healthcheck)."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return Response({"ok": False, "base_de_datos": "sin respuesta"}, status=503)
    return Response({"ok": True, "base_de_datos": "ok"})


@api_view(["GET"])
def niveles(request):
    """Catálogo de niveles: es la única fuente de verdad que ve el frontend."""
    return Response(
        {
            "ok": True,
            "niveles": [
                {
                    "codigo": n.clave,
                    "nombre": n.nombre,
                    "filas": n.filas,
                    "columnas": n.columnas,
                    "parejas": n.parejas,
                    "limite_segundos": n.limite_segundos,
                    "fallos_permitidos": n.fallos_permitidos,
                    "vista_previa": n.vista_previa,
                    "tiempo_muestra": n.tiempo_muestra,
                    "multiplicador": n.multiplicador,
                }
                for n in NIVELES.values()
            ],
        }
    )


@api_view(["GET"])
def clasificacion(request):
    """Top 10 por dificultad: solo victorias, un resultado (el mejor) por jugador.

    Desempate: mayor puntaje, menor duración y, por último, fecha más antigua.
    """
    cerrar_vencidas()
    nivel = request.query_params.get("nivel")
    if nivel and nivel not in NIVELES:
        return _error("Nivel no válido.", 400)

    resultado = []
    for codigo, nombre in Dificultad.choices:
        if nivel and codigo != nivel:
            continue
        partidas = (
            Partida.objects.filter(
                dificultad=codigo, estado=Estado.GANADA, puntaje__gt=0, duracion_segundos__isnull=False
            )
            .select_related("usuario")
            .order_by("-puntaje", "duracion_segundos", "fin_servidor", "inicio_servidor")
        )
        mejores = {}
        for p in partidas.iterator():
            if p.usuario_id not in mejores:
                mejores[p.usuario_id] = {
                    "usuario": p.usuario.username,
                    "puntaje": p.puntaje,
                    "duracion_segundos": p.duracion_segundos,
                    "fecha": (p.fin_servidor or p.inicio_servidor).isoformat(),
                }
                if len(mejores) == 10:
                    break
        resultado.append(
            {"codigo": codigo, "nombre": nombre, "jugadores": list(mejores.values())}
        )
    return Response({"ok": True, "niveles": resultado})


# ------------------------------------------------------------------ partidas

@api_view(["POST"])
@permission_classes([EsJugador])
def nueva(request):
    datos = _cuerpo(request)
    confirmar = str(datos.get("confirmar", "")).lower() in ("1", "true", "si", "sí", "on")
    try:
        partida = crear_partida(request.user, datos.get("nivel"), confirmar=confirmar)
    except ConfirmacionRequerida as e:
        return _error(
            "Ya tienes una partida en curso. Si continúas, quedará abandonada.",
            409,
            requiere_confirmacion=True,
            partida_en_curso=str(e.partida_id),
        )
    except ErrorJuego as e:
        return _error(e.mensaje, e.codigo)
    return Response({"ok": True, "id": str(partida.id)}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([EsJugador])
def en_curso(request):
    """¿Tiene el jugador una partida activa? (para ofrecer 'Continuar')."""
    cerrar_vencidas(request.user)
    p = Partida.objects.filter(usuario=request.user, estado=Estado.EN_CURSO).first()
    return Response(
        {
            "ok": True,
            "partida": {"id": str(p.id), "dificultad": p.dificultad,
                        "dificultad_nombre": NIVELES_NOMBRE[p.dificultad]} if p else None,
        }
    )


@api_view(["GET"])
@permission_classes([EsJugador])
def estado(request, pk):
    partida = _partida_del_usuario(request, pk)
    if partida is None:
        return _error("Partida no encontrada.", 404)
    cerrar_por_tiempo(partida)  # cierre perezoso
    return Response(estado_publico(partida))


@api_view(["POST"])
@permission_classes([EsJugador])
def accion(request, pk):
    partida = _partida_del_usuario(request, pk)
    if partida is None:
        return _error("Partida no encontrada.", 404)
    if not isinstance(request.data, dict):
        return _error("JSON no válido.", 400)
    datos = request.data
    seq = datos.get("seq")
    if not isinstance(seq, int) or isinstance(seq, bool) or not 1 <= seq <= 10**9:
        return _error("Número de secuencia no válido.", 400)
    codigo, cuerpo = aplicar_accion(partida, seq, datos.get("tipo"), datos.get("pos"))
    return Response(cuerpo, status=codigo)


@api_view(["POST"])
@permission_classes([EsJugador])
def abandonar_vista(request, pk):
    partida = _partida_del_usuario(request, pk)
    if partida is None:
        return _error("Partida no encontrada.", 404)
    try:
        partida = abandonar(partida)
    except ErrorJuego as e:
        partida.refresh_from_db()
        return _error(e.mensaje, e.codigo, partida=estado_publico(partida))
    return Response({"ok": True, "partida": estado_publico(partida)})


@api_view(["GET"])
@permission_classes([EsJugador])
def historial(request):
    """Historial paginado (10 por página) de las partidas del jugador."""
    cerrar_vencidas(request.user)
    consulta = Partida.objects.filter(usuario=request.user).order_by("-inicio_servidor")
    paginador = Paginator(consulta, 10)
    try:
        numero = int(request.query_params.get("pagina", 1))
    except ValueError:
        numero = 1
    try:
        pagina = paginador.page(max(1, numero))
    except EmptyPage:
        pagina = paginador.page(paginador.num_pages)
    return Response(
        {
            "ok": True,
            "pagina": pagina.number,
            "paginas": paginador.num_pages,
            "total": paginador.count,
            "hay_anterior": pagina.has_previous(),
            "hay_siguiente": pagina.has_next(),
            "partidas": [
                {
                    "id": str(p.id),
                    "fecha": p.inicio_servidor.isoformat(),
                    "dificultad": p.dificultad,
                    "dificultad_nombre": NIVELES_NOMBRE[p.dificultad],
                    "estado": p.estado,
                    "estado_nombre": ESTADOS_NOMBRE[p.estado],
                    "duracion_segundos": p.duracion_segundos,
                    "puntaje": p.puntaje,
                    "errores": p.errores,
                    "movimientos": p.movimientos,
                }
                for p in pagina.object_list
            ],
        }
    )
