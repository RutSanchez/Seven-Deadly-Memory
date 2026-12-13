# DIAGRAMA.md · Arquitectura de Seven Deadly Memory

Grupo 1 · Memory Game · Proyecto Final de Arquitectura de Computadoras.

Este documento muestra **cómo viaja una petición** desde internet hasta la base de datos y **qué
contenedor puede hablar con cuál** (redes, volúmenes y puertos). Los diagramas están en Mermaid y se
ven directamente en GitHub/GitLab.

## 1. Recorrido completo de una petición

Alguien entra por internet al dominio → el túnel lo lleva al **frontend** → el frontend consume
**internamente** la dirección que genera **Nginx** (`API_BASE_URL=http://nginx/api`) → Nginx reenvía al
**backend** (solo API + JWT) → el backend consulta **PostgreSQL**.

```mermaid
flowchart LR
    U["Jugador<br/>navegador / teléfono"]
    CF["Cloudflare<br/>dominio propio + HTTPS"]

    subgraph SRV["Servidor Ubuntu · Docker Compose (proyecto grupo1) · sin puertos publicados"]
        direction LR
        T["cloudflared<br/>túnel · TUNNEL_TOKEN"]
        F["frontend<br/>Django + plantillas<br/>:8000"]
        N["nginx<br/>puerta interna de la API<br/>:80"]
        B["backend<br/>Django REST + JWT<br/>Gunicorn :8000"]
        D[("db<br/>PostgreSQL 16<br/>:5432")]
    end

    U -- "HTTPS 443" --> CF
    CF -- "túnel (conexión saliente)" --> T
    T -- "http://frontend:8000" --> F
    F -- "API_BASE_URL<br/>http://nginx/api" --> N
    N -- "http://backend:8000/api" --> B
    B -- "SQL 5432" --> D
```

> Nadie, salvo el frontend, puede llegar a Nginx; nadie, salvo Nginx, puede llegar al backend; nadie,
> salvo el backend, puede llegar a la base de datos.

## 2. Redes, volúmenes y exposición

Cada red conecta **solo** a los servicios que necesitan hablarse. Las cuatro redes de la cadena son
`internal: true` (sin salida a internet). La única con salida es `egress-net`, que usa solo el túnel
para llegar a Cloudflare.

```mermaid
flowchart TB
    subgraph egress["egress-net · con salida a internet"]
        CFD["cloudflared"]
    end
    subgraph edge["edge-net · interna"]
        CFD2["cloudflared"]
        FE1["frontend"]
    end
    subgraph app["app-net · interna"]
        FE2["frontend"]
        NG1["nginx"]
    end
    subgraph api["api-net · interna"]
        NG2["nginx"]
        BE1["backend"]
    end
    subgraph dbn["db-net · interna"]
        BE2["backend"]
        DB["db"]
    end

    VS[("frontend_sessions<br/>frontend_static")]
    VP[("pgdata")]
    FE1 --- VS
    DB --- VP
```

| Servicio | Redes | Puertos | Volúmenes | Usuario / privilegios | Límite |
|---|---|---|---|---|---|
| `cloudflared` | `edge-net`, `egress-net` | ninguno publicado | — | no root, `cap_drop: ALL` | 0.5 CPU · 128 MB |
| `frontend` | `edge-net`, `app-net` | `8000` solo interno | `frontend_sessions`, `frontend_static` | uid 10001, FS de solo lectura | 0.75 CPU · 256 MB |
| `nginx` | `app-net`, `api-net` | `80` solo interno | `nginx.conf` (solo lectura) | workers sin privilegios, FS de solo lectura | 0.5 CPU · 64 MB |
| `backend` | `api-net`, `db-net` | `8000` solo interno | — | uid 10001, FS de solo lectura | 1.0 CPU · 384 MB |
| `db` | `db-net` | `5432` solo interno | `pgdata` | usuario `postgres` | 1.0 CPU · 512 MB |

**Matriz de conectividad** (quién puede abrir una conexión hacia quién):

