# Proposal

## Why

Es el valor para el pasajero: un rango de llegada honesto, en vivo y con su precisión medida.

Historias: H-001, H-002, H-003, H-004, H-005.

## What Changes

- Servicio `arrivals`: aprende tiempos por tramo, predice y se mide.
- Servicio `live`: WebSocket por línea, estado de la operación y fallos.

## Capabilities

### New Capabilities
- `arrival-prediction`: rangos de llegada y su precisión
- `live-updates`: estado en vivo por línea
- `pipeline-operations`: salud del sistema y fallos provocados

### Modified Capabilities

## Impact

Añade `backend/services/{arrivals,live}` y sus rutas en Caddy.
