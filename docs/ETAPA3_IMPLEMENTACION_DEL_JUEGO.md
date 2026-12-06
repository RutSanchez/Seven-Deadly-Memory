# ETAPA 3 – IMPLEMENTACIÓN DEL JUEGO
## Proyecto: Seven Deadly Memory

### 1. DESCRIPCIÓN GENERAL

En esta etapa se desarrolló la lógica principal del juego Seven Deadly Memory utilizando Django. Se implementó el funcionamiento de las partidas, la validación de movimientos, el control del tiempo, los niveles de dificultad y el cálculo de puntuaciones.

También se desarrolló la interfaz que permite al jugador interactuar con las cartas y consultar el resultado de cada partida.

### 2. LÓGICA DEL JUEGO

La lógica del juego se implementó en el servidor para validar las acciones y controlar los resultados de cada partida.

Se desarrollaron las siguientes funciones:

- Creación de partidas según el nivel seleccionado.
- Distribución aleatoria de las cartas.
- Validación de los movimientos realizados.
- Identificación de parejas correctas e incorrectas.
- Control de errores y movimientos.
- Control del tiempo disponible.
- Cálculo de la puntuación final.
- Finalización de partidas según las condiciones establecidas.

### 3. NIVELES DE DIFICULTAD

Se configuraron tres niveles de dificultad:

- **Fácil:** tablero de 4 × 4, con 8 parejas.
- **Normal:** tablero de 4 × 5, con 10 parejas.
- **Difícil:** tablero de 6 × 6, con 18 parejas.

Cada nivel cuenta con sus propios límites de tiempo, errores permitidos, tiempo de vista previa y multiplicador de puntuación.

### 4. SISTEMA DE PUNTUACIÓN

La puntuación se calcula en el servidor utilizando la siguiente fórmula:

**Puntuación = (1000 + 5 × segundos restantes − 25 × errores) × multiplicador**

El sistema aplica esta fórmula únicamente cuando el jugador gana. Si la partida termina por pérdida, tiempo agotado o abandono, la puntuación es cero.

### 5. ESTADOS DE LAS PARTIDAS

Se implementaron cuatro estados finales:

- **GANADA:** el jugador encuentra todas las parejas dentro de las condiciones establecidas.
- **PERDIDA:** el jugador supera el límite de errores permitido.
- **TIEMPO_AGOTADO:** el tiempo disponible llega a cero.
- **ABANDONADA:** el jugador decide abandonar la partida.

Cada estado genera su correspondiente resultado y evita que se continúen registrando movimientos en una partida finalizada.

### 6. INTERFAZ DEL JUEGO

Se desarrollaron las pantallas necesarias para iniciar y visualizar una partida.

La interfaz permite:

- Mostrar el tablero de cartas.
- Seleccionar e interactuar con las cartas.
- Consultar el tiempo restante.
- Visualizar los errores y las parejas encontradas.
- Abandonar una partida mediante confirmación.
- Consultar la pantalla de resultados al finalizar.

### 7. SERVICIOS Y RUTAS

Se implementaron rutas para administrar las partidas y permitir la comunicación entre la interfaz y el servidor.

Entre las principales rutas se encuentran:

- `/partidas/nueva/`: creación de una partida.
- `/partidas/<uuid>/`: visualización del juego.
- `/api/partidas/<uuid>/estado/`: consulta del estado de la partida.
- `/api/partidas/<uuid>/accion/`: registro de movimientos.
- `/api/partidas/<uuid>/abandonar/`: abandono de una partida.
- `/partidas/<uuid>/resultado/`: visualización del resultado.
- `/salud/`: comprobación del funcionamiento de la aplicación y la base de datos.

### 8. VALIDACIONES IMPLEMENTADAS

Se incorporaron validaciones para:

- Evitar movimientos en partidas finalizadas.
- Controlar el tiempo de cada partida.
- Evitar que un usuario tenga varias partidas activas sin confirmar la creación de otra.
- Mantener el estado de la partida al recargar la página.
- Evitar que una misma jugada se procese más de una vez cuando se reenvía con el mismo número de secuencia.
- Restringir el acceso a las partidas según el usuario propietario.
- Validar los movimientos y calcular los resultados desde el servidor.

### 9. PRUEBAS REALIZADAS

Se realizaron pruebas automatizadas y manuales para comprobar el funcionamiento del juego.

Se verificaron los siguientes resultados:

- Partida ganada.
- Partida perdida por superar el límite de errores.
- Partida finalizada por tiempo agotado.
- Partida abandonada.
- Conservación del estado al recargar la página.
- Confirmación antes de crear otra partida cuando existe una activa.
- Respuesta del sistema ante la pérdida de conexión.
- Reintentos de envío y comunicación con el servidor después de recuperar la conexión.

Las pruebas automatizadas registraron **29 pruebas aprobadas**.

### 10. RESULTADO DE LA ETAPA

Se obtuvo una versión funcional del juego que permite iniciar partidas, seleccionar cartas, validar movimientos y finalizar las partidas según las reglas establecidas.

La aplicación se ejecuta localmente y utiliza Django para administrar la lógica del juego y la comunicación con la base de datos.

**Fin de la Etapa 3 – Implementación del juego.**