# Proposal

## Why

Las llegadas dependen de saber por dónde va cada bus, aunque el GPS llegue repetido, tarde o con ruido.

Historias: H-001, H-002, H-003, H-004, H-005.

## What Changes

- Servicio `ingestion` con límite de carga.
- Worker `tracking` con dos réplicas.
- Simulador de flota.

## Capabilities

### New Capabilities
- `position-ingestion`: recepción de posiciones
- `vehicle-tracking`: ubicación confiable de cada bus en su línea
- `fleet-simulation`: flota virtual declarada como simulada

### Modified Capabilities

## Impact

Añade `backend/services/{ingestion,tracking,simulator}` y sus entradas en `compose.yaml`.
