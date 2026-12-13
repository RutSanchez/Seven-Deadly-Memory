# README – Evidencias del proyecto Seven Deadly Memory

## 1. Evidencias de la aplicación

### Imagen 01: Pantalla principal

**Nombre del archivo:** `01-pantalla-inicio-seven-recuerdos-mortales.webp`

**Descripción del contenido:**

La imagen muestra la pantalla principal del sistema Seven Deadly Memory. Se observa el nombre del juego «Siete recuerdos mortales», acompañado de una breve descripción de su objetivo.

En la parte superior aparece una barra de navegación con las opciones:
- Jugar.
- Clasificación.
- Instrucciones.
- Entrar.
- Crear cuenta.

En el área central se encuentran los botones «Jugar ahora» y «Cómo se juega». También se observan ilustraciones de cartas con símbolos de frutas y un control de sonido.

**Evidencia:** presentación inicial de la aplicación y sus opciones de navegación.

---

### Imagen 02: Inicio de sesión

**Nombre del archivo:** `02-inicio-sesion-seven-deadly-memory.webp`

**Descripción del contenido:**

La imagen muestra el formulario de inicio de sesión de Seven Deadly Memory.

Se observan los siguientes elementos:
- Campo para ingresar el nombre de usuario.
- Campo para ingresar la contraseña.
- Botón «Ingresar».
- Enlace para crear una cuenta.

En la parte superior se mantiene la barra de navegación del sistema.

**Evidencia:** interfaz de autenticación para el acceso de usuarios.

**Ruta:** `/cuentas/login/`

---

### Imagen 03: Selección de dificultad

**Nombre del archivo:** `03-seleccion-dificultad-seven-deadly-memory.webp`

**Descripción del contenido:**

La imagen muestra la pantalla de selección de dificultad después de iniciar sesión. Se presentan tres tarjetas correspondientes a los niveles disponibles.

**Nivel Fácil:**
- Tablero de 4 × 4.
- 8 parejas.
- 150 segundos.
- 16 fallos permitidos.
- Vista previa de 3 segundos.
- Fallo visible durante 1 segundo.
- Multiplicador ×1.0.

**Nivel Normal:**
- Tablero de 4 × 5.
- 10 parejas.
- 150 segundos.
- 15 fallos permitidos.
- Vista previa de 1.5 segundos.
- Fallo visible durante 0.8 segundos.
- Multiplicador ×1.5.

**Nivel Difícil:**
- Tablero de 6 × 6.
- 18 parejas.
- 210 segundos.
- 22 fallos permitidos.
- Sin vista previa.
- Fallo visible durante 0.6 segundos.
- Multiplicador ×2.0.

Cada tarjeta contiene un botón «Comenzar».

**Evidencia:** presentación de los niveles de dificultad y sus parámetros de juego.

**Ruta:** `/jugar/`

---

### Imagen 04: Tablero de partida – Nivel Fácil

**Nombre del archivo:** `04-tablero-partida-nivel-facil-seven-deadly-memory.webp`

**Descripción del contenido:**

La imagen muestra una partida activa en el nivel Fácil. Se observa un tablero compuesto por 16 cartas distribuidas en cuatro filas y cuatro columnas.

En la parte superior aparecen los indicadores de la partida:
- Tiempo restante: 02:15.
- Fallos: 2/16.
- Parejas encontradas: 1/8.
- Movimientos realizados: 3.

También se observa una barra de progreso, la instrucción «Voltea dos cartas» y el botón «Abandonar partida».

**Evidencia:** visualización del tablero y seguimiento de los indicadores durante una partida.

**Ruta:** `/partidas/<id>/`

---

### Imagen 05: Resultado de partida – Tiempo agotado

**Nombre del archivo:** `05-resultado-tiempo-agotado-seven-deadly-memory.webp`

**Descripción del contenido:**

La imagen muestra la pantalla de finalización de una partida debido al agotamiento del tiempo disponible.

En la parte superior aparece el mensaje «Se agotó el tiempo».

Los resultados presentados son:
- Nivel: Fácil.
- Estado: Tiempo agotado.
- Puntaje: 0 puntos.
- Duración: 150 segundos.
- Fallos: 2/16.
- Movimientos: 3.

