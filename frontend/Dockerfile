# ---- FRONTEND: Django (plantillas, sin base de datos) servido por Gunicorn + WhiteNoise ----
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY --chown=app:app . .
# Directorios de escritura (los volúmenes nombrados heredan este propietario).
RUN mkdir -p /app/.sessions /app/staticfiles \
    && chown app:app /app/.sessions /app/staticfiles \
    && chmod 0555 /app/entrypoint.sh

USER app
EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["serve"]