| Origen \ Destino | frontend | nginx | backend | db | internet |
|---|:-:|:-:|:-:|:-:|:-:|
| **cloudflared** | ✅ | ❌ | ❌ | ❌ | ✅ (solo Cloudflare) |
| **frontend** | — | ✅ | ❌ | ❌ | ❌ |
| **nginx** | ❌ | — | ✅ | ❌ | ❌ |
| **backend** | ❌ | ❌ | — | ✅ | ❌ |
| **db** | ❌ | ❌ | ❌ | — | ❌ |

## 3. Secuencia: inicio de sesión y una jugada

El navegador **nunca ve el JWT**: el frontend lo guarda en la **sesión del servidor** (cookie `HttpOnly`) y
lo añade en cada llamada a la API.

```mermaid
sequenceDiagram
    autonumber
    actor J as Jugador (navegador)
    participant F as frontend
    participant N as nginx
    participant B as backend (API + JWT)
    participant D as PostgreSQL

    J->>F: POST /cuentas/login/ (usuario, contraseña)
    F->>N: POST /api/auth/login/
    N->>B: reenvía (límite de intentos)
    B->>D: valida credenciales
    B-->>F: access JWT + refresh JWT
    F-->>J: cookie de sesión HttpOnly (sin tokens)

    J->>F: POST /partidas/nueva/ (nivel)
    F->>N: POST /api/partidas/nueva/ · Authorization: Bearer access
    N->>B: reenvía
    B->>D: crea partida (orden barajado PRIVADO)
    B-->>J: 201 id de la partida (vía frontend)

    loop cada carta volteada
        J->>F: POST /api/partidas/{id}/accion/ {seq, pos} + CSRF
        F->>N: mismo cuerpo + Bearer access
        N->>B: reenvía
        B->>D: valida, guarda movimiento, calcula estado y tiempo
        B-->>J: solo las cartas visibles/emparejadas, nunca el tablero completo
    end

    Note over F,B: Si el access vence (401), el frontend usa el refresh token,<br/>obtiene un access nuevo y reintenta una vez.
```

## 4. Usuario de servicio (conexión del frontend sin jugador)

Para datos públicos (clasificación, niveles) cuando nadie ha iniciado sesión, el frontend se autentica
con un **usuario de servicio** creado por `infrastructure/setup.sh`. Tiene privilegios básicos: no es
staff ni superusuario, no tiene permisos de modelo, y la API solo le deja leer.

| Endpoint | Anónimo | Jugador (JWT) | Servicio (JWT) |
|---|:-:|:-:|:-:|
| `GET /api/salud/` | ✅ | ✅ | ✅ |
| `POST /api/auth/registro/`, `login/`, `refresh/`, `logout/` | ✅ | ✅ | ✅ |
| `GET /api/niveles/`, `GET /api/clasificacion/` | ❌ 401 | ✅ | ✅ |
| `POST /api/partidas/nueva/`, `…/accion/`, `…/abandonar/`, `GET …/estado/` | ❌ 401 | ✅ (solo las suyas) | ❌ 403 |
| `GET /api/perfil/`, `/api/historial/`, `/api/preferencias-audio/` | ❌ 401 | ✅ | ❌ 403 |

## 5. Dónde vive cada responsabilidad

```mermaid
flowchart LR
    subgraph NAV["Navegador (HTML · CSS · JS)"]
        n1["Dibuja el tablero y animaciones"]
        n2["Captura clics y toques"]
        n3["Muestra el reloj con los segundos del servidor"]
        n4["Sonido y música (Web Audio)"]
    end
    subgraph FRONT["frontend (Django)"]
        f1["Páginas y plantillas"]
        f2["Sesión del servidor con los JWT"]
        f3["CSRF y cabeceras de seguridad"]
        f4["Cliente de la API (API_BASE_URL)"]
    end
    subgraph BACK["backend (DRF)"]
        b1["Autenticación JWT"]
        b2["Barajado Fisher–Yates y validación de jugadas"]
        b3["Reloj oficial, puntaje y estados"]
        b4["Historial, estadísticas y clasificación"]
    end
    NAV --> FRONT --> BACK
```
