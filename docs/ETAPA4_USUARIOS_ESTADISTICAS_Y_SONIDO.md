# Etapa 4. Usuarios, estadísticas y sonido

## Funcionalidades incorporadas

- Registro, inicio y cierre de sesión.
- Perfil de usuario e historial paginado de partidas.
- Resumen de partidas, porcentaje de victorias, mejor puntaje y duración promedio.
- Estadísticas desglosadas por dificultad, incluido el tiempo promedio de victorias.
- Clasificación por dificultad con los mejores resultados.
- Preferencias de audio individuales por usuario: música, efectos y volumen independiente.
- Efectos de acierto, error, aviso de tiempo, victoria y derrota.
- Música ambiental sintetizada en el navegador mediante Web Audio API.
- Créditos y descripción de los recursos en `CREDITOS.md`.

## Persistencia de preferencias

El modelo `PreferenciasAudio` mantiene una relación uno a uno con el usuario. La ruta `cuentas/preferencias-audio/` valida y guarda las opciones enviadas desde el perfil. La migración inicial de la aplicación `cuentas` crea la tabla correspondiente.

## Recursos sonoros

Los tonos y el ambiente se generan por código en `juego/static/juego/js/audio.js`; no se incorporan canciones comerciales ni archivos de audio de terceros. Los navegadores requieren una interacción del usuario antes de permitir reproducción de audio. Por eso, la música comienza después de la primera interacción y el sonido final se puede reproducir desde el botón de resultado.

## Verificación pendiente en el equipo de desarrollo

La implementación debe validarse en el entorno local ejecutando migraciones, pruebas automatizadas y una prueba manual de registro, perfil, guardado de preferencias, partida con pareja correcta/incorrecta, aviso de tiempo y pantalla de resultado. Esta copia no se considera validada hasta completar esas comprobaciones.
