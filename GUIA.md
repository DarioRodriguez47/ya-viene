# Guía rápida del framework agéntico

Base: OpenSpec + reglas en `AGENTS.md`. Diagrama: `frameword.md`.

## Comando corto

Desde la raíz del repo: `.\flow <comando>` (PowerShell) o `flow <comando>` (cmd). Equivale a `node flow/flow.mjs`.

| Comando | Equivale a | Para qué |
|---|---|---|
| `flow estado <cambio>` | status | Ver artefactos, aprobación, avance y tareas listas |
| `flow validar <cambio>` | gate | Gate de planificación (estructura, trazabilidad, openspec) |
| `flow tablero <cambio>` | backlog | Genera `backlog.md` (y issues si tracker=github) |
| `flow aprobar <cambio> --by="Negocio: A, Dev: B"` | approve | **Solo personas.** Aprueba la especificación |
| `flow siguiente <cambio>` | next | Tareas listas (`--json`, `--agent=backend`) |
| `flow iniciar <cambio> <tarea>` | worktree | Crea worktree y rama aislados |
| `flow revisar <cambio> --dir=<worktree>` | check | Lint, tipos y tests |
| `flow cerrar <cambio> <tarea> --dir=<worktree>` | done | Corre checks y marca la tarea |
| `flow verificar` | verify | Repite todos los checks en la rama principal; úsalo después de cada unión (`--dir=`) |
| `flow metrica <cambio> retry task=1.1` | metric | Registra retry, pr_opened, rework, review_comment, tokens |
| `flow retro [cambio]` | retro | Resumen de métricas para mejora continua |

## Configuración inicial (una vez)

1. Edita `flow/flow.config.json`: pon en `checks` tus comandos reales (`lint`, `types`, `unit`), p. ej. `"lint": "npm run lint"`. Con `requireChecks: true` no se cierra ninguna tarea sin checks.
2. Rama base: `baseBranch` (por defecto `main`). Tracker: `"file"` (backlog.md) o `"github"` (requiere `gh`).
3. Reinicia VS Code para cargar las skills.

## Flujo de trabajo

1. **Planificar (persona + agente).** La persona entrega mockups, historias Gherkin y contrato OpenAPI. Dile al agente: *"Usa flow-planner para crear el cambio `mi-cambio` con estos insumos"*.
2. **Validar:** `flow validar mi-cambio` → `flow tablero mi-cambio`.
3. **Aprobar (persona):** revisa `openspec/changes/mi-cambio/` y ejecuta `flow aprobar mi-cambio --by="Negocio: ..., Dev: ..."`. Si hay ajustes, pídelos al planificador (sin código).
4. **Desarrollar:** *"Usa flow-orchestrator para ejecutar `mi-cambio`"*. Orquesta: `siguiente` → `iniciar` → agente backend/frontend/mobile → `cerrar` → PR. Si los checks fallan reintenta (máx. `maxRetries`, luego escala a ti).
5. **Revisar (persona):** comenta el PR; cada comentario se vuelve una tarea nueva.
6. **Cerrar y mejorar:** archiva con `openspec archive` y pide *"usa flow-retro"*; solo aplicas las mejoras que apruebes.

## Reglas clave

- Sin aprobación humana no hay código (`siguiente`, `iniciar`, `cerrar` se bloquean).
- Cada tarea en `tasks.md` lleva `agente`, `depende de` e `historia`.
- Nunca marques tareas a mano; usa `flow cerrar`.
- Faltan insumos → `[PENDIENTE]` y el agente te pregunta.

## Con cualquier agente (Copilot, Claude, Codex)

Ya leen `AGENTS.md` (y `CLAUDE.md` / `.github/copilot-instructions.md`). Basta pedir el rol por nombre: `flow-planner`, `flow-orchestrator`, `flow-backend`, `flow-frontend`, `flow-mobile`, `flow-retro`.
