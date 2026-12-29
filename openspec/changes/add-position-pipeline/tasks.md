# Tasks

## 1. Servicios

- [ ] 1.1 Implementar `ingestion`; pruebas de cada escenario y del OpenAPI con Redis real
  - agente: backend
  - depende de: ninguna
  - historia: H-001, H-002
- [ ] 1.2 Implementar el dominio de `tracking`; pruebas unitarias de cada regla y de propiedad: el progreso nunca baja con entradas desordenadas
  - agente: backend
  - depende de: ninguna
  - historia: H-003
- [ ] 1.3 Implementar aplicación, adaptadores y fallo de `tracking`; prueba de integración que lo mata entre publicar y guardar
  - agente: backend
  - depende de: 1.2
  - historia: H-003, H-005
- [ ] 1.4 Implementar el simulador; prueba de reproducibilidad con semilla y de espera ante 503
  - agente: backend
  - depende de: ninguna
  - historia: H-004

## 2. Integración

- [ ] 2.1 Añadir los servicios a Compose; con todo levantado, `vehicles.moved.*` recibe eventos de las 3 líneas y sobrevive a un fallo
  - agente: backend
  - depende de: 1.1, 1.3, 1.4
  - historia: H-003, H-004, H-005
