# Backlog

- [ ] 1.1 [backend] Implementar el dominio de `arrivals` (paso por paradas, tramos, rango, calibración); pruebas unitarias y simulación que converge a cobertura de 0,75 a 0,85 (historias: H-001, H-002; depende de: ninguna)
- [ ] 1.2 [backend] Implementar persistencia, handler y `/v1/accuracy`; integración con Redis y Postgres, repetición de eventos y OpenAPI (historias: H-001, H-002; depende de: 1.1)
- [ ] 2.1 [backend] Implementar vista, hub y WebSocket de `live`; pruebas de snapshot, reinicio, bus sin señal y cliente lento contra el esquema (historias: H-003; depende de: ninguna)
- [ ] 2.2 [backend] Implementar operación y fallos; pruebas de 202, 403, 429 y partición sin dueño (historias: H-004, H-005; depende de: 2.1)
- [ ] 3.1 [backend] Añadir servicios a Compose y Caddy; un cliente WebSocket por `localhost:8080` recibe snapshot, vehículos y llegadas (historias: H-001, H-003, H-004; depende de: 1.2, 2.2)
