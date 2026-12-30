# Progreso

## Aprobación de especificación
- Estado: aprobado   <!-- pendiente | ajustes | aprobado -->
- Aprobado por (Negocio / Dev): DarioRodriguez47, aprobado por chat tras ver el resumen del plan (2026-12-30T01:10:57.807Z)
- Ajustes solicitados:

## Agente Frontend
- Tareas asignadas: 1.1, 2.1, 2.2, 2.3, 2.4, 3.1
- Hecho: 1.1 (tokens, fuentes, base, encabezado, `Notice`, `Arrow` y prueba e2e de origen propio); lint, tipos, unit, build y Playwright pasan.
- Decisiones / bloqueos: sin bloqueos.
  - Los colores de sistema son `--system` y `--system-light`, definidos solo en `tokens.css` sobre `data-system`.
  - Cada página pone su propio margen; el encabezado ocupa todo el ancho.
  - El punto amarillo junto a la marca en los mockups de línea se omite: `design.md` reserva el amarillo para la llegada y la parada elegida.
  - Pruebas e2e corregidas: el rango admite «menos de N min» y la prueba de teclado espera a que se dibuje la línea nueva.
- Reintentos: 0
- Siguiente paso: 2.1, 2.2 y 2.3 tras el cierre de 1.1

## Revisión Dev (PR)
- PR: sin remoto; revisión sobre commits locales
