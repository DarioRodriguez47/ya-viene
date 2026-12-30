# Backlog

- [ ] 1.1 [backend] Generar los dos fondos y sus límites desde el extracto de OpenStreetMap; pruebas de salida idéntica, cobertura de las tres líneas y peso total máximo de 200 KB comprimido (historias: H-001; depende de: ninguna)
- [ ] 2.1 [frontend] Poner el fondo bajo la ruta en `RouteMap`; pruebas de alineación, panel lleno en las tres líneas y fondo que no carga (historias: H-001; depende de: 1.1)
- [ ] 2.2 [frontend] Añadir la vista con zoom, el acercamiento a la parada elegida, los controles, el teclado y los gestos; pruebas de límites, parada elegida, movimiento manual, movimiento reducido y desplazamiento de la página (historias: H-002; depende de: 2.1)
- [ ] 3.1 [frontend] Ampliar Playwright y axe al mapa a 320, 390, 768 y 1440 px, comparar con `mockups/`, probar contra el sistema real y renovar `docs/images/line.png` (historias: H-001, H-002; depende de: 2.2)
