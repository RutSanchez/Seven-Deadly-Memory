#!/usr/bin/env bash
# =====================================================================================
# setup.sh · Prepara y arranca Seven Deadly Memory (Ubuntu Server + Docker Compose v2)
#
#   1. Verifica Docker y Docker Compose.
#   2. Crea los .env (infrastructure/, backend/, frontend/) con secretos aleatorios.
#      Pide el DOMINIO público y el TOKEN del túnel de Cloudflare.
#   3. Construye y levanta la pila (con esperas por healthcheck).
#   4. Crea el USUARIO DE SERVICIO de la API (privilegios básicos: sin staff, sin
#      permisos; solo lee datos públicos) con el que el frontend se conecta por Nginx.
#   5. Comprueba la cadena completa frontend → nginx → backend → base de datos.
#
# Uso:
#   ./setup.sh                      interactivo
#   DOMINIO=juego.midominio.com TUNNEL_TOKEN=eyJ... ./setup.sh --yes
#   ./setup.sh --solo-env           solo genera los .env (no construye ni arranca)
#   ./setup.sh --sin-tunel          arranca sin cloudflared (pruebas locales)
#
# Es idempotente: no sobrescribe .env existentes (para rotar claves, bórralos antes).
# =====================================================================================
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(dirname "$AQUI")"
ENV_INFRA="$AQUI/.env"
ENV_BACK="$RAIZ/backend/.env"
ENV_FRONT="$RAIZ/frontend/.env"

AUTO=0; SOLO_ENV=0; SIN_TUNEL=0
for arg in "$@"; do
    case "$arg" in
        --yes|-y) AUTO=1 ;;
        --solo-env) SOLO_ENV=1 ;;
        --sin-tunel) SIN_TUNEL=1 ;;
        -h|--help) sed -n '2,22p' "${BASH_SOURCE[0]}"; exit 0 ;;
        *) echo "Opción desconocida: $arg" >&2; exit 2 ;;
    esac
done

if [ -t 1 ]; then V=$'\e[32m'; A=$'\e[33m'; R=$'\e[31m'; N=$'\e[0m'; else V=; A=; R=; N=; fi
ok()   { echo "${V}✔${N} $*"; }
aviso(){ echo "${A}!${N} $*"; }
fallo(){ echo "${R}✘ $*${N}" >&2; exit 1; }

secreto() { head -c 96 /dev/urandom | base64 | tr -d '/+=\n' | cut -c1-"${1:-48}"; }

# ------------------------------------------------------------------ 1. requisitos
command -v docker >/dev/null 2>&1 || fallo "Docker no está instalado. Instálalo desde el repositorio oficial (docs.docker.com/engine/install/ubuntu)."
docker compose version >/dev/null 2>&1 || fallo "Falta el plugin Docker Compose v2 (docker-compose-plugin)."
ok "Docker $(docker --version | awk '{print $3}' | tr -d ,) y $(docker compose version --short) disponibles"

# ------------------------------------------------------------------ 2. archivos .env
if [ -f "$ENV_INFRA" ] && [ -f "$ENV_BACK" ] && [ -f "$ENV_FRONT" ]; then
    ok "Los archivos .env ya existen: no se modifican"
else
    DOMINIO="${DOMINIO:-}"
    TUNNEL_TOKEN="${TUNNEL_TOKEN:-}"
    if [ "$AUTO" -eq 0 ]; then
        [ -n "$DOMINIO" ] || read -r -p "Dominio público del juego (ej. juego.midominio.com): " DOMINIO
        if [ "$SIN_TUNEL" -eq 0 ] && [ -z "$TUNNEL_TOKEN" ]; then
            read -r -s -p "Token del túnel de Cloudflare (Enter para omitir): " TUNNEL_TOKEN; echo
        fi
    fi
    DOMINIO="${DOMINIO:-localhost}"
    PERFIL="tunnel"
    if [ "$SIN_TUNEL" -eq 1 ] || [ -z "$TUNNEL_TOKEN" ]; then
        PERFIL=""
        TUNNEL_TOKEN="SIN_TUNEL"
        aviso "Sin token de túnel: cloudflared NO se iniciará (edita infrastructure/.env y pon COMPOSE_PROFILES=tunnel cuando lo tengas)."
    fi

    PG_PASS="$(secreto 40)"
    SVC_PASS="$(secreto 40)"
    SVC_USER="svc_frontend"
    COOKIE_SEGURA=1; [ "$DOMINIO" = "localhost" ] && COOKIE_SEGURA=0

    umask 077
    cat > "$ENV_INFRA" <<ENVINFRA
