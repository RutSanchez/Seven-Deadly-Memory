
# Modelo de Datos – Seven Deadly Memory

## 1. Descripción

El sistema utiliza cuatro modelos principales para administrar los usuarios, sus perfiles, las partidas y los movimientos realizados durante cada partida.

## 2. Modelos del sistema

### 2.1 User

Modelo de autenticación incluido en Django.

| Campo | Descripción |
|---|---|
| username | Nombre de usuario |
| email | Correo electrónico |
| password | Contraseña almacenada mediante hash |

### 2.2 PerfilJugador

Almacena la información y preferencias del jugador. Se crea al registrarse.

| Campo | Descripción |
|---|---|
| user | Relación uno a uno con User |
| alias | Nombre mostrado del jugador |
| volumen_musica | Volumen de la música |
| volumen_efectos | Volumen de los efectos |
| silenciado | Indica si el sonido está silenciado |

### 2.3 Partida

Almacena la información y el estado de cada partida.

| Campo | Descripción |
|---|---|
| id | Identificador único UUID |
| usuario | Relación con User |
| dificultad | Nivel seleccionado |
| estado | Estado actual de la partida |
| inicio_servidor | Fecha y hora de inicio |
| limite_segundos | Tiempo límite |
| fin_servidor | Fecha y hora de finalización |
| duracion_segundos | Duración de la partida |
| puntaje | Puntuación obtenida |
| errores | Cantidad de errores |
| movimientos | Cantidad de movimientos |
| estado_juego | Estado del tablero almacenado en JSON |
| semilla | Valor utilizado para reproducir el barajado |

**Restricciones:**
- Solo puede existir una partida EN_CURSO por usuario.
- Índice por dificultad, estado y puntaje.

### 2.4 Movimiento

Registra las acciones realizadas durante una partida.

| Campo | Descripción |
|---|---|
| partida | Relación con Partida |
| numero | Número de secuencia del movimiento |
| tipo | Tipo de movimiento |
| datos | Información del movimiento en JSON |
| creado_en | Fecha y hora del servidor |
| aceptado | Indica si el movimiento fue aceptado |

**Restricción:**
- La combinación de partida y numero debe ser única para evitar movimientos duplicados.

## 3. Relaciones entre modelos

- User tiene una relación uno a uno con PerfilJugador.
- User puede tener varias Partida.
- Partida puede registrar varios Movimiento.

## 4. Elementos específicos del juego

El juego utiliza los modelos comunes y los siguientes elementos:

- **Mazo (opcional):** almacena el nombre y los símbolos o imágenes del mazo.
- **Partida.estado_juego:** almacena el orden de las cartas, las parejas encontradas, las cartas visibles y los fallos.
- **Movimiento:** utiliza el tipo `voltear` y registra la posición, el símbolo y el resultado del movimiento.

## 5. Diagrama de relaciones

```mermaid
erDiagram
    USER ||--|| PERFIL_JUGADOR : tiene
    USER ||--o{ PARTIDA : juega
    PARTIDA ||--o{ MOVIMIENTO : registra
```
