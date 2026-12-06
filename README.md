# Seven Deadly Memory

Proyecto académico de Memory Game desarrollado con Django y PostgreSQL.

## Contenido de esta versión

- Etapas 1 a 3: análisis, diseño e implementación del juego.
- Etapa 4: registro, inicio/cierre de sesión, perfil, historial, estadísticas, clasificación, preferencias de audio por usuario y audio sintetizado con Web Audio API.
- Etapa 5: Dockerfile, Docker Compose y Caddy preparados; falta ejecutar y validar los contenedores en el equipo.
- Etapas 6 a 8: despliegue público, pruebas finales y documentación/defensa aún requieren trabajo.

## Preparar el entorno

1. Abre PowerShell en esta carpeta.
2. Ejecuta `powershell -ExecutionPolicy Bypass -File .\Preparar-Entorno.ps1` para crear `.env` con claves aleatorias.
3. Para la prueba local con Docker, deja `DOMINIO=localhost`.
4. Ejecuta `docker compose up --build`.
5. Abre `https://localhost`. Caddy puede mostrar una advertencia de certificado local durante la primera prueba.
6. Detén con `Ctrl+C`; luego `docker compose down`. No uses `docker compose down -v` si quieres conservar los datos de PostgreSQL.

## Ejecución local sin Docker

El archivo `.env` creado por el script usa `POSTGRES_HOST=db`, adecuado para Compose. Para ejecutar Django directamente en Windows, habrá que configurar un PostgreSQL accesible desde Windows o ajustar temporalmente las variables de entorno para SQLite.

## Seguridad

- No compartas ni subas `.env`.
- No incluyas `db.sqlite3`, contraseñas, tokens ni respaldos con datos reales en entregas públicas.
- PostgreSQL no publica su puerto al exterior en Compose.
- Para despliegue real, configura dominio, `DJANGO_ALLOWED_HOSTS` y `DJANGO_CSRF_TRUSTED_ORIGINS`.

## Audio y créditos

Los efectos de acierto, error, aviso de tiempo, victoria y derrota, además de la música ambiental, se sintetizan en el navegador mediante Web Audio API. Consulta `CREDITOS.md`.

## Validación pendiente

El código se preparó y revisó estáticamente, pero esta copia todavía debe probarse en el entorno Windows del proyecto: migraciones, registro/inicio de sesión, perfil, guardado de preferencias, ranking, sonidos y ejecución de Docker. No se presenta como despliegue ya validado.
