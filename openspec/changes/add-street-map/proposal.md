# Proposal

## Why

El trazado muestra la geometría real sobre un fondo vacío: cuesta saber por qué parte de la ciudad pasa la línea. Además, con la línea completa a la vista casi no se nota que los buses se mueven.

Historias: H-001, H-002.

## What Changes

- Fondo con las calles, parques y agua de Quito bajo la ruta, las paradas y los buses.
- Acercamiento a la parada elegida, y controles para acercar, alejar, mover y volver a la línea completa.
- Generador reproducible del fondo a partir de un extracto de OpenStreetMap.

## Capabilities

### New Capabilities
- `street-map`: fondo de calles y acercamiento del trazado en la web

### Modified Capabilities

## Impact

`data/` (extracto, generador y pruebas) y `frontend/apps/web` (`features/line` y archivos estáticos). No cambian contratos, servicios, dependencias ni la app móvil.
