# Progreso

## Aprobación de especificación
- Estado: aprobado   <!-- pendiente | ajustes | aprobado -->
- Aprobado por (Negocio / Dev): DarioRodriguez47, aprobado por chat tras ver el resumen del plan (2026-12-30T02:17:42.023Z)
- Ajustes solicitados:

## Agente Backend
- Tareas asignadas: 1.1
- Hecho: extracto reducido, generador y los dos fondos (125 KB comprimidos en total).
- Decisiones / bloqueos: ninguno
- Reintentos: 0
- Siguiente paso: ninguno

## Agente Frontend
- Tareas asignadas: 2.1, 2.2, 3.1
- Hecho: 2.1 (calles bajo la ruta) y 2.2 (zoom, acercamiento a la parada, controles, teclado y gestos).
- Decisiones / bloqueos:
  - La rueda acerca sin Ctrl: lo pidió la persona tras probarlo.
  - Las calles se mueven como una sola imagen y se repintan al detenerse; por un instante se ven borrosas.
  - Sin probar: teléfono real, trackpad, Firefox y Safari.
- Hecho en 3.1: pruebas del mapa de cerca a 320, 390, 768 y 1440 px, unidas a la rama principal; imágenes del README renovadas.
- Reintentos: 2 en 2.1 (dependencias sin instalar en un worktree; máquina saturada)
- Siguiente paso: cerrar 3.1 con `flow done`; la persona pidió parar las pruebas antes de que corriera

## Revisión Dev (PR)
- PR: sin remoto; revisión sobre commits locales
