# Tasks

## 1. Llegadas

- [x] 1.1 Implementar el dominio de `arrivals` (paso por paradas, tramos, rango, calibración); pruebas unitarias y simulación que converge a cobertura de 0,75 a 0,85
  - agente: backend
  - depende de: ninguna
  - historia: H-001, H-002
- [x] 1.2 Implementar persistencia, handler y `/v1/accuracy`; integración con Redis y Postgres, repetición de eventos y OpenAPI
  - agente: backend
  - depende de: 1.1
  - historia: H-001, H-002

## 2. En vivo

- [x] 2.1 Implementar vista, hub y WebSocket de `live`; pruebas de snapshot, reinicio, bus sin señal y cliente lento contra el esquema
  - agente: backend
  - depende de: ninguna
  - historia: H-003
- [x] 2.2 Implementar operación y fallos; pruebas de 202, 403, 429 y partición sin dueño
  - agente: backend
  - depende de: 2.1
  - historia: H-004, H-005

## 3. Integración

- [x] 3.1 Añadir servicios a Compose y Caddy; un cliente WebSocket por `localhost:8080` recibe snapshot, vehículos y llegadas
  - agente: backend
  - depende de: 1.2, 2.2
  - historia: H-001, H-003, H-004
