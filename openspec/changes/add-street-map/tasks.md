# Tasks

## 1. Datos

- [x] 1.1 Generar los dos fondos y sus límites desde el extracto de OpenStreetMap; pruebas de salida idéntica, cobertura de las tres líneas y peso total máximo de 200 KB comprimido
  - agente: backend
  - depende de: ninguna
  - historia: H-001

## 2. Web

- [ ] 2.1 Poner el fondo bajo la ruta en `RouteMap`; pruebas de alineación, panel lleno en las tres líneas y fondo que no carga
  - agente: frontend
  - depende de: 1.1
  - historia: H-001
- [ ] 2.2 Añadir la vista con zoom, el acercamiento a la parada elegida, los controles, el teclado y los gestos; pruebas de límites, parada elegida, movimiento manual, movimiento reducido y desplazamiento de la página
  - agente: frontend
  - depende de: 2.1
  - historia: H-002

## 3. Calidad

- [ ] 3.1 Ampliar Playwright y axe al mapa a 320, 390, 768 y 1440 px, comparar con `mockups/`, probar contra el sistema real y renovar `docs/images/line.png`
  - agente: frontend
  - depende de: 2.2
  - historia: H-001, H-002
