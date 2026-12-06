# ETAPA 1. ANÁLISIS Y REGLAS
## Proyecto 1: Memory Game – Seven Deadly Memory

**Asignatura:** Arquitectura de Computadoras  
**Universidad:** Universidad Tecnológica de Honduras (UTH)

---

## 1. Descripción del juego

Seven Deadly Memory es un juego de memoria en el que el jugador debe encontrar parejas de cartas iguales. Para ganar, debe descubrir todas las parejas antes de que termine el tiempo y sin superar el número de fallos permitidos.

El tablero contiene símbolos duplicados y se genera en un orden aleatorio desde el servidor. El navegador muestra únicamente las cartas que el jugador tiene permitido descubrir.

## 2. Objetivo

Implementar un juego de memoria que permita encontrar parejas de cartas mediante tres niveles de dificultad, aplicando validaciones en el servidor, control del tiempo y cálculo de puntuación.

## 3. Reglas del juego

1. El tablero contiene cada símbolo exactamente dos veces, en orden aleatorio y con las cartas inicialmente ocultas.
2. En cada turno el jugador puede voltear dos cartas.
3. Si las dos cartas son iguales, quedan descubiertas y se considera una pareja encontrada.
4. Si las cartas son diferentes, se registra un fallo y ambas vuelven a ocultarse después del tiempo de muestra establecido para el nivel.
5. No se permite voltear una carta que ya forma parte de una pareja encontrada.
6. No se permite voltear la misma carta dos veces en un turno.
7. No se permite voltear una tercera carta mientras las dos anteriores continúan visibles.
8. El jugador gana cuando encuentra todas las parejas dentro del tiempo y sin superar los fallos permitidos.
9. Al superar los fallos permitidos, la partida termina como derrota.
10. Cuando se agota el tiempo, la partida termina y el tablero queda bloqueado.
11. Si el jugador abandona la partida, esta se registra como abandonada y obtiene cero puntos.
12. El servidor valida las jugadas, controla el tiempo y calcula la puntuación.

## 4. Niveles de dificultad

| Parámetro | Fácil | Normal | Difícil |
|---|---:|---:|---:|
| Tablero | 4 × 4 | 4 × 5 | 6 × 6 |
| Parejas | 8 | 10 | 18 |
| Tiempo límite | 150 s | 150 s | 210 s |
| Fallos permitidos | 16 | 15 | 22 |
| Vista previa | 3 s | 1.5 s | Sin vista previa |
| Tiempo de muestra de un fallo | 1.0 s | 0.8 s | 0.6 s |
| Multiplicador | × 1.0 | × 1.5 | × 2.0 |

### Justificación de los niveles

Los niveles aumentan progresivamente la dificultad mediante el tamaño del tablero, el tiempo disponible, los fallos permitidos y la ayuda de vista previa.

En Fácil se dispone de una vista previa de tres segundos. En Normal se reduce a 1.5 segundos y en Difícil se elimina.

## 5. Condiciones de finalización

| Resultado | Condición | Puntaje |
|---|---|---:|
| GANADA | Se encuentran todas las parejas dentro del tiempo y sin superar los fallos permitidos. | Según fórmula |
| PERDIDA | Se supera el número de fallos permitidos. | 0 |
| TIEMPO_AGOTADO | El servidor detecta que se terminó el tiempo disponible. | 0 |
| ABANDONADA | El jugador abandona la partida o se crea una nueva partida para el mismo usuario. | 0 |

Se permite una tolerancia de hasta dos segundos para recibir la última jugada debido a la latencia de red.

## 6. Sistema de puntuación

La puntuación se calcula mediante la siguiente fórmula:

**Puntaje = (1000 + 5 × segundos restantes − 25 × fallos) × multiplicador**

Si el jugador gana, el puntaje mínimo será de 100 puntos multiplicados por el multiplicador correspondiente al nivel de dificultad.

Las partidas perdidas, abandonadas o con tiempo agotado reciben cero puntos.

### Ejemplo de cálculo

En el nivel Normal, si el jugador gana con 58 segundos restantes y 6 fallos:

(1000 + 5 × 58 − 25 × 6) × 1.5

(1000 + 290 − 150) × 1.5

1140 × 1.5 = **1710 puntos**

El puntaje se calcula en el servidor y no se recibe desde el navegador.

## 7. Casos de prueba del juego

| ID | Caso de prueba | Resultado esperado |
|---|---|---|
| M1 | Voltear la misma carta dos veces. | La segunda acción se rechaza sin contar un fallo. |
| M2 | Voltear una carta ya emparejada. | Respuesta 400 y estado sin cambios. |
| M3 | Intentar consultar el tablero completo desde el navegador. | La respuesta no contiene el orden completo de las cartas. |
| M4 | Alcanzar los fallos permitidos más uno. | La partida termina como PERDIDA y rechaza nuevas acciones. |
| M5 | Encontrar todas las parejas. | La partida termina como GANADA y calcula el puntaje según la fórmula. |
| M6 | Dejar que el tiempo se agote. | La partida termina como TIEMPO_AGOTADO y obtiene cero puntos. |

### Verificación de pruebas

Se ejecutaron las pruebas automatizadas del proyecto mediante el comando:

`python manage.py test`

**Resultado obtenido:** 29 pruebas ejecutadas correctamente, sin errores ni fallos.

## 8. Conclusión

En esta etapa se establecieron las reglas del Memory Game, los parámetros de los tres niveles de dificultad, el sistema de puntuación y los casos de prueba necesarios para comprobar su funcionamiento.

También se verificó que las 29 pruebas automatizadas del proyecto finalizaron correctamente.