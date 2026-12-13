# Diagrama de arquitectura

> **Actualizado.** La arquitectura final (frontend, nginx, backend con JWT, PostgreSQL y túnel de
> Cloudflare, con redes internas separadas) está documentada con diagramas y tablas en
> [`DIAGRAMA.md`](../../../DIAGRAMA.md), en la raíz del proyecto.

Resumen del recorrido de una petición:

Navegador → HTTPS → Cloudflare → túnel (`cloudflared`) → **frontend** (Django) → `http://nginx/api` →
**nginx** → **backend** (Django REST + JWT, Gunicorn) → **PostgreSQL 16**.

La versión inicial de la etapa 2 (Navegador → proxy → Gunicorn/Django → PostgreSQL, todo en un solo servicio
`web`) se separó en frontend y backend para que el backend exponga únicamente APIs.
