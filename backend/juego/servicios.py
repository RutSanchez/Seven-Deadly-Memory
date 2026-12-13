"""Reglas del juego en el servidor. El navegador propone; este módulo decide."""
import secrets
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from .logica import barajar, calcular_puntaje
from .models import Estado, Movimiento, Partida
from .niveles import NIVELES

TOLERANCIA_SEGUNDOS = 2  # latencia: se aceptan jugadas hasta 2 s después del límite


class ErrorJuego(Exception):
    def __init__(self, mensaje, codigo=400):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.codigo = codigo


class ConfirmacionRequerida(Exception):
    def __init__(self, partida_id):
        super().__init__("Ya tienes una partida en curso.")
        self.partida_id = partida_id


# ---------------------------------------------------------------- tiempo

def segundos_transcurridos(p, ahora=None):
    ahora = ahora or timezone.now()
    return (ahora - p.inicio_servidor).total_seconds()


def segundos_restantes(p, ahora=None):
    return max(0.0, p.limite_segundos - segundos_transcurridos(p, ahora))


def _fijar_final(p, estado, fin, puntaje=0):
    """Asigna los campos del cierre (no guarda)."""
    p.estado = estado
    p.fin_servidor = fin
    p.duracion_segundos = round((fin - p.inicio_servidor).total_seconds(), 2)
    p.puntaje = puntaje
    p.version += 1


def cerrar_por_tiempo(p, ahora=None):
    """Cierre perezoso: si ya pasó el límite (más la tolerancia) marca TIEMPO_AGOTADO.

    El UPDATE condicional (estado=EN_CURSO) hace que solo una transición ocurra,
    aunque dos peticiones lleguen al mismo tiempo.
    """
    ahora = ahora or timezone.now()
    if p.estado != Estado.EN_CURSO:
        return False
    if segundos_transcurridos(p, ahora) <= p.limite_segundos + TOLERANCIA_SEGUNDOS:
        return False
    fin = p.inicio_servidor + timedelta(seconds=p.limite_segundos)
    duracion = round((fin - p.inicio_servidor).total_seconds(), 2)
    Partida.objects.filter(pk=p.pk, estado=Estado.EN_CURSO).update(
        estado=Estado.TIEMPO_AGOTADO,
        fin_servidor=fin,
        duracion_segundos=duracion,
        puntaje=0,
        version=p.version + 1,
    )
    p.refresh_from_db()
    return True


def cerrar_vencidas(usuario=None):
    """Cierra todas las partidas vencidas (la usa también el comando de mantenimiento)."""
    consulta = Partida.objects.filter(estado=Estado.EN_CURSO)
    if usuario is not None:
        consulta = consulta.filter(usuario=usuario)
    return sum(1 for p in consulta if cerrar_por_tiempo(p))


# ---------------------------------------------------------------- crear y abandonar

def crear_partida(usuario, dificultad, confirmar=False):
    if dificultad not in NIVELES:
        raise ErrorJuego("Dificultad no válida.")
    nivel = NIVELES[dificultad]
    with transaction.atomic():
        en_curso = list(
            Partida.objects.select_for_update().filter(usuario=usuario, estado=Estado.EN_CURSO)
        )
        for p in en_curso:
            cerrar_por_tiempo(p)
        vigentes = [p for p in en_curso if p.estado == Estado.EN_CURSO]
        if vigentes and not confirmar:
            raise ConfirmacionRequerida(vigentes[0].id)
        ahora = timezone.now()
        for p in vigentes:  # la anterior pasa a ABANDONADA
            _fijar_final(p, Estado.ABANDONADA, ahora, 0)
            p.save()
        try:
            with transaction.atomic():
                return Partida.objects.create(
                    usuario=usuario,
                    dificultad=dificultad,
                    limite_segundos=nivel.limite_segundos,
                    semilla=secrets.token_hex(8),
                    estado_juego={
                        "orden": barajar(nivel.parejas),
                        "emparejadas": [],
                        "visibles": [],
                        "bloqueo_hasta": None,
                    },
                )
        except IntegrityError:  # dos peticiones simultáneas del mismo usuario
            raise ErrorJuego("Ya tienes una partida en curso.", 409)


def abandonar(partida):
    """Idempotente: solo una transición desde EN_CURSO."""
    with transaction.atomic():
        p = Partida.objects.select_for_update().get(pk=partida.pk)
        cerrar_por_tiempo(p)
        if p.estado == Estado.EN_CURSO:
            _fijar_final(p, Estado.ABANDONADA, timezone.now(), 0)
            p.save()
        elif p.estado != Estado.ABANDONADA:
            raise ErrorJuego("La partida ya terminó.", 409)
    return p


# ---------------------------------------------------------------- estado público

