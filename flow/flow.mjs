#!/usr/bin/env node
// Motor determinista del framework agéntico. Sin dependencias. Uso: node flow/flow.mjs <comando> ...
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const SELF = fileURLToPath(import.meta.url);
const ROOT = path.resolve(path.dirname(SELF), "..");
const CFG = JSON.parse(fs.readFileSync(path.join(ROOT, "flow", "flow.config.json"), "utf8"));
const METRICS = path.join(ROOT, "flow", "metrics.jsonl");

const die = (msg, code = 1) => { console.error(`✗ ${msg}`); process.exit(code); };
const ok = (msg) => console.log(`✓ ${msg}`);
const run = (cmd, cwd = ROOT) => spawnSync(cmd, { cwd, shell: true, encoding: "utf8" });
const git = (args, cwd = ROOT) => spawnSync("git", args, { cwd, encoding: "utf8" });

const changeDir = (change) => {
  if (!change) die("Falta <change>.");
  const dir = path.join(ROOT, "openspec", "changes", change);
  if (!fs.existsSync(dir)) die(`No existe openspec/changes/${change}. Créalo con la skill openspec-propose.`);
  return dir;
};
const read = (f) => (fs.existsSync(f) ? fs.readFileSync(f, "utf8") : null);

function parseTasks(dir) {
  const text = read(path.join(dir, "tasks.md"));
  if (text === null) die("Falta tasks.md.");
  const tasks = [];
  let cur = null;
  for (const line of text.split(/\r?\n/)) {
    const m = line.match(/^- \[( |x|X)\]\s+(\d+(?:\.\d+)*)\s+(.*)$/);
    if (m) {
      cur = { id: m[2], done: m[1].toLowerCase() === "x", title: m[3], agente: null, deps: [], historias: [] };
      tasks.push(cur);
      continue;
    }
    if (!cur) continue;
    const f = line.match(/^\s+-\s*(agente|depende de|historia)\s*:\s*(.*)$/i);
    if (!f) continue;
    const key = f[1].toLowerCase(), val = f[2].trim();
    const list = val.split(/[,\s]+/).filter((x) => x && x.toLowerCase() !== "ninguna");
    if (key === "agente") cur.agente = val.toLowerCase();
    else if (key === "depende de") cur.deps = list;
    else cur.historias = list;
  }
  return tasks;
}

