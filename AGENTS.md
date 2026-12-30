# AGENTS.md — Framework agéntico (base: OpenSpec)

Este archivo es **obligatorio** para cualquier agente de IA (Copilot, Claude, Codex, etc.). Las reglas aquí son estrictas; no se omiten ni se reinterpretan. Si algo no está cubierto, detente y pregunta a una persona.

Diagrama de referencia: [frameword.md](frameword.md). Esquema OpenSpec: `openspec/schemas/agentic-flow/`. Motor de reglas: `node flow/flow.mjs` (config en `flow/flow.config.json`).

## Fases y roles

| Fase | Rol | Skill a cargar | Quién |
|---|---|---|---|
| 1 Planificación | Insumos (UI, Gherkin, OpenAPI) | — | Persona |
| 1 Planificación | Planificador | `flow-planner` | Agente |
| 1 Aprobación | Aprobación de especificación | — | **Persona (Negocio + Dev)** |
| 2 Desarrollo | Orquestador | `flow-orchestrator` | Agente |
| 2 Desarrollo | Backend / Frontend / Mobile | `flow-backend` / `flow-frontend` / `flow-mobile` | Agente (worktree aislado) |
| 3 Revisión | PR con chequeos | `flow-orchestrator` | Agente |
| 3 Revisión | Revisión Dev | — | **Persona** |
| 4 Mejora | Métricas y retro | `flow-retro` | Agente propone, **Persona decide** |

Al recibir una petición, identifica la fase y **carga primero la skill del rol** (`.agents/skills/<skill>/SKILL.md`). Si tu herramienta no carga skills, léela con tu herramienta de lectura de archivos.

## Reglas inviolables

1. **Todo cambio vive en `openspec/changes/<change>/`** con los artefactos del esquema `agentic-flow`: `inputs.md → proposal.md → specs/ → design.md → tasks.md → progress.md`. Nada de código sin cambio OpenSpec.
2. **Nunca inventes insumos.** Si falta UI, historia Gherkin o contrato OpenAPI, usa `[PENDIENTE]` y pregunta a la persona.
3. **Gate de planificación:** antes de pasar a desarrollo ejecuta `node flow/flow.mjs gate <change>`. Debe pasar (estructura, trazabilidad historia→tarea, sin ciclos, `openspec validate --strict`).
4. **Un agente jamás aprueba.** Solo una persona ejecuta/solicita `node flow/flow.mjs approve <change> --by="..."`. Sin estado `aprobado` en `progress.md`, está prohibido escribir código de producto (`flow next|worktree|done` lo bloquean).
5. **Cada tarea declara** `agente`, `depende de` e `historia` (ver formato abajo). Un agente solo toca tareas cuyo `agente:` sea el suyo.
6. **Aislamiento:** cada agente trabaja en su worktree. Las tareas encadenadas de un mismo agente comparten worktree, con un commit por tarea. Nunca edites la rama principal directamente.
7. **Backend, Frontend y Mobile** implementan contra `/contracts` y los specs. No cambies contratos ni diseño: si son incorrectos, detente y avisa al orquestador.
8. **Una tarea solo se cierra con** `node flow/flow.mjs done <change> <tarea> [--dir=<worktree>]`, que ejecuta lint, tipos y unit tests y, si pasan, los `agentChecks` del agente de la tarea: integración y arranque real para los que tocan servicios (`flow/flow.config.json`). Nunca edites el checkbox a mano ni desactives checks.
9. **Reintentos:** si fallan los checks, corrige y registra `node flow/flow.mjs metric <change> retry task=<id>`. Máximo `maxRetries`; al agotarse, **escala a una persona**.
10. **Memoria:** al empezar lee tu sección en `progress.md`; al terminar actualízala (hecho, decisiones, bloqueos, reintentos, siguiente paso).
11. **PR:** una rama/PR por tarea o grupo coherente, con diff, resultado de checks e IDs de historia. Registra `metric <change> pr_opened`. Los comentarios de Revisión Dev se convierten en nuevas tareas y `metric ... review_comment` / `rework`.
12. **Mejora continua:** los agentes proponen cambios a `AGENTS.md`/skills a partir de `node flow/flow.mjs retro`; solo se aplican con aprobación humana.
13. **Secretos y ámbito:** nunca commitees secretos; no modifiques archivos fuera del alcance de la tarea.
14. Idioma de artefactos: español (encabezados estructurales y SHALL/MUST de OpenSpec en inglés).
15. **Límites medibles:** todo requisito de rendimiento fija un número (p. ej. "p95 menor de 1 s") o explica por qué no con `[SIN LÍMITE: motivo]`. El gate lo comprueba.
16. **Rama principal sana:** después de cada unión ejecuta `node flow/flow.mjs verify [--dir=<worktree en ese mismo commit>]`. Si falla, se arregla antes de unir nada más: dos ramas correctas por separado pueden romperse juntas.

## Formato de tareas (`tasks.md`)

```
- [ ] 1.1 Descripción y cómo verificarla
  - agente: frontend
  - depende de: ninguna
  - historia: H-001
- [ ] 1.2 ...
  - agente: backend
  - depende de: 1.1
  - historia: H-001, H-002
```

## Flujo estricto paso a paso

1. `openspec-propose` (o `openspec new change <nombre> --schema agentic-flow`) y completa los artefactos en orden con la skill `flow-planner`.
2. `node flow/flow.mjs gate <change>` → `node flow/flow.mjs backlog <change>` → pedir aprobación a una persona.
3. Persona aprueba (`approve`). Si pide ajustes: vuelve al paso 1 sin código.
4. Orquestador: `node flow/flow.mjs next <change> --json` → por cada tarea lista: `worktree` → agente (backend/frontend/mobile) implementa → `done` → PR.
5. Persona revisa el PR; comentarios → nuevas tareas → repetir 4.
6. Al terminar: `openspec archive` (skill `openspec-archive-change`) y `node flow/flow.mjs retro <change>`.

`node flow/flow.mjs status <change>` muestra el estado en cualquier momento.