También se observa el tablero con las cartas reveladas y los botones para volver a jugar, cambiar de nivel, consultar la clasificación, revisar el historial y reproducir el sonido del resultado.

**Evidencia:** presentación del resultado de una partida finalizada por tiempo agotado.

---

### Imagen 06: Resultado de partida – Victoria

**Nombre del archivo:** `06-resultado-victoria-seven-deadly-memory.webp`

**Descripción del contenido:**

La imagen muestra la pantalla de finalización exitosa de una partida. Se presenta el mensaje «¡Victoria!» después de encontrar todas las parejas del tablero.

Los resultados visibles son:
- Nivel: Fácil.
- Estado: Ganada.
- Puntaje: 1260 puntos.
- Duración: 58.1 segundos.
- Fallos: 8/16.
- Movimientos: 16.

El tablero aparece completamente revelado y muestra las parejas encontradas.

También se presentan opciones para volver a jugar, cambiar de nivel, consultar la clasificación, acceder al historial y reproducir el sonido del resultado.

**Evidencia:** resultado exitoso de una partida y presentación de la puntuación obtenida.

---

### Imagen 07: Clasificación de jugadores

**Nombre del archivo:** `07-clasificacion-seven-deadly-memory.webp`

**Descripción del contenido:**

La imagen muestra la sección de clasificación de jugadores.

En la parte superior aparecen tres filtros para seleccionar la dificultad:
- Fácil.
- Normal.
- Difícil.

Debajo se presenta una tabla con las siguientes columnas:
- Posición.
- Jugador.
- Puntaje.
- Duración.
- Fecha.

La pantalla explica que se consideran los diez mejores puntajes por dificultad, únicamente partidas ganadas y un resultado por jugador. Para resolver empates se utiliza la menor duración y posteriormente la fecha.

En el resultado visible, el usuario `ruth` aparece en primera posición en el nivel Fácil, con 1260 puntos y una duración de 58.1 segundos.

**Evidencia:** presentación de la clasificación y los resultados de los jugadores.

**Ruta:** `/clasificacion/`

---

### Imagen 08: Instrucciones del juego

**Nombre del archivo:** `08-instrucciones-seven-deadly-memory.webp`

**Descripción del contenido:**

La imagen muestra la sección de instrucciones de Seven Deadly Memory.

Se explican las reglas para encontrar parejas:
1. Cada símbolo aparece exactamente dos veces.
2. El jugador debe voltear dos cartas por turno.
3. Si las cartas coinciden, permanecen descubiertas.
4. Si son diferentes, se registra un fallo y vuelven a ocultarse.
5. No se pueden seleccionar cartas emparejadas ni repetir una carta.
6. Se gana al encontrar todas las parejas antes de agotar el tiempo y sin superar los fallos permitidos.

También aparecen ejemplos visuales de parejas encontradas, fallos y cartas que deben memorizarse.

La sección incluye los controles para computadora y dispositivos móviles, información sobre el sonido y las condiciones para abandonar una partida.

**Evidencia:** explicación visual de las reglas y controles del juego.

**Ruta:** `/instrucciones/`

---

### Imagen 09: Perfil, estadísticas y preferencias

**Nombre del archivo:** `09-perfil-estadisticas-preferencias-seven-deadly-memory.webp`

**Descripción del contenido:**

La imagen muestra el perfil del usuario `ruth`, con un resumen de sus estadísticas de juego.

Los indicadores generales presentan:
- Partidas jugadas: 6.
- Partidas ganadas: 2.
- Partidas perdidas: 4.
- Porcentaje de victorias: 33.3 %.
- Mejor puntaje: 1260.
- Tiempo medio de victorias: 62.9 segundos.

También aparece una tabla con estadísticas por dificultad:

| Nivel | Jugadas | Ganadas | Mejor puntaje | Tiempo medio |
|---|---:|---:|---:|---:|
| Fácil | 5 | 2 | 1260 | 62.9 s |
| Normal | 1 | 0 | 0 | — |
| Difícil | 0 | 0 | 0 | — |