POSTGRES_DB=seven_memory
POSTGRES_USER=seven_memory
POSTGRES_PASSWORD=$PG_PASS
TUNNEL_TOKEN=$TUNNEL_TOKEN
COMPOSE_PROFILES=$PERFIL
ENVINFRA

    cat > "$ENV_BACK" <<ENVBACK
DJANGO_SECRET_KEY=$(secreto 64)
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=backend,localhost,127.0.0.1
JWT_SIGNING_KEY=$(secreto 64)
JWT_ACCESS_MINUTES=15
JWT_REFRESH_HOURS=24
API_SERVICE_USER=$SVC_USER
API_SERVICE_PASSWORD=$SVC_PASS
GUNICORN_WORKERS=3
TIME_ZONE=America/Tegucigalpa
LOG_LEVEL=INFO
ENVBACK

    cat > "$ENV_FRONT" <<ENVFRONT
DJANGO_SECRET_KEY=$(secreto 64)
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=$DOMINIO,localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=https://$DOMINIO,http://localhost:8000
API_BASE_URL=http://nginx/api
API_SERVICE_USER=$SVC_USER
API_SERVICE_PASSWORD=$SVC_PASS
COOKIE_SECURE=$COOKIE_SEGURA
FRONTEND_SSL_REDIRECT=0
GUNICORN_WORKERS=3
TIME_ZONE=America/Tegucigalpa
LOG_LEVEL=INFO
ENVFRONT
    chmod 600 "$ENV_INFRA" "$ENV_BACK" "$ENV_FRONT"
    ok "Archivos .env creados con secretos aleatorios (permisos 600)"
    ok "Dominio configurado: $DOMINIO"
fi

[ "$SOLO_ENV" -eq 1 ] && { ok "Listo (--solo-env)."; exit 0; }

# ------------------------------------------------------------------ 3. construir y levantar
cd "$AQUI"
docker compose config -q || fallo "compose.yaml no es válido (revisa los .env)."
echo "→ Construyendo imágenes y levantando servicios (espera a que estén healthy)…"
docker compose up -d --build --wait --wait-timeout 240
ok "Servicios en ejecución y saludables"
docker compose ps

# ------------------------------------------------------------------ 4. usuario de servicio de la API
echo "→ Creando/actualizando el usuario de servicio de la API (privilegios básicos)…"
docker compose exec -T backend python manage.py crear_usuario_servicio
ok "Usuario de servicio listo (no es staff ni superusuario; solo lee datos públicos)"

# ------------------------------------------------------------------ 5. verificación de la cadena
echo "→ Verificando frontend → nginx → backend → base de datos…"
docker compose exec -T frontend python - <<'PY'
import json, os, sys, urllib.request

base = os.environ["API_BASE_URL"].rstrip("/")

def llamar(ruta, cuerpo=None, token=None):
    cab = {"Accept": "application/json"}
    if cuerpo is not None:
        cab["Content-Type"] = "application/json"
    if token:
        cab["Authorization"] = "Bearer " + token
    req = urllib.request.Request(base + ruta, data=None if cuerpo is None else json.dumps(cuerpo).encode(), headers=cab)
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.load(r)

try:
    assert llamar("/salud/")["ok"], "salud"
    print("  ✔ %s/salud/ responde (base de datos ok)" % base)
    t = llamar("/auth/login/", {"username": os.environ["API_SERVICE_USER"], "password": os.environ["API_SERVICE_PASSWORD"]})
    assert t["usuario"]["servicio"], "la cuenta no es de servicio"
    print("  ✔ el usuario de servicio obtiene un JWT")
    llamar("/clasificacion/", token=t["access"])
    print("  ✔ el JWT abre /clasificacion/ a través de nginx")
except Exception as e:
    print("  ✘ falló la verificación:", e)
    sys.exit(1)
PY
ok "Cadena completa verificada"

echo
if grep -q '^COMPOSE_PROFILES=tunnel' "$ENV_INFRA"; then
    ok "El túnel de Cloudflare está activo. Configura en Zero Trust → Tunnels → Public hostname:"
    echo "    dominio: $(grep -m1 '^DJANGO_ALLOWED_HOSTS=' "$ENV_FRONT" | cut -d= -f2 | cut -d, -f1)    servicio: http://frontend:8000"
else
    aviso "Sin túnel. Para exponerlo: pon TUNNEL_TOKEN y COMPOSE_PROFILES=tunnel en infrastructure/.env y ejecuta 'docker compose up -d'."
fi
