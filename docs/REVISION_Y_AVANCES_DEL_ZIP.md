# Revisión y avances de Seven Deadly Memory

## Base utilizada
Se conservó el proyecto Seven Deadly Memory del ZIP proporcionado. No se reemplazó su aplicación por la del repositorio de referencia.

## Avances incorporados en esta copia
1. El perfil ahora calcula y muestra el tiempo promedio de las partidas ganadas por cada dificultad.
2. Se agregó una página pública de clasificación con un máximo de diez jugadores por dificultad. Solo considera victorias con puntaje positivo, una entrada por usuario y orden por puntaje descendente, duración ascendente y fecha.
3. Se agregó el enlace a la clasificación desde la pantalla de inicio.
4. Se preparó un Dockerfile para Django/Gunicorn.
5. Se preparó Docker Compose con servicios separados para web, PostgreSQL y Caddy; PostgreSQL no publica su puerto al host.
6. Se preparó Caddy como proxy inverso HTTPS.
7. Se agregó WhiteNoise para servir archivos estáticos recolectados en el contenedor.
8. Se agregó `.dockerignore` y se actualizó `.env.example`.

## Material de referencia
El otro repositorio se consultó únicamente para conocer patrones de infraestructura y funcionalidades. No se copiaron sus archivos de código, imágenes, audio, base de datos ni evidencias. Los archivos de infraestructura de esta copia fueron escritos para Seven Deadly Memory.

## Pendiente antes de considerar terminadas las etapas
- Ejecutar `docker compose up --build` en Docker Desktop y corregir cualquier incompatibilidad del entorno.
- Ejecutar `python manage.py check` y `python manage.py test` dentro del contenedor.
- Probar registro, login, perfil, historial y clasificación con datos reales de prueba.
- Probar ranking con varios usuarios, empates de puntaje y duración.
- Completar audio y preferencias de audio de la etapa 4.
- Definir dominio real y configurar DNS/HTTPS para la etapa 6.
- Ejecutar y documentar pruebas de carga, fallo controlado, respaldo y restauración para etapa 7.
- Completar informe, README definitivo, bitácora de IA, presentación y defensa para etapa 8.

## Validación realizada en esta preparación
Se comprobó sintaxis de los archivos Python modificados. No se ejecutaron pruebas Django ni contenedores Docker en este entorno, por lo que esta copia debe probarse en el equipo local antes de reemplazar el proyecto de trabajo.
