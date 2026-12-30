# Progreso

## Aprobación de especificación
- Estado: aprobado   <!-- pendiente | ajustes | aprobado -->
- Aprobado por (Negocio / Dev): DarioRodriguez47, aprobado por chat tras ver el resumen del plan (2026-12-30T01:10:57.807Z)
- Ajustes solicitados:

## Agente Frontend
- Tareas asignadas: 1.1, 2.1, 2.2, 2.3, 2.4, 3.1
- Hecho: 1.1 (tokens, fuentes, base, encabezado, `Notice`, `Arrow` y prueba e2e de origen propio); lint, tipos, unit, build y Playwright pasan.
- Hecho después: 2.1 (línea), 2.2 (llegadas), 2.3 (operación), 2.4 (vista general sin parada, «Calculando la llegada», títulos de pestaña) y 3.1 (pantallas de 320 a 1440 px y texto al 200 %).
- Decisiones / bloqueos: sin bloqueos.
  - Sin probar: Firefox, Safari y lector de pantalla.
  - `screens.spec`, «on a phone the next arrival stays in sight», falló una vez y pasó al repetirla.
  - La medida de recuperación puede quedarse corta si se tumba un worker mientras las particiones cambian de dueño: en una grabación dijo 1,9 s sin contar cuatro particiones.
  - Los colores de sistema son `--system` y `--system-light`, definidos solo en `tokens.css` sobre `data-system`.
  - Cada página pone su propio margen; el encabezado ocupa todo el ancho.
  - El punto amarillo junto a la marca en los mockups de línea se omite: `design.md` reserva el amarillo para la llegada y la parada elegida.
  - Pruebas e2e corregidas: el rango admite «menos de N min» y la prueba de teclado espera a que se dibuje la línea nueva.
- Reintentos: 0
- Siguiente paso: Revisión Dev de una persona

## Revisión Dev (PR)
- PR: sin remoto; revisión sobre commits locales