En la parte inferior se observa la sección de preferencias de sonido, donde se configura la música de fondo.

La interfaz indica que la música y los efectos se generan mediante Web Audio API y que los cambios se guardan automáticamente.

**Evidencia:** estadísticas individuales, resultados por dificultad y preferencias de sonido.

**Ruta:** `/perfil/`

---

### Imagen 10: Historial de partidas

**Nombre del archivo:** `10-historial-partidas-seven-deadly-memory.webp`

**Descripción del contenido:**

La imagen muestra el historial de partidas realizadas por el usuario.

Se presenta una tabla con seis registros y las siguientes columnas:
- Fecha y hora.
- Nivel de dificultad.
- Resultado.
- Duración.
- Fallos.
- Puntaje.

En los registros se observan partidas con los estados:
- Ganada.
- Tiempo agotado.
- Abandonada.

La información permite consultar los resultados obtenidos en diferentes fechas y niveles de dificultad.

**Evidencia:** registro histórico de las partidas realizadas por el usuario.

**Ruta:** `/historial/`

---

## 2. Evidencias de infraestructura

### Imagen 11: Servidor Ubuntu y contenedores Docker

**Nombre del archivo:** `11-servidor-ubuntu-contenedores-docker-seven-deadly-memory.webp`

**Descripción del contenido:**

La imagen muestra una terminal conectada mediante SSH al servidor donde se encuentra desplegado el proyecto.

Se observa información del sistema operativo Ubuntu 26.04.1 LTS, la arquitectura x86_64 y el estado de los recursos del servidor.

En la terminal se ejecuta el comando:

```bash
sudo docker ps
```

La salida muestra cinco contenedores activos:

1. Cloudflared: encargado del túnel de acceso.
2. Frontend: servicio de la interfaz web.
3. Nginx: servicio de proxy inverso.
4. Backend: servicio de la aplicación y lógica del sistema.
5. Base de datos: servicio PostgreSQL.

Los cinco contenedores aparecen con estado `healthy`.

**Evidencia:** acceso remoto al servidor Linux y visualización del estado de los contenedores Docker.

---

### Imagen 12: Logs y conectividad de Cloudflare Tunnel

**Nombre del archivo:** `12-logs-cloudflared-conectividad-seven-deadly-memory.webp`

**Descripción del contenido:**

La imagen muestra la terminal utilizada para consultar los registros del contenedor Cloudflare Tunnel.

Se observa el comando:

```bash
sudo docker logs <contenedor> --tail=50
```

En los registros aparecen:
- Inicialización del túnel.
- Registro de conexiones.
- Configuración del protocolo QUIC.
- Errores iniciales `connection refused` al intentar alcanzar el servicio frontend.
- Comprobaciones posteriores de conectividad con resultados PASS.

También se muestran verificaciones de:
- Resolución DNS.
- Conectividad UDP.
- Conectividad TCP.
- Conexión HTTP/2.
- Acceso a la API de Cloudflare.

**Evidencia:** revisión de registros del servicio Cloudflare Tunnel y diagnóstico de conectividad entre el túnel y los servicios de la aplicación.

**Observación:** la captura muestra errores iniciales y comprobaciones posteriores satisfactorias; no demuestra por sí sola la resolución definitiva de todos los errores.

---

## 3. Resumen de evidencias

| N.º | Nombre de la evidencia | Área documentada |
|---|---|---|
| 01 | Pantalla principal | Interfaz |
| 02 | Inicio de sesión | Autenticación |
| 03 | Selección de dificultad | Configuración del juego |
| 04 | Tablero de partida | Ejecución |
| 05 | Tiempo agotado | Finalización |
| 06 | Victoria | Puntuación |
| 07 | Clasificación | Resultados |
| 08 | Instrucciones | Reglas |
| 09 | Perfil y estadísticas | Usuarios |
| 10 | Historial | Persistencia de resultados |
| 11 | Servidor Ubuntu y Docker | Infraestructura |
| 12 | Logs Cloudflare Tunnel | Administración y diagnóstico |

**Total de evidencias documentadas: 12 capturas de pantalla.**