# Proposal

## Why

Los demás servicios necesitan datos de rutas, un bus de eventos ordenado y contratos comunes antes de poder avanzar en paralelo.

Historias: H-001, H-002, H-003, H-004.

## What Changes

- Datos de red construidos desde OpenStreetMap.
- Servicio `network` con líneas, detalle y paradas cercanas.
- Librería `platform`: publicación, consumo por partición, migraciones, telemetría y errores HTTP.
- Entorno local con Docker Compose, checks y CI.

## Capabilities

### New Capabilities
- `transit-network`: líneas, trazados y paradas
- `event-delivery`: garantías de entrega y orden entre servicios

### Modified Capabilities

## Impact

Crea `backend/`, `data/`, `infra/`, `compose.yaml` y los flujos de CI.
