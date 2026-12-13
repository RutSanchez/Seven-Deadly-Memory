# Seven Deadly Memory

**Proyecto final · Arquitectura de Computadoras · Ingeniería en Computación (UTH)**
**Grupo 1 · Proyecto 1: Memory Game** — juego web de memoria publicado con contenedores Docker en un
servidor Linux y expuesto a internet mediante un túnel de Cloudflare.

> Catedrático: Ing. Ricardo Enrique Lagos Mendoza

## Integrantes

| N.° | Nombre completo | Número de cuenta |
|:---:|---|:---:|
| 1 | Rut Nohemi Sanchez Garcia | 202020060043 |
| 2 | Nelson Javier Guerra Nolasco | 202320020194 |

## Contenido

1. [El juego](#1-el-juego)
2. [Arquitectura](#2-arquitectura)
3. [Estructura del repositorio](#3-estructura-del-repositorio)
4. [Puesta en marcha rápida](#4-puesta-en-marcha-rápida)
5. [Variables de entorno](#5-variables-de-entorno)
6. [API del backend y rutas del frontend](#6-api-del-backend-y-rutas-del-frontend)
7. [Despliegue en el servidor (16 pasos)](#7-despliegue-en-el-servidor-16-pasos)
8. [Administración y evidencias de arquitectura](#8-administración-y-evidencias-de-arquitectura)
9. [Pruebas](#9-pruebas)
10. [Usuario de prueba](#10-usuario-de-prueba)
11. [Bitácora de uso de IA](#11-bitácora-de-uso-de-ia)
12. [Lista final de verificación](#12-lista-final-de-verificación)

---

## 1. El juego

El jugador descubre cartas de dos en dos para encontrar todas las parejas antes de que se acabe el tiempo o
los fallos permitidos. **El orden de las cartas lo genera y lo guarda el servidor**: el navegador solo conoce
las cartas que ya volteó.

### Niveles (ficha del Proyecto 1)

| Parámetro | Fácil | Normal | Difícil |
|---|:-:|:-:|:-:|
| Tablero | 4 × 4 (8 parejas) | 4 × 5 (10 parejas) | 6 × 6 (18 parejas) |
| Tiempo límite | 150 s | 150 s | 210 s |
| Fallos permitidos | 16 | 15 | 22 |
| Vista previa inicial | 3 s | 1.5 s | sin vista previa |
| Cartas visibles tras un fallo | 1.0 s | 0.8 s | 0.6 s |
| Multiplicador de puntaje | × 1.0 | × 1.5 | × 2.0 |

La vista previa forma parte del tiempo límite. Tolerancia por latencia: se aceptan jugadas hasta **2 s** después
del límite.

### Puntaje (calculado una sola vez, en el servidor)

```
Puntaje = (1000 + 5 × segundos restantes − 25 × fallos) × multiplicador     (mínimo 100 × multiplicador si gana)
```

Ejemplo (Normal): gana con 58 s restantes y 6 fallos → (1000 + 290 − 150) × 1.5 = **1710**.
Derrota, tiempo agotado o abandono: puntaje 0.

### Estados de la partida

`EN_CURSO` → `GANADA` · `PERDIDA` (fallos superados) · `TIEMPO_AGOTADO` (lo decide el reloj del servidor) ·
`ABANDONADA`. Tras el final cualquier acción responde **409**. Solo hay una partida `EN_CURSO` por jugador
(restricción única en la base de datos). Cada jugada lleva un **número de secuencia**: repetirla devuelve la misma
respuesta sin aplicarla dos veces (idempotencia).

### Paleta y diseño

Paleta "Grimorio": fondo violeta noche (`#0d0b16`), superficies `#1b1736`/`#251f4a`, oro (`#f2c14e`) como color de
marca y **un acento por nivel**: esmeralda (Fácil), oro (Normal) y carmesí (Difícil). Cartas con giro 3D, borde
verde y rebote al acertar, sacudida y fallo en rojo al equivocarse, temporizador que parpadea en naranja en los
últimos 10 s. Interfaz usable desde 360 px de ancho y sin dependencias externas de tipografías.

---

## 2. Arquitectura

```
Internet ─HTTPS─► Cloudflare ─túnel─► cloudflared ─► frontend ─► nginx ─► backend ─► PostgreSQL
                                                    (Django)   (API    (Django REST
                                                               interna)  + JWT)
```

- **backend**: contenedor que expone **solo APIs JSON** (Django REST Framework). Autentica con **JWT**
  (access 15 min + refresh 24 h, con lista negra al cerrar sesión). Contiene toda la lógica del juego.
- **nginx**: la única entrada al backend. Reenvía `/api/` y responde 404 a todo lo demás; limita los intentos
  sobre `/api/auth/`. No publica puertos.
- **frontend**: Django con plantillas, HTML/CSS/JS, **sin base de datos**. Consume la API por la dirección
  interna que genera Nginx, definida en `frontend/.env` como `API_BASE_URL=http://nginx/api`. Guarda los JWT
  en la **sesión del servidor** (cookie `HttpOnly`): el navegador nunca ve los tokens.
- **cloudflared**: túnel de Cloudflare con tu dominio. Es lo único visible desde internet y lo es por una
  conexión **saliente**: ningún contenedor publica puertos en el host.
- **db**: PostgreSQL 16, solo alcanzable desde el backend.
- **Usuario de servicio** (`svc_frontend`): cuenta de privilegios básicos creada por `setup.sh` con la que el
  frontend consulta datos públicos (clasificación, catálogo de niveles) cuando nadie ha iniciado sesión. No es
  staff ni superusuario, no tiene permisos de modelo y la API solo le permite lectura.

Los diagramas (recorrido de la petición, redes, volúmenes, secuencia de login y de una jugada, matriz de
conectividad y permisos por endpoint) están en **[DIAGRAMA.md](DIAGRAMA.md)**.

### Redes y volúmenes

| Red | Tipo | Servicios |
|---|---|---|
| `edge-net` | interna | cloudflared ↔ frontend |
| `app-net` | interna | frontend ↔ nginx |
| `api-net` | interna | nginx ↔ backend |
| `db-net` | interna | backend ↔ db |
| `egress-net` | con salida | solo cloudflared (llegar a Cloudflare) |

| Volumen | Contenido |
|---|---|
| `pgdata` | datos de PostgreSQL |
| `frontend_sessions` | sesiones del frontend (JWT del lado del servidor) |
| `frontend_static` | estáticos generados por `collectstatic` (servidos por WhiteNoise) |

Con `COMPOSE_PROJECT_NAME`/`name: grupo1` los nombres reales son `grupo1_pgdata`, `grupo1_db-net`, etc. No hay
`container_name` fijo, de modo que el proyecto convive con otros en el mismo servidor.

### Endurecimiento aplicado

Procesos sin root (uid 10001) · `cap_drop: ALL` · `no-new-privileges` · sistema de archivos de solo lectura en
backend, frontend y nginx (con `tmpfs` en `/tmp`) · límites de CPU/memoria por servicio · logs rotados
(10 MB × 3) · healthchecks en **todos** los servicios y `depends_on: service_healthy` · `DEBUG=False` y
Gunicorn (nunca `runserver`) · secretos solo en `.env` (fuera del repositorio) · CSP estricta en el frontend
(sin scripts ni estilos en línea) · `check --deploy` sin advertencias críticas.

### Decisiones que difieren de la guía (y por qué)

La guía de referencia usa un único servicio Django + proxy con Caddy/Nginx publicando 80/443. Este proyecto,
por decisión del grupo, separa frontend y backend:

- El proxy es **Nginx** y es la puerta de la **API** (no del sitio completo). Los estáticos del frontend los sirve
  WhiteNoise desde el volumen `frontend_static` (equivalente al volumen `static` de la guía).
- El HTTPS y la redirección HTTP→HTTPS los hace **Cloudflare** (activar *Always Use HTTPS*). Como el túnel es
  saliente, en el firewall del servidor basta el puerto **22**; los puertos 80/443 no se abren.
- La guía pide `/salud/` y las rutas mínimas: existen en el frontend (`/salud/`) y en la API (`/api/salud/`).
- No hay Django admin (el backend es solo API); para la demostración de recuperación se borran datos con
  `manage.py shell` (ver §8.5).

---

## 3. Estructura del repositorio

```
Seven-Deadly-Memory/
├── README.md · DIAGRAMA.md · CREDITOS.md · .gitignore
├── infrastructure/
│   ├── compose.yaml            # servicios, redes, volúmenes, healthchecks, límites
│   ├── compose.local.yaml      # override opcional: publica frontend/nginx solo en 127.0.0.1
│   ├── setup.sh                # genera .env, levanta todo y crea el usuario de servicio
│   ├── .env.example            # POSTGRES_*, TUNNEL_TOKEN, COMPOSE_PROFILES
│   └── nginx/ (nginx.conf, proxy_params.inc)
├── backend/                    # API: Django REST + JWT
│   ├── Dockerfile · entrypoint.sh · requirements.txt · .env.example
│   ├── config/                 # settings, urls, wsgi, formato de errores
│   ├── cuentas/                # registro/login JWT, perfil, audio, usuario de servicio
│   └── juego/                  # modelos, niveles, lógica, servicios, endpoints, tests
├── frontend/                   # Django con plantillas, sin base de datos
│   ├── Dockerfile · entrypoint.sh · requirements.txt · .env.example   # ← API_BASE_URL
│   ├── config/
│   └── web/                    # views, cliente de la API, plantillas, CSS, JS, tests
├── respaldos/                  # copias pg_dump (ignoradas por git)
└── docs/                       # etapas 1–4, bocetos y evidencias
```

---

## 4. Puesta en marcha rápida

Requisitos: Ubuntu Server con **Docker Engine** y el plugin **Docker Compose v2**.

```bash
cd Seven-Deadly-Memory/infrastructure
./setup.sh
```

El script:

1. Verifica Docker y Compose.
2. Pide el **dominio** y el **token del túnel** y crea `infrastructure/.env`, `backend/.env` y `frontend/.env`
   con secretos aleatorios (permisos 600).
3. Construye y levanta los servicios esperando a que estén *healthy*.
4. **Crea el usuario de servicio** de la API (privilegios básicos) con el comando
   `manage.py crear_usuario_servicio`.
5. Comprueba la cadena frontend → nginx → backend → base de datos.

Variantes: `DOMINIO=juego.midominio.com TUNNEL_TOKEN=eyJ... ./setup.sh --yes` (sin preguntas) ·
`./setup.sh --sin-tunel` (pruebas sin cloudflared) · `./setup.sh --solo-env` (solo genera los `.env`).

### Configurar el túnel de Cloudflare

1. Cloudflare → **Zero Trust → Networks → Tunnels → Create a tunnel → Cloudflared**; copia el **token**.
2. En **Public hostname** agrega: *Subdomain/Domain* = tu dominio; *Service* = **HTTP** `frontend:8000`.
3. En el dominio activa **SSL/TLS → Edge Certificates → Always Use HTTPS**.
4. Pon el token en `infrastructure/.env` (`TUNNEL_TOKEN=...`, `COMPOSE_PROFILES=tunnel`) y ejecuta
   `docker compose up -d`.

### Probar sin túnel (depuración)

```bash
cd infrastructure
docker compose -f compose.yaml -f compose.local.yaml up -d
curl http://127.0.0.1:8000/salud/?profundo=1     # frontend → nginx → backend → db
curl http://127.0.0.1:8080/api/salud/            # API a través de nginx
```

Con ese override las cookies seguras no viajan por HTTP: en `frontend/.env` usa `COOKIE_SECURE=0` solo para
pruebas locales.

### Comandos habituales

```bash
cd infrastructure
docker compose ps                         # estado y salud
docker compose logs -f backend            # logs (también: frontend, nginx, db, cloudflared)
docker compose restart frontend           # reiniciar un servicio
docker compose up -d --build backend      # reconstruir y redesplegar solo el backend
docker compose down                       # detener (conserva los volúmenes). NUNCA usar -v si quieres los datos
```

---

## 5. Variables de entorno

Los `.env` reales **no se suben** (están en `.gitignore`); el repositorio solo trae los `.env.example`.

| Archivo | Variable | Descripción |
|---|---|---|
| `infrastructure/.env` | `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Base de datos (Compose las pasa al backend) |
| | `TUNNEL_TOKEN` | Token del túnel de Cloudflare |
| | `COMPOSE_PROFILES` | `tunnel` activa cloudflared; vacío = sin túnel |
| `backend/.env` | `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS` | Django |
| | `JWT_SIGNING_KEY`, `JWT_ACCESS_MINUTES`, `JWT_REFRESH_HOURS` | Firma y vida de los JWT |
| | `API_SERVICE_USER`, `API_SERVICE_PASSWORD` | Usuario de servicio (igual que en el frontend) |
| `frontend/.env` | **`API_BASE_URL`** | **Dirección base de la API: `http://nginx/api`** |
| | `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` | Tu dominio público |
| | `API_SERVICE_USER`, `API_SERVICE_PASSWORD` | Credenciales del usuario de servicio |
| | `COOKIE_SECURE`, `FRONTEND_SSL_REDIRECT` | Cookies solo HTTPS (1) · redirección HTTPS en Django (0 = la hace Cloudflare) |

---

## 6. API del backend y rutas del frontend

**Backend** (solo accesible vía Nginx; JWT salvo donde se indica):

| Método | Ruta | Función |
|---|---|---|
| GET | `/api/salud/` | 200 si la base responde (público) |
| POST | `/api/auth/registro/` · `/api/auth/login/` · `/api/auth/refresh/` · `/api/auth/logout/` | Cuentas y tokens (públicos) |
| GET | `/api/auth/yo/` · `/api/perfil/` · `/api/historial/?pagina=N` | Datos del jugador |
| GET, PUT | `/api/preferencias-audio/` | Volúmenes y silencio, guardados en el perfil |
| GET | `/api/niveles/` · `/api/clasificacion/?nivel=` | Catálogo y top 10 por dificultad |
| GET | `/api/partidas/en-curso/` | Partida activa del jugador |
| POST | `/api/partidas/nueva/` | Crea partida (409 si hay una en curso sin `confirmar`) |
| GET | `/api/partidas/<uuid>/estado/` | Estado público y segundos restantes (404 si es ajena) |
| POST | `/api/partidas/<uuid>/accion/` | Jugada `{seq, tipo:"voltear", pos}` |
| POST | `/api/partidas/<uuid>/abandonar/` | Abandono (idempotente) |

**Frontend**: `/` · `/instrucciones/` · `/jugar/` · `POST /partidas/nueva/` · `/partidas/<uuid>/` ·
`/partidas/<uuid>/resultado/` · `/perfil/` · `/historial/` · `/clasificacion/?nivel=` · `/cuentas/registro/` ·
`/cuentas/login/` · `POST /cuentas/logout/` · `/salud/` (`?profundo=1` verifica también nginx → backend → db) y los
proxys `/api/partidas/<uuid>/{estado,accion,abandonar}/` que usa el JavaScript del juego.

---

## 7. Despliegue en el servidor (16 pasos)

Cada paso produce una evidencia. Guarda las capturas en `docs/evidencias/despliegue/` con el nombre indicado.
*Todos los comandos se ejecutan en `infrastructure/` salvo que se indique otra cosa.*

| N.° | Paso | Comando / acción | Evidencia (archivo) |
|:-:|---|---|---|
| 1 | Construir las imágenes | `docker compose build` | `P01_build.png` |
| 2 | Ejecutar con Compose | `docker compose up -d` · `docker compose ps` | `P02_ps.png` |
| 3 | Redes internas y puertos | `docker network ls` · `docker network inspect grupo1_db-net` · `docker compose ps` (columna PORTS vacía) | `P03_redes.png` |
| 4 | Volúmenes | `docker volume ls` (`grupo1_pgdata`, `…_frontend_sessions`, `…_frontend_static`) | `P04_volumenes.png` |
| 5 | Variables de entorno | `.env` creados por `setup.sh` desde los `.env.example` | `P05_env.png` (sin mostrar secretos) |
| 6 | Migraciones y estáticos | `docker compose exec backend python manage.py migrate` · los estáticos los genera el entrypoint del frontend | `P06_migrate.png` |
| 7 | Servidor Linux preparado | usuario no root, llave SSH, Docker desde el repo oficial, `sudo ufw allow 22/tcp && sudo ufw enable` | `P07_servidor.png` |
| 8 | Dominio, `DEBUG=False`, hosts | dominio en `DJANGO_ALLOWED_HOSTS`/`CSRF_TRUSTED_ORIGINS` · `docker compose exec frontend python manage.py check --deploy` y lo mismo en `backend` | `P08_check_deploy.png` |
| 9 | Secretos fuera del repo | `git check-ignore -v backend/.env frontend/.env infrastructure/.env` | `P09_gitignore.png` |
| 10 | PostgreSQL sin exposición | `docker compose ps db` sin PORTS · desde otra red: `nmap -p 5432 <ip>` cerrado | `P10_postgres.png` |
| 11 | Acceso desde otra red | abrir `https://<dominio>` con datos móviles (candado HTTPS) | `P11_https.png` |
| 12 | Logs y diagnóstico | `docker compose logs -f backend` · `docker compose logs nginx` | `P12_logs.png` |
| 13 | Iniciar, detener, reiniciar | `docker compose stop frontend` · `start frontend` · `restart frontend` | `P13_ciclo.png` |
| 14 | Actualizar conservando datos | ver §8.4 | `P14_actualizar.png` |
| 15 | Respaldar y recuperar | ver §8.5 | `P15_respaldo.png` |
| 16 | Persistencia al recrear | `docker compose down` (sin `-v`) · `docker compose up -d` · los usuarios y partidas siguen | `P16_persistencia.png` |

**Prueba del aislamiento de redes** (evidencia de «los contenedores solo tienen la red que necesitan»):

```bash
# El frontend NO puede llegar a la base de datos ni al backend (solo a nginx):
docker compose exec frontend python -c "import socket; socket.create_connection(('db',5432),3)"      # falla
docker compose exec frontend python -c "import socket; socket.create_connection(('backend',8000),3)" # falla
docker compose exec frontend python -c "import urllib.request as u; print(u.urlopen('http://nginx/api/salud/').read())"  # ok
# El backend no tiene salida a internet:
docker compose exec backend python -c "import urllib.request as u; u.urlopen('https://example.com', timeout=4)"  # falla
# Nada escucha en el host salvo SSH:
sudo ss -tlnp
```
Captura: `P17_aislamiento.png`.

---

## 8. Administración y evidencias de arquitectura






### 8.1 Evidencias de la tabla 7.1 de la guía

| Evidencia | Comandos | Archivo |
|---|---|---|
| Arquitectura del procesador | `uname -m` · `lscpu` | `A01_cpu.png` |
| RAM y almacenamiento | `free -h` · `df -h` | `A02_ram_disco.png` |
| Kernel (host = contenedor) | `uname -r` · `docker compose exec backend uname -r` | `A03_kernel.png` |
| Imagen, contenedor y VM | `docker images` · `docker compose ps` · `docker history grupo1-backend` | `A04_imagenes.png` |
| Procesos vistos desde el host | `docker compose top backend` · `ps aux \| grep gunicorn` | `A05_procesos.png` |
| Servicios, redes, puertos, volúmenes | `docker compose ps` · `docker network inspect grupo1_api-net` · `docker volume ls` | `A06_servicios.png` |
| Consumo de recursos | `docker stats --no-stream` (en reposo y bajo carga) | `A07_stats.png` |
| Límites de recursos | bloque `deploy.resources.limits` de `compose.yaml` · columna LIMIT de `docker stats` | `A08_limites.png` |

### 8.2 Prueba de carga (desde otra computadora, solo contra el servidor propio)

```bash
sudo apt install apache2-utils
ab -n 300 -c 10 "https://<dominio>/clasificacion/?nivel=facil"      # repetir 3 veces
ab -n 300 -c 20 "https://<dominio>/clasificacion/?nivel=facil"      # doble concurrencia
```

Durante cada ejecución, en el servidor: `docker stats --no-stream`. Registra los resultados:

| Prueba | -c | Req/s | Tiempo medio (ms) | Fallidas | CPU frontend | MEM frontend | CPU backend | MEM backend | CPU db | MEM db |
|---|:-:|---|---|---|---|---|---|---|---|---|
| 1 | 10 | | | | | | | | | |
| 2 | 10 | | | | | | | | | |
| 3 | 10 | | | | | | | | | |
| 4 | 20 | | | | | | | | | |
| 5 | 20 | | | | | | | | | |
| 6 | 20 | | | | | | | | | |

Explicación (completar): relación entre solicitudes atendidas, recursos de la VM y los límites de cada contenedor.
`/clasificacion/` recorre la cadena completa (túnel → frontend → nginx → backend → PostgreSQL).

### 8.3 Fallo controlado (elegir uno)

| Opción | Cómo provocarlo | Qué observar |
|---|---|---|
| Base de datos caída | `docker compose stop db` | `curl https://<dominio>/salud/?profundo=1` → 503; `docker compose logs backend`; `docker compose ps` |
| Host no permitido | quitar el dominio de `DJANGO_ALLOWED_HOSTS` en `frontend/.env` y `docker compose up -d frontend` | respuesta 400 (Bad Request) |
| Variable mal escrita | cambiar `API_BASE_URL` a `http://nginx2/api` | página 503 «El servidor del juego no responde»; `docker compose logs frontend` |
| Memoria insuficiente | bajar `memory` de `backend` a `32M` | reinicios; `docker inspect --format '{{.State.OOMKilled}}' <contenedor>` |

Documentar: síntoma visible · evidencia (logs, códigos HTTP, `docker compose ps`) · causa · corrección ·
verificación. Archivo: `F01_fallo_controlado.png`.

### 8.4 Actualizar conservando los datos

```bash
git pull                                   # o copiar los archivos nuevos con scp
docker compose build backend frontend
docker compose up -d backend frontend      # migra solo (entrypoint) y no toca pgdata
docker compose ps                          # todo healthy; usuarios y partidas siguen
```

Nginx resuelve `backend` en cada petición, por lo que recrear el backend no deja a Nginx apuntando a una IP vieja.

### 8.5 Respaldo y recuperación

```bash
# 1) Jugar y registrar una partida con el usuario de prueba
# 2) Respaldo (formato personalizado de PostgreSQL) y copia FUERA del servidor
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > ../respaldos/respaldo_$(date +%F_%H%M).dump
scp ../respaldos/respaldo_*.dump usuario@mi-pc:/ruta/segura/          # ejecutar desde tu PC o hacia tu PC

# 3) Borrar un dato de prueba
docker compose exec backend python manage.py shell -c \
  "from juego.models import Partida; print(Partida.objects.filter(usuario__username='prueba').delete())"

# 4) Restaurar
docker compose exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists' < ../respaldos/respaldo_AAAA-MM-DD_HHMM.dump

# 5) Comprobar que el dato volvió (historial del usuario de prueba en la web)
```
Evidencias: `R01_respaldo.png`, `R02_borrado.png`, `R03_restauracion.png`, `R04_copia_externa.png`.

---

## 9. Pruebas

### 9.1 Pruebas automatizadas (se ejecutan dentro de los contenedores)

```bash
docker compose exec backend  python manage.py test      # 50 pruebas: lógica, tiempo, idempotencia, privacidad, JWT, usuario de servicio
docker compose exec frontend python manage.py test      # 23 pruebas: sesión, proxys, refresco de token, CSRF, degradación si la API cae
```

Cobertura mínima exigida por la guía: lógica central del juego, cálculo de puntaje, finalización por tiempo,
rechazo de acciones tras el final, idempotencia de jugadas duplicadas y privacidad entre usuarios.
Captura de la salida: `T01_tests_backend.png`, `T02_tests_frontend.png`.

### 9.2 Pruebas comunes (formato 8.2 de la guía)

Completar «Resultado obtenido» y, si hubo fallo, «Corrección aplicada».

| ID | Prueba | Procedimiento | Resultado esperado | Resultado obtenido | Corrección aplicada |
|---|---|---|---|---|---|
| C01 | Registro | Usuario válido; repetir usuario; contraseña débil | Cuenta creada; errores claros | | |
| C02 | Autenticación y cierre | Iniciar sesión, cerrar sesión y abrir `/jugar/` | Redirige al inicio de sesión | | |
| C03 | Privacidad | Abrir la URL de una partida de otro usuario | 404 | | |
| C04 | Partida completa | Jugar en Fácil de principio a fin | Resultado y puntaje correctos | | |
| C05 | Tres niveles | Comparar tablero, tiempo y fallos | Coinciden con la tabla de §1 | | |
| C06 | Victoria y derrota | Forzar cada resultado | Estado final correcto y bloqueo de acciones | | |
| C07 | Tiempo agotado | Dejar correr el tiempo | `TIEMPO_AGOTADO`, puntaje 0 | | |
| C08 | Cálculo de puntaje | Comparar con la fórmula manual | Iguales | | |
| C09 | Recarga | Recargar a mitad de partida | Mismo estado y tiempo; no se crea otra partida | | |
| C10 | Envío duplicado | Repetir una jugada con la consola del navegador | No se duplica jugada, partida ni puntaje | | |
| C11 | Historial y clasificación | Jugar varias partidas en distintos niveles | Listados correctos y separados por nivel | | |
| C12 | Controles de audio | Silenciar, ajustar volúmenes, recargar | Preferencias conservadas; audio tras interacción | | |
| C13 | Computadora y teléfono | Jugar en ambos | Interfaz usable y controles adecuados | | |
| C14 | Usuarios simultáneos | Dos usuarios a la vez | Sus partidas no se mezclan | | |
| C15 | Persistencia | `docker compose down` y `up -d` | Usuarios y partidas siguen | | |
| C16 | Acceso público HTTPS | Abrir la URL desde otra red; probar `http://` | Candado válido; HTTP redirige a HTTPS | | |
| C17 | Respaldo y recuperación | Procedimiento de §8.5 | El dato borrado vuelve | | |

### 9.3 Pruebas específicas del Memory Game

| ID | Caso | Resultado esperado | Resultado obtenido | Evidencia |
|---|---|---|---|---|
| M1 | Voltear la misma carta dos veces | La segunda acción se rechaza sin contar fallo | | |
| M2 | Voltear una carta ya emparejada | 400 con mensaje; estado sin cambios | | |
| M3 | Ver el tablero en la pestaña **Red** del navegador | La respuesta JSON no contiene el orden completo | | |
| M4 | Alcanzar fallos permitidos + 1 | `PERDIDA`; nuevas acciones responden 409 | | |
| M5 | Encontrar todas las parejas | `GANADA` y puntaje según la fórmula | | |
| M6 | Dejar correr el tiempo | `TIEMPO_AGOTADO`; puntaje 0 | | |

*(Los casos M1–M6, C01–C03, C05, C08–C12 y C14 tienen además una prueba automatizada en
`backend/juego/tests.py` / `backend/cuentas/tests.py`; el nombre de la prueba lleva el ID. El resto se prueba a mano.)*

### 9.4 Evidencias visuales del juego

Capturas o video de: los tres niveles con sus tableros distintos (`J01_facil.png`, `J02_normal.png`,
`J03_dificil.png`), victoria / derrota / tiempo agotado (`J04…J06`), la pestaña Red mostrando que no llega el
orden completo (`J07_red.png`), historial (`J08`), clasificación por nivel (`J09`) y el teléfono (`J10`).

---

## 10. Usuario de prueba

| Usuario | Contraseña | Dónde se creó |
|---|---|---|
| | | Registro en `https://<dominio>/cuentas/registro/` |

URL pública: `https://<dominio>`

---

## 11. Bitácora de uso de IA

Anexo del informe técnico. Registrar las consultas relevantes.

| Fecha | Consulta realizada | Recomendación recibida | Decisión (incorporar, modificar o descartar) | Verificación realizada |
|---|---|---|---|---|
| 2026-12-09 | Separar el proyecto Django en frontend, API con JWT, Nginx y túnel de Cloudflare con redes mínimas | Frontend Django que guarda el JWT en la sesión del servidor, Nginx como puerta de la API, redes internas por par de servicios, usuario de servicio con privilegios básicos | Incorporada con cambios | 73 pruebas automatizadas, prueba de integración con Postgres + Nginx reales, revisión del grupo |
| | | | | |

---

## 12. Lista final de verificación

**Juego**
- [ ] Reglas de la ficha completas y validadas en el servidor
- [ ] Tres niveles con los parámetros de la ficha
- [ ] Temporizador del servidor; la recarga no reinicia el tiempo
- [ ] Victoria, derrota, tiempo agotado y abandono bloquean acciones
- [ ] Puntaje calculado en el servidor una sola vez
- [ ] Sonidos, música y controles de audio; `CREDITOS.md`

**Django**
- [ ] Registro, inicio y cierre de sesión; datos privados por usuario
- [ ] Historial, estadísticas y clasificación por nivel
- [ ] Interfaz usable en teléfono (≥ 360 px)
- [ ] Al menos 10 pruebas automatizadas que pasan dentro del contenedor

**Docker e infraestructura**
- [ ] Dockerfile con usuario no root
- [ ] Compose con proxy, backend, frontend y db; redes internas; volúmenes; healthchecks
- [ ] `.env` fuera del repositorio y `.env.example` completo
- [ ] Gunicorn, `DEBUG=False`, estáticos servidos, límites de recursos

**Despliegue y administración**
- [ ] URL pública con HTTPS probada desde otra red
- [ ] PostgreSQL sin puertos publicados
- [ ] Evidencias de CPU, RAM, disco, kernel y `docker stats`
- [ ] Prueba de carga repetida y registrada
- [ ] Fallo controlado documentado
- [ ] Actualización conservando los datos
- [ ] Respaldo restaurado con éxito y copia fuera del servidor

**Entrega**
- [ ] Repositorio con commits de todos los integrantes
- [ ] README, informe técnico (mínimo 15 páginas) y bitácora de IA
- [ ] Presentación lista y defensa ensayada (35 min)
- [ ] Usuario de prueba indicado en este README
