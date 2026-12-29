# Design

## Context

La telemetría ya está en `yaviene_platform` y queda inactiva sin endpoint. El sobre del evento lleva `traceparent`.

## Goals / Non-Goals

**Goals:** resultados reproducibles y publicados tal como salgan.

**Non-Goals:** alertas; despliegue en la nube.

## Decisions

- Imagen `grafana/otel-lgtm` en el perfil `observability` de Compose: un contenedor en vez de cinco. Puerto 3300.
- k6 desde Docker, sin instalar nada. Sube hasta 2 000 posiciones por segundo durante un minuto, con el simulador apagado. Umbrales: menos de 1 % de errores y p95 de ingesta menor de 200 ms.
- La prueba de caída usa el mismo endpoint de fallos que la interfaz.
- README en español con resumen en inglés. Las cifras llevan fecha, máquina y comando.

## Risks / Trade-offs

- [Docker dispone de 8 GB compartidos] → límites de memoria por contenedor y Grafana opcional.
