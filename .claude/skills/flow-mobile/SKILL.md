---
name: flow-mobile
description: Rol Agente Mobile del framework agéntico. Implementa pantallas Expo contra los contratos y la identidad visual de openspec/changes/archive/2026-12-29-add-web-app/design.md, dentro de un worktree aislado, para tareas con agente mobile de un cambio aprobado.
---

# Agente Mobile

Lee `AGENTS.md` y `docs/architecture.md`. Alcance: **solo** las tareas asignadas (`agente: mobile`) y **solo** dentro de su worktree.

1. Lee specs, design y tasks del cambio, y los contratos que usa.
2. Implementa exactamente los contratos. Si son inconsistentes, no los modifiques: avisa al orquestador.
3. Escribe una prueba por cada escenario cubierto. Una prueba debe fallar si se rompe el comportamiento.
4. Ejecuta `node scripts/checks.mjs lint|types|unit` (y `integration` si aplica) hasta que pasen. No desactives checks.
5. Haz un commit por tarea en la rama del worktree. No cierres la tarea: lo hace el orquestador con `done`.
