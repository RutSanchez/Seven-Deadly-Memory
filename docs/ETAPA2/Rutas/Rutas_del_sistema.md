# Rutas del sistema

## 1. Introducción

En este documento se describen las rutas mínimas del sistema Seven Deadly Memory. Cada ruta permite acceder a una pantalla o ejecutar una acción específica dentro del juego.

## 2. Tabla de rutas del sistema

| Método HTTP | Ruta | Función |
|---|---|---|
| GET | `/` | Muestra la pantalla principal. |
| GET, POST | `/cuentas/registro/` | Permite el registro de usuarios. |
| GET, POST | `/cuentas/login/` | Permite iniciar sesión. |
| POST | `/cuentas/logout/` | Cierra la sesión del usuario. |
| GET | `/instrucciones/` | Muestra las instrucciones del juego. |
| GET | `/jugar/` | Muestra la selección de dificultad. |
| POST | `/partidas/nueva/` | Crea una partida del nivel elegido. |
| GET | `/partidas/<uuid>/` | Muestra la página del juego, únicamente al dueño de la partida. |
| GET | `/api/partidas/<uuid>/estado/` | Devuelve el estado público de la partida y los segundos restantes. |
| POST | `/api/partidas/<uuid>/accion/` | Registra una jugada mediante un número de secuencia en formato JSON. |
| POST | `/api/partidas/<uuid>/abandonar/` | Permite abandonar una partida. |
| GET | `/partidas/<uuid>/resultado/` | Muestra la pantalla final de la partida. |
| GET | `/perfil/` | Muestra las estadísticas personales del jugador. |
| GET | `/historial/` | Muestra el historial de partidas del jugador. |
| GET | `/clasificacion/?nivel=facil\|normal\|dificil` | Muestra la clasificación según la dificultad seleccionada. |
| GET | `/salud/` | Comprueba el estado del sistema y responde con código 200 si la base de datos responde. |

## 2.1 Capas de rutas en la arquitectura final

Las rutas de la tabla anterior las atiende el **frontend**. Las que empiezan por `/api/partidas/<uuid>/…`
son *proxys*: el frontend añade el JWT de la sesión y reenvía la petición al backend a través de Nginx.
El **backend** expone solo la API (`/api/…`), todas con JWT salvo registro, login, refresh, logout y salud:

| Método | Ruta del backend (vía `http://nginx/api`) | Función |
|---|---|---|
| POST | `/api/auth/registro/` · `/api/auth/login/` · `/api/auth/refresh/` · `/api/auth/logout/` | Cuentas y tokens |
| GET | `/api/auth/yo/` · `/api/perfil/` · `/api/historial/?pagina=N` | Datos del jugador |
| GET, PUT | `/api/preferencias-audio/` | Preferencias de audio guardadas en el perfil |
| GET | `/api/niveles/` · `/api/clasificacion/?nivel=facil\|normal\|dificil` | Catálogo y ranking |
| GET | `/api/partidas/en-curso/` | ¿Hay una partida activa? |
| POST | `/api/partidas/nueva/` | Crea partida (409 si ya hay una en curso y no se confirma) |
| GET | `/api/partidas/<uuid>/estado/` | Estado público y segundos restantes |
| POST | `/api/partidas/<uuid>/accion/` · `/api/partidas/<uuid>/abandonar/` | Jugada y abandono |
| GET | `/api/salud/` | 200 si la base de datos responde |

## 3. Descripción general

Las rutas se organizan según las funciones principales del sistema:

- **Acceso de usuarios:** registro, inicio y cierre de sesión.
- **Navegación del juego:** pantalla principal, instrucciones y selección de dificultad.
- **Gestión de partidas:** creación, consulta del estado, registro de acciones y abandono.
- **Resultados y estadísticas:** resultados, perfil, historial y clasificación.
- **Monitoreo:** comprobación del estado de la aplicación y su conexión con la base de datos.

## 4. Flujo general de navegación

1. El usuario ingresa a la pantalla principal.
2. Puede registrarse o iniciar sesión.
3. Consulta las instrucciones del juego.
4. Accede a la selección de dificultad.
5. Inicia una nueva partida.
6. Durante el juego, el sistema consulta el estado y recibe las acciones del jugador.
7. La partida finaliza y se muestra el resultado.
8. El usuario puede consultar su perfil, historial o clasificación.

## 5. Conclusión

Las rutas del sistema permiten organizar la navegación y las operaciones principales de Seven Deadly Memory. Cada una cumple una función específica para gestionar el acceso de los usuarios, las partidas y la consulta de resultados.