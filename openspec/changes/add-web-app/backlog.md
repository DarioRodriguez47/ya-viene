# Backlog

- [ ] 1.1 [frontend] Crear workspace pnpm en `frontend/` con TypeScript, eslint, vitest y tokens; `node scripts/checks.mjs lint` pasa (historias: H-001; depende de: ninguna)
- [ ] 1.2 [frontend] Implementar `@yaviene/client` con tipos generados; pruebas de reducer, reconexión y diferencia de reloj (historias: H-001, H-003; depende de: 1.1)
- [ ] 2.1 [frontend] Implementar elección de línea y sentido, hilo y trazado; pruebas de URL compartida y teclado (historias: H-001, H-005; depende de: 1.2)
- [ ] 2.2 [frontend] Implementar llegadas y estado de conexión; pruebas de rango, Llegando, sin buses y desconexión (historias: H-002, H-003; depende de: 2.1)
- [ ] 2.3 [frontend] Implementar operación; pruebas de recuperación, 429 y API caída (historias: H-004; depende de: 1.2)
- [ ] 3.1 [frontend] Añadir Playwright con axe en escritorio y móvil, Dockerfile y servicio en Caddy; todo en verde y la página abre en `localhost:8080` (historias: H-005; depende de: 2.2, 2.3)
