# Backlog

- [ ] 1.1 [backend] Implementar `ingestion`; pruebas de cada escenario y del OpenAPI con Redis real (historias: H-001, H-002; depende de: ninguna)
- [ ] 1.2 [backend] Implementar el dominio de `tracking`; pruebas unitarias de cada regla y de propiedad: el progreso nunca baja con entradas desordenadas (historias: H-003; depende de: ninguna)
- [ ] 1.3 [backend] Implementar aplicación, adaptadores y fallo de `tracking`; prueba de integración que lo mata entre publicar y guardar (historias: H-003, H-005; depende de: 1.2)
- [ ] 1.4 [backend] Implementar el simulador; prueba de reproducibilidad con semilla y de espera ante 503 (historias: H-004; depende de: ninguna)
- [ ] 2.1 [backend] Añadir los servicios a Compose; con todo levantado, `vehicles.moved.*` recibe eventos de las 3 líneas y sobrevive a un fallo (historias: H-003, H-004, H-005; depende de: 1.1, 1.3, 1.4)
