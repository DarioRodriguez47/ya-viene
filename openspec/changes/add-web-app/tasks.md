# Tasks

## 1. Base

- [x] 1.1 Crear workspace pnpm en `frontend/` con TypeScript, eslint, vitest y tokens; `node scripts/checks.mjs lint` pasa
  - agente: frontend
  - depende de: ninguna
  - historia: H-001
- [x] 1.2 Implementar `@yaviene/client` con tipos generados; pruebas de reducer, reconexión y diferencia de reloj
  - agente: frontend
  - depende de: 1.1
  - historia: H-001, H-003

## 2. Pantallas

- [x] 2.1 Implementar elección de línea y sentido, hilo y trazado; pruebas de URL compartida y teclado
  - agente: frontend
  - depende de: 1.2
  - historia: H-001, H-005
- [x] 2.2 Implementar llegadas y estado de conexión; pruebas de rango, Llegando, sin buses y desconexión
  - agente: frontend
  - depende de: 2.1
  - historia: H-002, H-003
- [x] 2.3 Implementar operación; pruebas de recuperación, 429 y API caída
  - agente: frontend
  - depende de: 1.2
  - historia: H-004

## 3. Calidad

- [ ] 3.1 Añadir Playwright con axe en escritorio y móvil, Dockerfile y servicio en Caddy; todo en verde y la página abre en `localhost:8080`
  - agente: frontend
  - depende de: 2.2, 2.3
  - historia: H-005
