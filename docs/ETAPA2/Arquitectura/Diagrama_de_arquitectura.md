# Diagrama de arquitectura

## 1. Introducción

La arquitectura de Seven Deadly Memory describe cómo se comunican los componentes necesarios para ejecutar el sistema. Está organizada mediante servicios que trabajan conjuntamente para mostrar el juego, procesar las acciones del usuario y almacenar la información.

## 2. Diagrama de arquitectura

```mermaid
flowchart TD
    A["Navegador"]
    B["Internet (HTTPS)"]
    C["Proxy inverso<br/>Caddy o Nginx"]
    D["Gunicorn + Django"]
    E[("PostgreSQL")]
    F[("Volumen pgdata")]
    G[("Volumen static")]

    A --> B
    B --> C
    C --> D
    D --> E
    E --- F
    C --- G
```

## 3. Descripción de los componentes

| Componente | Función |
|---|---|
| Navegador | Muestra el juego, captura las acciones del jugador y reproduce el audio. |
| Proxy inverso (Caddy o Nginx) | Gestiona HTTPS, redirige HTTP a HTTPS, sirve los archivos estáticos y reenvía las solicitudes a Gunicorn. |
| Web (Gunicorn + Django) | Ejecuta la aplicación y procesa las solicitudes mediante varios procesos trabajadores. |
| Base de datos (PostgreSQL) | Guarda usuarios, partidas y catálogos. |
| Volumen pgdata | Conserva los datos aunque se recree el contenedor de la base de datos. |
| Volumen static | Almacena los archivos estáticos generados por collectstatic para que sean servidos por el proxy. |

## 4. Puertos y redes

| Componente | Puertos y conexión |
|---|---|
| Navegador | Se conecta mediante HTTPS al puerto 443. |
| Proxy inverso | Es el único servicio que publica los puertos 80 y 443. Utiliza la red frontend. |
| Gunicorn + Django | Escucha en el puerto 8000 sin publicarlo. Se conecta a las redes frontend y backend. |
| PostgreSQL | Utiliza el puerto 5432 únicamente en la red backend interna, sin exposición pública. |
| Volúmenes | Permiten conservar los datos de la base de datos y los archivos estáticos. |

## 5. Funcionamiento general

1. El usuario accede al sistema desde el navegador.
2. La conexión se realiza mediante HTTPS.
3. El proxy inverso recibe las solicitudes y las dirige a Gunicorn + Django.
4. Django procesa las solicitudes y ejecuta la lógica del juego.
5. PostgreSQL almacena y consulta la información necesaria.
6. Los volúmenes permiten conservar los datos y los archivos estáticos.

## 6. Conclusión

La arquitectura permite que los componentes de Seven Deadly Memory trabajen de manera organizada. El navegador presenta el juego, Django procesa las operaciones, PostgreSQL almacena la información y el proxy inverso administra las conexiones y los archivos estáticos.
