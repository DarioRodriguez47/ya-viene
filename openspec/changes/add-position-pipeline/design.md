# Design

## Context

Usa `yaviene_platform` y el servicio `network`. Ver ADR 2 y 3.

## Goals / Non-Goals

**Goals:** resultados correctos con entregas repetidas; soportar 2 000 posiciones por segundo en un portátil.

**Non-Goals:** guardar el historial de posiciones (nadie lo consulta todavía).

## Decisions

**Tracking no guarda estado en memoria.** Por lote: una consulta trae la última posición de los vehículos, el dominio decide, un pipeline publica y un upsert guarda con `WHERE excluded.recorded_at > recorded_at`. Así un relevo no necesita invalidar cachés.

**Dominio.** `LinePath` precalcula metros locales y distancia acumulada, y ofrece `project(point, near)`. `near` limita la búsqueda a una ventana alrededor del último progreso (−200 m a velocidad máxima × tiempo + 200 m), porque el trazado pasa dos veces cerca de sí mismo en el centro; si la ventana queda fuera de ruta, busca en todo el trazado. `TripTracker.advance(last, report) -> Moved | Ignored(reason)` aplica una lista de reglas (`StaleRule`, `FutureRule`, `OffRouteRule`): cada una devuelve un motivo o nada, sin cadenas de `if`.

**Fallos.** `tracking` espera en la lista Redis `faults:tracking` con BLPOP, así un solo worker recibe cada orden y termina con `os._exit(1)`. Solo se activa con `FAULTS_ENABLED`. Docker lo reinicia.

**Límite de carga.** `ingestion` refresca cada segundo el `lag` más `pending` de sus particiones y decide con ese valor, sin consultar por petición.

**Simulador.** Dominio puro: `VirtualBus.advance(clock) -> report` y `SignalImpairments` como transformación aparte. 8 buses por sentido y línea (48 en total), reporte cada 2 s, en tiempo real.

## Risks / Trade-offs

- [Un relevo tarda hasta 7 s] → la interfaz de operación lo muestra en vez de ocultarlo.
- [El simulador no representa el tráfico real] → se declara en la interfaz y en el README.
