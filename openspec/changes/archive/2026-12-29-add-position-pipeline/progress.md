# Progreso

## Aprobación de especificación
- Estado: aprobado   <!-- pendiente | ajustes | aprobado -->
- Aprobado por (Negocio / Dev): DarioRodriguez47, aprobación delegada por chat al orquestador (2026-12-29T21:30:41.103Z)
- Ajustes solicitados:

## Agentes
- Tareas asignadas: ver tasks.md
- Hecho: `ingestion`, `tracking`, `simulator` y su paso por Compose.
- Decisiones / bloqueos:
  - El id de viaje sale del vehículo y su hora de salida: así un reinicio del simulador no congela buses.
  - Diferencia con `design.md`: la ventana de búsqueda sobre el trazado usa un margen de 50 m, no de 200 m. Lo decide una persona: corregir el diseño o el código.
  - Hueco del contrato: `recordedAt` acepta números de época escritos como texto. No se cambió el contrato.
- Reintentos: 0
- Siguiente paso: Revisión Dev de una persona; después, archivar.

## Revisión Dev (PR)
- PR: sin remoto; revisión sobre commits locales
