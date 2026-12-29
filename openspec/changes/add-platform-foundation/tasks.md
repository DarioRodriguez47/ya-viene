# Tasks

## 1. Base del repositorio

- [x] 1.1 Crear workspace uv en `backend/`, reglas de ruff, mypy e import-linter, `scripts/checks.mjs`, licencia MIT, CONTRIBUTING y CI; `node scripts/checks.mjs lint` pasa
  - agente: backend
  - depende de: ninguna
  - historia: H-001
- [x] 1.2 Construir `data/network.json` con `data/build_network.py`; sus pruebas verifican longitudes, orden y distancia de paradas
  - agente: backend
  - depende de: 1.1
  - historia: H-001, H-002

## 2. Plataforma

- [ ] 2.1 Implementar contratos, particiones, publicador, HTTP, telemetría, reloj y migraciones; pruebas de contrato en verde
  - agente: backend
  - depende de: 1.1
  - historia: H-004
- [ ] 2.2 Implementar leases y consumidor; prueba de integración con Redis que mata a un dueño y comprueba orden, reintento y dead-letter
  - agente: backend
  - depende de: 2.1
  - historia: H-004

## 3. Servicio network

- [ ] 3.1 Implementar `network` con migraciones, carga y sus tres endpoints; pruebas contra PostGIS y contra el OpenAPI
  - agente: backend
  - depende de: 1.2, 2.1
  - historia: H-001, H-002, H-003
- [ ] 3.2 Crear Dockerfile común, `compose.yaml`, Caddy y roles de Postgres; `curl localhost:8080/api/network/v1/lines` devuelve 3 líneas
  - agente: backend
  - depende de: 3.1, 2.2
  - historia: H-001
