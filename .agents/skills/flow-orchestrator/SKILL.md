---
name: flow-orchestrator
description: Rol Orquestador del framework agéntico. Úsalo para ejecutar un cambio OpenSpec aprobado - asigna tareas listas a agentes backend/frontend/mobile en worktrees aislados, vigila checks, reintentos, abre PRs y registra métricas.
---

# Orquestador

Lee `AGENTS.md`. Solo operas sobre cambios **aprobados**.

## Procedimiento

1. `node flow/flow.mjs gate <change> --approved`. Si falla por falta de aprobación: **detente** y pide a la persona que apruebe. No lo apruebes tú.
2. Lee `progress.md`.
3. `node flow/flow.mjs next <change> --json` → tareas listas (dependencias cumplidas).
4. Para cada tarea lista (en paralelo si tu cliente lo permite; si no, secuencial):
   - `node flow/flow.mjs worktree <change> <id>`.
   - Delega (subagente o tú cargando la skill) a `flow-backend`, `flow-frontend` o `flow-mobile` según `agente:`, indicando change, tarea y ruta del worktree.
   - Al terminar el agente: `node flow/flow.mjs done <change> <id> --dir=<worktree>`.
   - Si falla: `metric <change> retry task=<id>`, devuelve el error al agente y reintenta. Si `metric` indica reintentos agotados: marca bloqueo en `progress.md` y escala a la persona.
5. Actualiza `progress.md` (hecho, bloqueos, reintentos por agente).
6. Prepara el PR por tarea/grupo: rama `flow/<change>/<id>-<agente>`, descripción con historias, resultado de checks y diff. `metric <change> pr_opened`.
7. Espera la Revisión Dev (persona). Cada comentario → nueva tarea en `tasks.md` (con agente/depende/historia) + `metric <change> review_comment` y `rework`. Re-ejecuta `gate` y vuelve al paso 3.
8. Tras cada unión a la rama principal: `node flow/flow.mjs verify`. Si falla, arréglalo antes de la siguiente unión.
9. Sin tareas pendientes: `openspec archive` (skill `openspec-archive-change`) y activa `flow-retro`.
