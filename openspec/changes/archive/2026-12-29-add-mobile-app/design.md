# Design

## Context

Reutiliza `@yaviene/client`, que no depende del DOM.

## Goals / Non-Goals

**Goals:** utilidad sin conexión; misma identidad que la web.

**Non-Goals:** publicar en tiendas; notificaciones; funcionar en segundo plano.

## Decisions

- Expo con expo-router y TypeScript estricto. AsyncStorage detrás de un puerto `KeyValueStore`: guarda paradas, la última red y el último snapshot por línea.
- Solo abre el flujo en vivo de las líneas visibles y lo cierra al pasar a segundo plano.
- `visibleArrivals(snapshot, now)` es pura y descarta las vencidas. Se comparte con la web desde `@yaviene/client`.
- Interfaz con componentes nativos y los mismos tokens; objetivos táctiles de 48 px y soporte de texto grande.
- La URL del servidor sale de `EXPO_PUBLIC_API_URL`.
- Verificación: jest con Testing Library, `expo-doctor` y exportación web para revisar pantallas. Aquí no se puede probar en un teléfono real y el README lo dirá.

## Risks / Trade-offs

- [Expo con pnpm da problemas de resolución] → `node-linker=hoisted`.
