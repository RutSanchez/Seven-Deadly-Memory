from datetime import datetime

from django import template
from django.utils import timezone
from django.utils.dateparse import parse_datetime

register = template.Library()


@register.filter
def mmss(segundos):
    """150 -> 02:30"""
    try:
        total = max(0, int(float(segundos)))
    except (TypeError, ValueError):
        return "--:--"
    return f"{total // 60:02d}:{total % 60:02d}"


@register.filter
def seg1(valor):
    """Segundos con un decimal, o un guion si no hay dato."""
    if valor is None or valor == "":
        return "–"
    try:
        return f"{float(valor):.1f} s".replace(".", ",")
    except (TypeError, ValueError):
        return "–"


@register.filter
def fecha(valor):
    """ISO 8601 (UTC) -> 09/12/2026 22:37 en la zona horaria del proyecto."""
    if not valor:
        return "–"
    dt = valor if isinstance(valor, datetime) else parse_datetime(str(valor))
    if dt is None:
        return str(valor)
    return timezone.localtime(dt).strftime("%d/%m/%Y %H:%M")


@register.filter
def clase_estado(estado):
    return {
        "GANADA": "ok",
        "PERDIDA": "mal",
        "TIEMPO_AGOTADO": "mal",
        "ABANDONADA": "neutro",
        "EN_CURSO": "info",
    }.get(estado, "neutro")


@register.filter
def posicion(i):
    return {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, i)
