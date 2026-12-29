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
- Redis con AOF `everysec` y volumen. Consumidores y publicadores se reconectan solos.
- Reenvío: `python -m yaviene_platform.dead_letters list|replay <canal>`, sin interfaz.
- Compatibilidad: `oasdiff` para OpenAPI y un comparador pequeño propio para los esquemas de eventos, contra la rama base.
- Caso de estudio en `docs/case-study.md` (español e inglés): problema, atributos de calidad con su meta y su medida, diagramas C4 de contexto y contenedores, secuencia de una caída, modos de fallo, alternativas descartadas y cuándo no usar esta arquitectura. Cada cifra enlaza a `docs/results.md`. No se atribuyen usuarios ni uso real.
- README en español con resumen en inglés. Las cifras llevan fecha, máquina y comando.

## Risks / Trade-offs

- [Redis y PostgreSQL tienen una sola instancia] → límite aceptado y documentado: replicarlos no aporta en un entorno local. `docs/production.md` explica qué cambiaría en producción, incluida una clave por dispositivo en vez de la compartida.
- [48 buses no necesitan microservicios] → el README lo dice y explica cuándo bastaría un monolito modular.
- [Docker dispone de 8 GB compartidos] → límites de memoria por contenedor y Grafana opcional.
