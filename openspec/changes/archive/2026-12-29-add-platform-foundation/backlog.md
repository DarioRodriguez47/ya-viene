# Backlog

- [ ] 1.1 [backend] Crear workspace uv en `backend/`, reglas de ruff, mypy e import-linter, `scripts/checks.mjs`, licencia MIT, CONTRIBUTING y CI; `node scripts/checks.mjs lint` pasa (historias: H-001; depende de: ninguna)
- [ ] 1.2 [backend] Construir `data/network.json` con `data/build_network.py`; sus pruebas verifican longitudes, orden y distancia de paradas (historias: H-001, H-002; depende de: 1.1)
- [ ] 2.1 [backend] Implementar contratos, particiones, publicador, HTTP, telemetría, reloj y migraciones; pruebas de contrato en verde (historias: H-004; depende de: 1.1)
- [ ] 2.2 [backend] Implementar leases y consumidor; prueba de integración con Redis que mata a un dueño y comprueba orden, reintento y dead-letter (historias: H-004; depende de: 2.1)
- [ ] 3.1 [backend] Implementar `network` con migraciones, carga y sus tres endpoints; pruebas contra PostGIS y contra el OpenAPI (historias: H-001, H-002, H-003; depende de: 1.2, 2.1)
- [ ] 3.2 [backend] Crear Dockerfile común, `compose.yaml`, Caddy y roles de Postgres; `curl localhost:8080/api/network/v1/lines` devuelve 3 líneas (historias: H-001; depende de: 3.1, 2.2)
