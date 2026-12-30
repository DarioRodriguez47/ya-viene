# Progreso

## Aprobación de especificación
- Estado: aprobado   <!-- pendiente | ajustes | aprobado -->
- Aprobado por (Negocio / Dev): DarioRodriguez47, aprobación delegada por chat al orquestador (2026-12-29T21:30:41.626Z)
- Ajustes solicitados:

## Agentes
- Tareas asignadas: ver tasks.md
- Hecho: observabilidad, pruebas de carga y de caída, reenvío, compatibilidad de contratos y documentación.
- Decisiones / bloqueos:
  - A 2 000 posiciones/s cumplieron los umbrales 8 de 10 pasadas; no se encontró la causa de la variación (`docs/results.md`).
  - La memoria de los streams llenos se estima en unos 450 MB; se subió el límite de Redis en vez de cambiar la retención del contrato.
  - `GUIA.md` y el paso 4 de `AGENTS.md` nombran un agente `bff` que no existe. Lo corrige una persona.
- Reintentos: 2 en 1.2, 1 en 2.1 y 1 en 2.2, con la máquina saturada
- Siguiente paso: cerrar 2.1 y 2.2 con `flow done`; están escritas y unidas, pero la persona pidió parar las pruebas antes de repetir el cierre. Después, archivar.

## Revisión Dev (PR)
- PR: sin remoto; revisión sobre commits locales
