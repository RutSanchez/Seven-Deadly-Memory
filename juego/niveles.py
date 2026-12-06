"""Parámetros de los tres niveles (tabla de la ficha del Memory Game)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Nivel:
    clave: str
    nombre: str
    filas: int
    columnas: int
    limite_segundos: int
    fallos_permitidos: int
    vista_previa: float      # segundos; 0 = sin vista previa (cuenta dentro del límite)
    tiempo_muestra: float    # segundos que se ven las dos cartas tras un fallo
    multiplicador: float

    @property
    def total_cartas(self):
        return self.filas * self.columnas

    @property
    def parejas(self):
        return self.total_cartas // 2


NIVELES = {
    "facil": Nivel("facil", "Fácil", 4, 4, 150, 16, 3.0, 1.0, 1.0),
    "normal": Nivel("normal", "Normal", 4, 5, 150, 15, 1.5, 0.8, 1.5),
    "dificil": Nivel("dificil", "Difícil", 6, 6, 210, 22, 0.0, 0.6, 2.0),
}

# 18 símbolos distintos: el nivel Difícil necesita 18 parejas.
SIMBOLOS = [
    "🍎", "🍌", "🍇", "🍓", "🍒", "🍍", "🥝", "🍉", "🍑",
    "🍋", "🥥", "🥑", "🍅", "🥕", "🌽", "🍄", "🍔", "🍕",
]
