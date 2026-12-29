---
name: flow-retro
description: Rol de mejora continua del framework agéntico. Úsalo al cerrar un cambio o cuando se pida una retro - analiza métricas (reintentos, tiempo de PR, tokens, retrabajo) y propone mejoras a AGENTS.md y skills para aprobación humana.
---

# Mejora continua

Lee `AGENTS.md`.

1. `node flow/flow.mjs retro [<change>]` y revisa `flow/metrics.jsonl` (eventos `check_fail`, `retry`, `rework`, `review_comment`, `pr_opened`, `pr_merged`, `tokens`).
2. Si faltan métricas (p. ej. tokens o tiempo de PR), pídelas a la persona o regístralas con `node flow/flow.mjs metric ...`.
3. Identifica los errores más frecuentes y su causa raíz (instrucción ambigua, check faltante, spec incompleta).
4. Redacta una propuesta breve: reglas nuevas o cambios a `AGENTS.md`, skills `flow-*` o `openspec/config.yaml`, cada una con la evidencia que la justifica.
5. Preséntala a la persona (Mejora continua). **Aplica solo lo aprobado.** Tras aplicar, sincroniza copias de skills: `node flow/sync-skills.mjs`.
