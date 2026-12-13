"""Lógica pura del juego (no toca la base de datos): barajado y puntaje."""
import math
from random import SystemRandom

from .niveles import NIVELES, SIMBOLOS


def redondear(x):
    """Redondeo al entero más cercano (la mitad sube), como pide la sección 4.5."""
    return int(math.floor(x + 0.5))


def barajar(parejas, rng=None):
    """Devuelve la lista de cartas: cada símbolo exactamente dos veces, en orden aleatorio.

    Usa Fisher–Yates con random.SystemRandom() (aleatoriedad del sistema operativo).
    """
    rng = rng or SystemRandom()
    simbolos = rng.sample(SIMBOLOS, parejas)
    cartas = simbolos * 2
    for i in range(len(cartas) - 1, 0, -1):
        j = rng.randint(0, i)
        cartas[i], cartas[j] = cartas[j], cartas[i]
    return cartas


def calcular_puntaje(dificultad, segundos_restantes, fallos):
    """(1000 + 5 × segundos restantes − 25 × fallos) × multiplicador, mínimo 100 × multiplicador."""
    nivel = NIVELES[dificultad]
    restantes = redondear(max(0, segundos_restantes))
    base = max(1000 + 5 * restantes - 25 * fallos, 100)
    return redondear(base * nivel.multiplicador)
