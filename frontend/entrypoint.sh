#!/bin/sh
# serve (por defecto): genera los estáticos en el volumen y lanza Gunicorn.
set -eu

if [ "${1:-serve}" = "serve" ]; then
    python manage.py collectstatic --noinput --clear >/dev/null
    python manage.py clearsessions || true
    exec gunicorn config.wsgi:application \
        --bind 0.0.0.0:8000 \
        --workers "${GUNICORN_WORKERS:-3}" \
        --worker-tmp-dir /dev/shm \
        --timeout 30 \
        --access-logfile - \
        --error-logfile -
fi

exec "$@"