function approval(dir) {
  const p = read(path.join(dir, "progress.md"));
  if (p === null) return "sin-progress";
  const sec = p.split(/^## /m).find((s) => s.startsWith("Aprobación de especificación")) || "";
  const m = sec.match(/Estado:\s*(\w+)/);
  return m ? m[1].toLowerCase() : "pendiente";
}

function lintStructure(dir, tasks) {
  const errs = [];
  for (const f of ["inputs.md", "proposal.md", "design.md", "tasks.md", "progress.md"])
    if (!fs.existsSync(path.join(dir, f))) errs.push(`Falta ${f}`);
  if (!fs.existsSync(path.join(dir, "specs"))) errs.push("Falta carpeta specs/");
  const inputs = read(path.join(dir, "inputs.md")) || "";
  if (/\[PENDIENTE\]/.test(inputs)) errs.push("inputs.md contiene [PENDIENTE]");
  if (!tasks.length) errs.push("tasks.md no tiene tareas");
  const ids = new Set(tasks.map((t) => t.id));
  for (const t of tasks) {
    if (!t.agente) errs.push(`Tarea ${t.id}: falta 'agente:'`);
    else if (!CFG.agents.includes(t.agente)) errs.push(`Tarea ${t.id}: agente '${t.agente}' no válido (${CFG.agents.join("|")})`);
    if (!t.historias.length) errs.push(`Tarea ${t.id}: falta 'historia:'`);
    for (const d of t.deps) if (!ids.has(d)) errs.push(`Tarea ${t.id}: depende de '${d}' inexistente`);
  }
  const covered = new Set(tasks.flatMap((t) => t.historias));
  for (const h of new Set(inputs.match(/H-\d+/g) || []))
    if (!covered.has(h)) errs.push(`Historia ${h} sin tarea (trazabilidad)`);
  const state = new Map();
  const cyc = (id) => {
    if (state.get(id) === 1) return true;
    if (state.get(id) === 2) return false;
    state.set(id, 1);
    for (const d of tasks.find((x) => x.id === id)?.deps || []) if (cyc(d)) return true;
    state.set(id, 2);
    return false;
  };
  if (tasks.some((t) => cyc(t.id))) errs.push("Ciclo en dependencias de tareas");
  return errs;
}

const PERFORMANCE = /\b(latenc(y|ia)|throughput|rendimiento|performance|response time|tiempo de respuesta|retardo|end-to-end delay|p\d{2})\b/i;

/** Un requisito de rendimiento sin límite numérico no puede fallar, así que no protege de nada. */
function lintPerformance(dir) {
  const specs = path.join(dir, "specs");
  if (!fs.existsSync(specs)) return [];
  return fs.readdirSync(specs, { recursive: true }).map(String).filter((f) => f.endsWith(".md"))
    .flatMap((f) => read(path.join(specs, f)).split(/^### Requirement:\s*/m).slice(1))
    .filter((block) => PERFORMANCE.test(block) && !/\[SIN L[IÍ]MITE:[^\]]+\]/i.test(block))
    // "p95" nombra la medida, no el límite.
    .filter((block) => !/\d/.test(block.replace(/\bp\d{2}\b/gi, "")))
    .map((block) => `Requisito '${block.split(/\r?\n/)[0].trim()}': habla de rendimiento sin un límite numérico (o escribe [SIN LÍMITE: motivo])`);
}

function metric(change, event, data = {}) {
  fs.appendFileSync(METRICS, JSON.stringify({ ts: new Date().toISOString(), change, event, ...data }) + "\n");
}

const ready = (tasks) => tasks.filter((t) => !t.done && t.deps.every((d) => tasks.find((x) => x.id === d)?.done));

const args = process.argv.slice(2);
const cmd = args[0];
const pos = args.slice(1).filter((a) => !a.startsWith("--"));
const opts = Object.fromEntries(
  args.slice(1).filter((a) => a.startsWith("--")).map((a) => { const [k, ...v] = a.slice(2).split("="); return [k, v.length ? v.join("=") : true]; }));

function planGate(change, needApproval) {
  const dir = changeDir(change);
  const errs = lintStructure(dir, parseTasks(dir));
  // Lo ya aprobado no se vuelve a juzgar con reglas posteriores.
  if (approval(dir) !== "aprobado") errs.push(...lintPerformance(dir));
  if (errs.length) die("Gate de planificación falló:\n  - " + errs.join("\n  - "));
  const v = run(`openspec validate "${change}" --strict`);
  if (v.status !== 0) die("openspec validate --strict falló:\n" + (v.stdout || "") + (v.stderr || ""));
  if (needApproval && approval(dir) !== "aprobado")
    die(`Especificación NO aprobada (estado: ${approval(dir)}). Detente y pide aprobación a Negocio + Dev.`);
  return dir;
}

const defined = (checks) => Object.entries(checks ?? {}).filter(([, c]) => c);

function runChecks(cmds, cwd, change, task) {
  let passed = true;
  for (const [name, c] of cmds) {
    const r = run(c, cwd);
    if (r.status === 0) { ok(name); continue; }
    passed = false;
    const tail = ((r.stdout || "") + (r.stderr || "")).split("\n").slice(-15).join("\n");
    console.error(`✗ ${name}\n${tail}`);
    metric(change || "-", "check_fail", { check: name, task: task ?? null, tail: tail.slice(-500) });
  }
  return passed;
}

const commands = {
  status() {
    const dir = changeDir(pos[0]);
    const tasks = parseTasks(dir);
    for (const f of ["inputs.md", "proposal.md", "specs", "design.md", "tasks.md", "progress.md"])
      console.log(`${fs.existsSync(path.join(dir, f)) ? "✓" : "✗"} ${f}`);
    console.log(`Aprobación: ${approval(dir)}`);
    console.log(`Tareas: ${tasks.filter((t) => t.done).length}/${tasks.length} hechas`);
    console.log(`Listas: ${ready(tasks).map((t) => `${t.id}(${t.agente})`).join(", ") || "ninguna"}`);
  },

  gate() {
    planGate(pos[0], Boolean(opts.approved));
    ok("Estructura, trazabilidad y openspec validate correctos" + (opts.approved ? "; especificación aprobada" : ""));
  },

  approve() {
    const dir = changeDir(pos[0]);
    if (!opts.by || opts.by === true) die('Uso: approve <change> --by="Negocio: X, Dev: Y". Solo una persona puede aprobar; un agente NUNCA ejecuta este comando por iniciativa propia.');
    const f = path.join(dir, "progress.md");
    const p = read(f) ?? die("Falta progress.md");
    fs.writeFileSync(f, p
      .replace(/(## Aprobación de especificación[\s\S]*?Estado:\s*)\w+/, "$1aprobado")
      .replace(/(Aprobado por \(Negocio \/ Dev\):).*/, `$1 ${opts.by} (${new Date().toISOString()})`));
    metric(pos[0], "approved", { by: opts.by });
    ok("Aprobación registrada");
  },

  next() {
    const dir = planGate(pos[0], true);
    let r = ready(parseTasks(dir));
    if (typeof opts.agent === "string") r = r.filter((t) => t.agente === opts.agent);
    if (opts.json) return console.log(JSON.stringify(r, null, 2));
    console.log(r.length ? r.map((t) => `${t.id}\t${t.agente}\t${t.title}`).join("\n") : "(sin tareas listas)");
  },

  worktree() {
    const [change, id] = pos;
    planGate(change, true);
    const t = parseTasks(changeDir(change)).find((x) => x.id === id) ?? die(`Tarea ${id} no existe`);
    if (git(["rev-parse", "HEAD"]).status !== 0) die("El repo git no tiene commits. Haz un commit inicial antes de crear worktrees.");
    const wt = path.join(ROOT, CFG.worktreesDir, `${change}-${id}-${t.agente}`);
    const branch = `flow/${change}/${id}-${t.agente}`;
    const r = git(["worktree", "add", wt, "-b", branch]);
    if (r.status !== 0) die(r.stderr);
    metric(change, "worktree", { task: id, agente: t.agente });
    ok(`Worktree: ${wt} (rama ${branch})`);
  },

  check() {
    const cwd = typeof opts.dir === "string" ? path.resolve(opts.dir) : ROOT;
    const cmds = defined(CFG.checks);
    if (!cmds.length) {
      if (CFG.requireChecks) die("flow/flow.config.json no define 'checks' (lint/types/unit) y requireChecks=true. Configúralos antes de continuar.");
      return console.log("(sin checks configurados)");
    }
    const agente = opts.task ? parseTasks(changeDir(pos[0])).find((t) => t.id === opts.task)?.agente : null;
    // Los del agente (integración, arranque real) son lentos: solo si los rápidos pasan.
    const passed = runChecks(cmds, cwd, pos[0], opts.task) && runChecks(defined(CFG.agentChecks?.[agente]), cwd, pos[0], opts.task);
    if (!passed) process.exit(1);
  },

  verify() {
    const cwd = typeof opts.dir === "string" ? path.resolve(opts.dir) : ROOT;
    const head = git(["rev-parse", "HEAD"], cwd).stdout.trim();
    if (!head || head !== git(["rev-parse", CFG.baseBranch]).stdout.trim()) die(`${cwd} no está en el último commit de ${CFG.baseBranch}.`);
    if (git(["status", "--porcelain", "--untracked-files=no"], cwd).stdout.trim()) die("Hay cambios sin commit: se verificaría otra cosa.");
    const cmds = [CFG.checks, ...Object.values(CFG.agentChecks ?? {})].flatMap(defined);
    if (!cmds.length) die("flow/flow.config.json no define checks.");
    const passed = runChecks(cmds, cwd, "-", null);
    metric("-", passed ? "base_verified" : "base_broken", { commit: head });
    if (!passed) die(`${CFG.baseBranch} está roto tras la unión: corrígelo antes de seguir uniendo.`);
    ok(`${CFG.baseBranch} verificado (${head.slice(0, 7)})`);
  },

  done() {
    const [change, id] = pos;
    const dir = planGate(change, true);
    const tasks = parseTasks(dir);
    const t = tasks.find((x) => x.id === id) ?? die(`Tarea ${id} no existe`);
    for (const d of t.deps) if (!tasks.find((x) => x.id === d).done) die(`Dependencia ${d} sin completar`);
    const r = spawnSync(process.execPath, [SELF, "check", change, `--task=${id}`, ...(typeof opts.dir === "string" ? [`--dir=${opts.dir}`] : [])], { stdio: "inherit" });
    if (r.status !== 0) die("Checks fallidos: corrige, registra 'metric <change> retry task=<id>' y reintenta.");
    const f = path.join(dir, "tasks.md");
    const L = read(f).split(/\r?\n/);
    const i = L.findIndex((l) => new RegExp(`^- \\[[ xX]\\]\\s+${id.replace(/\./g, "\\.")}\\s`).test(l));
    L[i] = L[i].replace(/^- \[[ xX]\]/, "- [x]");
    fs.writeFileSync(f, L.join("\n"));
    metric(change, "task_done", { task: id, agente: t.agente });
    ok(`Tarea ${id} completada`);
  },

  metric() {
    const [change, event, ...pairs] = pos;
    if (!change || !event) die("Uso: metric <change> <retry|pr_opened|pr_merged|rework|tokens|review_comment> [k=v ...]");
    const data = Object.fromEntries(pairs.map((p) => p.split("=")).map(([k, v]) => [k, v !== "" && !isNaN(v) ? Number(v) : v]));
    if (event === "retry") {
      const n = (read(METRICS) || "").split("\n").filter(Boolean).map((l) => JSON.parse(l))
        .filter((r) => r.event === "retry" && r.change === change && String(r.task) === String(data.task)).length;
      if (n >= CFG.maxRetries) { metric(change, "retry_exhausted", data); die(`Reintentos agotados (${CFG.maxRetries}) para la tarea ${data.task}. Escala a una persona; no sigas.`); }
    }
    metric(change, event, data);
    ok(`métrica ${event} registrada`);
  },

  backlog() {
    const dir = changeDir(pos[0]);
    const tasks = parseTasks(dir);
    const lines = tasks.map((t) => `- [${t.done ? "x" : " "}] ${t.id} [${t.agente}] ${t.title} (historias: ${t.historias.join(", ")}; depende de: ${t.deps.join(", ") || "ninguna"})`);
    fs.writeFileSync(path.join(dir, "backlog.md"), `# Backlog\n\n${lines.join("\n")}\n`);
    ok("backlog.md generado");
    if (CFG.tracker === "github" && git(["remote"]).stdout.trim() && run("gh --version").status === 0) {
      for (const t of tasks.filter((x) => !x.done)) {
        const body = `Cambio: ${pos[0]} | Agente: ${t.agente} | Historias: ${t.historias.join(", ")} | Depende de: ${t.deps.join(", ") || "ninguna"}`;
        const r = spawnSync("gh", ["issue", "create", "--title", `${pos[0]} ${t.id}: ${t.title}`, "--body", body, "--label", "flow"], { cwd: ROOT, encoding: "utf8" });
        console.log((r.stdout || r.stderr).trim());
      }
    }
  },

  retro() {
    const rows = (read(METRICS) || "").split("\n").filter(Boolean).map((l) => JSON.parse(l)).filter((r) => !pos[0] || r.change === pos[0]);
    if (!rows.length) return console.log("(sin métricas)");
    const count = (e) => rows.filter((r) => r.event === e).length;
    console.log(`Tareas hechas: ${count("task_done")} | Reintentos: ${count("retry")} | Checks fallidos: ${count("check_fail")} | Retrabajo: ${count("rework")} | Comentarios de revisión: ${count("review_comment")}`);
    console.log(`Tokens: ${rows.filter((r) => r.event === "tokens").reduce((s, r) => s + (r.n || 0), 0)}`);
    const byCheck = {};
    for (const r of rows.filter((x) => x.event === "check_fail")) byCheck[r.check] = (byCheck[r.check] || 0) + 1;
    console.log("Fallos por check:", JSON.stringify(byCheck));
    console.log("\nAcción: propón a una persona reglas nuevas para AGENTS.md / skills según los fallos más frecuentes. No las apliques sin aprobación humana.");
  },
};

const ALIAS = { estado: "status", validar: "gate", aprobar: "approve", siguiente: "next", iniciar: "worktree", revisar: "check", cerrar: "done", verificar: "verify", metrica: "metric", tablero: "backlog" };
const name = ALIAS[cmd] || cmd;
if (!commands[name]) {
  console.log("Comandos: estado validar aprobar siguiente iniciar revisar cerrar verificar metrica tablero retro\n(equivalentes: status gate approve next worktree check done verify metric backlog retro)\nVer GUIA.md");
  process.exit(cmd ? 1 : 0);
}
commands[name]();
