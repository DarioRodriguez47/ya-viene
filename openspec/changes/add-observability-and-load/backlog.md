# Backlog

- [ ] 1.1 [backend] Añadir perfil de observabilidad y tablero; una posición muestra una traza con ingestion, tracking y live (historias: H-001; depende de: ninguna)
- [ ] 1.2 [backend] Añadir prueba de carga k6 y prueba de caída; guardar resultados reales en `docs/results.md` (historias: H-002; depende de: ninguna)
- [ ] 1.3 [backend] Añadir persistencia de Redis y reenvío de eventos apartados; pruebas de integración de reinicio y de reenvío (historias: H-004; depende de: ninguna)
- [ ] 1.4 [backend] Añadir control de compatibilidad de contratos a CI; su prueba quita un campo obligatorio y falla (historias: H-005; depende de: ninguna)
- [ ] 2.1 [backend] Escribir `docs/production.md` y README con capturas, arranque en un comando, decisiones, resultados y límites; un clon limpio arranca siguiéndolo (historias: H-003; depende de: 1.1, 1.2, 1.3, 1.4)
- [ ] 2.2 [backend] Escribir `docs/case-study.md` con diagramas C4, atributos de calidad medidos y modos de fallo; cada cifra coincide con `docs/results.md` (historias: H-006; depende de: 1.1, 1.2, 1.3)
