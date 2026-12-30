# Tasks

## 1. Base

- [x] 1.1 Cambiar tokens, fuentes, base, encabezado y avisos comunes; las pruebas pasan y ninguna petición sale del propio origen
  - agente: frontend
  - depende de: ninguna
  - historia: H-005

## 2. Pantallas

- [x] 2.1 Rediseñar selector de línea, sentido, recorrido, trazado y distribución de la página; pruebas de buses hacia el sur, destino por sentido y etiquetas largas
  - agente: frontend
  - depende de: 1.1
  - historia: H-002, H-005
- [x] 2.2 Rediseñar el bloque de llegadas con todos sus estados; pruebas de cada fila de la tabla de estados de `design.md`
  - agente: frontend
  - depende de: 1.1
  - historia: H-001, H-003
- [x] 2.3 Rediseñar operación con franja de estado, símbolo por worker y resultado de la caída; pruebas de símbolo estable, afectada, espera y servidor caído
  - agente: frontend
  - depende de: 1.1
  - historia: H-003, H-004
- [ ] 2.4 Añadir la vista general de los buses sin parada elegida, el estado «Calculando la llegada» y el título e icono de cada página; pruebas de cada caso
  - agente: frontend
  - depende de: 2.1, 2.2, 2.3
  - historia: H-001, H-002, H-003

## 3. Calidad

- [ ] 3.1 Ampliar Playwright y axe a 320, 390, 768 y 1440 px, texto al 200 % y llegada fija al desplazarse; comparar con `mockups/`, probar contra el sistema real y renovar `docs/images/line.png` y `operations.png`
  - agente: frontend
  - depende de: 2.1, 2.2, 2.3, 2.4
  - historia: H-001, H-005
