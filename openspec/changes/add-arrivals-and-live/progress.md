# Progreso

## Aprobación de especificación
- Estado: aprobado   <!-- pendiente | ajustes | aprobado -->
- Aprobado por (Negocio / Dev): DarioRodriguez47, aprobación delegada por chat al orquestador (2026-12-29T21:30:41.229Z)
- Ajustes solicitados:

## Agentes
- Tareas asignadas: ver tasks.md
- Hecho: `arrivals`, `live`, operación y fallos.
- Decisiones / bloqueos:
  - `arrivals` solo calcula la predicción que va a publicar.
  - `live` convierte cada evento a JSON una vez y envía ese texto a todos los clientes.
  - Hueco del contrato: la respuesta de operación no trae la hora del servidor. No se cambió el contrato.
  - Un evento válido que hace fallar el código se reintenta sin límite y detiene su partición.
- Reintentos: 0
- Siguiente paso: Revisión Dev de una persona; después, archivar.

## Revisión Dev (PR)
- PR: sin remoto; revisión sobre commits locales