def estado_publico(p, ahora=None):
    """Lo único que el navegador puede ver. Nunca incluye el orden completo mientras se juega."""
    ahora = ahora or timezone.now()
    nivel = NIVELES[p.dificultad]
    g = p.estado_juego
    orden = g["orden"]
    en_curso = p.estado == Estado.EN_CURSO
    transcurrido = segundos_transcurridos(p, ahora)

    bloqueo = g.get("bloqueo_hasta")
    datos = {
        "id": str(p.id),
        "dificultad": p.dificultad,
        "dificultad_nombre": nivel.nombre,
        "estado": p.estado,
        "en_curso": en_curso,
        "filas": nivel.filas,
        "columnas": nivel.columnas,
        "total_cartas": nivel.total_cartas,
        "limite_segundos": p.limite_segundos,
        "segundos_restantes": round(segundos_restantes(p, ahora), 2) if en_curso else 0,
        "gracia": bool(en_curso and transcurrido > p.limite_segundos),
        "errores": p.errores,
        "errores_max": nivel.fallos_permitidos,
        "movimientos": p.movimientos,
        "parejas_encontradas": len(g["emparejadas"]) // 2,
        "parejas_total": nivel.parejas,
        "emparejadas": [{"pos": i, "simbolo": orden[i]} for i in sorted(g["emparejadas"])],
        "visibles": [{"pos": i, "simbolo": orden[i]} for i in g["visibles"]],
        "tiempo_muestra": nivel.tiempo_muestra,
        "bloqueo_segundos": round(max(0.0, bloqueo - ahora.timestamp()), 2) if bloqueo else 0,
    }
    if en_curso:
        # Vista previa: solo durante los primeros segundos (decide el reloj del servidor).
        if nivel.vista_previa and transcurrido < nivel.vista_previa:
            datos["vista_previa"] = {
                "segundos": round(nivel.vista_previa - transcurrido, 2),
                "tablero": list(orden),
            }
    else:
        # Partida terminada: ya no hay nada que proteger; se muestran todas las cartas.
        datos["tablero"] = list(orden)
        datos["puntaje"] = p.puntaje
        datos["duracion_segundos"] = p.duracion_segundos
    return datos


# ---------------------------------------------------------------- jugadas

def aplicar_accion(partida, seq, tipo, pos):
    """Procesa una jugada. Devuelve (codigo_http, cuerpo_json).

    - Misma `seq` dos veces -> misma respuesta, sin aplicar de nuevo.
    - Jugadas con error de validación se guardan como no aceptadas.
    - Tras el final de la partida: 409.
    """
    with transaction.atomic():
        p = Partida.objects.select_for_update().get(pk=partida.pk)

        previo = p.jugadas.filter(numero=seq).first()
        if previo:
            return previo.codigo, previo.respuesta

        ahora = timezone.now()
        cerrar_por_tiempo(p, ahora)
        if p.estado != Estado.EN_CURSO:
            return 409, {
                "ok": False,
                "error": "La partida ya terminó.",
                "partida": estado_publico(p, ahora),
            }

        try:
            cuerpo = _aplicar_volteo(p, tipo, pos, ahora)
            codigo, aceptado = 200, True
        except ErrorJuego as e:
            cuerpo = {"ok": False, "error": e.mensaje}
            codigo, aceptado = e.codigo, False

        if aceptado:
            p.version += 1
            p.save()
        cuerpo["partida"] = estado_publico(p, ahora)
        Movimiento.objects.create(
            partida=p,
            numero=seq,
            tipo=str(tipo)[:20],
            datos={"pos": pos if isinstance(pos, int) else None},
            aceptado=aceptado,
            respuesta=cuerpo,
            codigo=codigo,
        )
        return codigo, cuerpo


def _aplicar_volteo(p, tipo, pos, ahora):
    if tipo != "voltear":
        raise ErrorJuego("Tipo de acción no válido.")
    nivel = NIVELES[p.dificultad]
    g = p.estado_juego
    orden = g["orden"]

    if not isinstance(pos, int) or isinstance(pos, bool) or not 0 <= pos < len(orden):
        raise ErrorJuego("Posición fuera de rango.")

    transcurrido = segundos_transcurridos(p, ahora)
    if nivel.vista_previa and transcurrido < nivel.vista_previa:
        raise ErrorJuego("La vista previa aún no termina.")
    if g.get("bloqueo_hasta") and ahora.timestamp() < g["bloqueo_hasta"]:
        raise ErrorJuego("Espera a que las cartas se oculten.")
    if pos in g["emparejadas"]:
        raise ErrorJuego("Esa carta ya está emparejada.")
    if pos in g["visibles"]:
        raise ErrorJuego("Esa carta ya está volteada.")

    simbolo = orden[pos]
    if not g["visibles"]:
        g["visibles"] = [pos]
        return {"ok": True, "evento": "primera", "carta": {"pos": pos, "simbolo": simbolo}}

    otra = g["visibles"][0]
    g["visibles"] = []
    p.movimientos += 1
    if orden[otra] == simbolo:
        g["emparejadas"] += [otra, pos]
        evento = "pareja"
    else:
        p.errores += 1
        g["bloqueo_hasta"] = ahora.timestamp() + nivel.tiempo_muestra
        evento = "fallo"

    if len(g["emparejadas"]) == len(orden):
        puntaje = calcular_puntaje(p.dificultad, p.limite_segundos - transcurrido, p.errores)
        _fijar_final(p, Estado.GANADA, ahora, puntaje)
        p.version -= 1  # aplicar_accion ya suma una versión al guardar
    elif p.errores > nivel.fallos_permitidos:
        _fijar_final(p, Estado.PERDIDA, ahora, 0)
        p.version -= 1

    return {
        "ok": True,
        "evento": evento,
        "cartas": [{"pos": otra, "simbolo": orden[otra]}, {"pos": pos, "simbolo": simbolo}],
    }
