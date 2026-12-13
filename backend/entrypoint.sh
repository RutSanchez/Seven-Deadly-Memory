#!/bin/sh
# Arranque del backend.
#   serve (por defecto): migra la base, garantiza el usuario de servicio y lanza Gunicorn.
#   cualquier otro comando se ejecuta tal cual (p. ej.: python manage.py test).
set -eu

if [ "${1:-serve}" = "serve" ]; then
    python manage.py migrate --noinput

    # Usuario de servicio con privilegios básicos (idempotente). Lo usa el frontend para
    # leer datos públicos a través de Nginx. Ver: cuentas/management/commands.
    if [ -n "${API_SERVICE_USER:-}" ] && [ -n "${API_SERVICE_PASSWORD:-}" ]; then
        python manage.py crear_usuario_servicio
    fi

    exec gunicorn config.wsgi:application \
        --bind 0.0.0.0:8000 \
        --workers "${GUNICORN_WORKERS:-3}" \
        --worker-tmp-dir /dev/shm \
        --timeout 30 \
        --access-logfile - \
        --error-logfile -
fi

exec "$@"
