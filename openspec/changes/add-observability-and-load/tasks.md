# Tasks

## 1. Medir

- [x] 1.1 Añadir perfil de observabilidad y tablero; una posición muestra una traza con ingestion, tracking y live
  - agente: backend
  - depende de: ninguna
  - historia: H-001
- [x] 1.2 Añadir prueba de carga k6 y prueba de caída; guardar resultados reales en `docs/results.md`
  - agente: backend
  - depende de: ninguna
  - historia: H-002
- [x] 1.3 Añadir persistencia de Redis y reenvío de eventos apartados; pruebas de integración de reinicio y de reenvío
  - agente: backend
  - depende de: ninguna
  - historia: H-004
- [x] 1.4 Añadir control de compatibilidad de contratos a CI; su prueba quita un campo obligatorio y falla
  - agente: backend
  - depende de: ninguna
  - historia: H-005

## 2. Presentar

- [ ] 2.1 Escribir `docs/production.md` y README con capturas, arranque en un comando, decisiones, resultados y límites; un clon limpio arranca siguiéndolo
  - agente: backend
  - depende de: 1.1, 1.2, 1.3, 1.4
  - historia: H-003
- [ ] 2.2 Escribir `docs/case-study.md` con diagramas C4, atributos de calidad medidos y modos de fallo; cada cifra coincide con `docs/results.md`
  - agente: backend
  - depende de: 1.1, 1.2, 1.3
  - historia: H-006
