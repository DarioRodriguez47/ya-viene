#!/usr/bin/env node
// Runs one kind of check on every workspace that exists, in parallel.
// Usage: node scripts/checks.mjs <lint|types|unit|integration>
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

const SIMULATION = "services/arrivals/tests/test_arrivals_simulation.py";

const CHECKS = {
  lint: {
    backend: ["uv run ruff check .", "uv run ruff format --check .", "uv run lint-imports"],
    frontend: ["pnpm -r lint"],
  },
  types: {
    backend: ["uv run mypy"],
    frontend: ["pnpm -r typecheck"],
  },
  unit: {
    // The simulation is most of the time of the suite, so it runs next to the rest.
    backend: [
      `uv run pytest -q -m "not integration" --ignore=${SIMULATION}`,
      `uv run pytest -q ${SIMULATION}`,
      "uv run pytest -q ../data/tests",
    ],
    frontend: ["pnpm -r test"],
  },
  integration: {
    backend: ['uv run pytest -q -m integration'],
  },
};

const MANIFESTS = { backend: "backend/pyproject.toml", frontend: "frontend/package.json" };

function run(command, workspace) {
  return new Promise((resolve) => {
    const output = [];
    const child = spawn(command, { cwd: path.join(root, workspace), shell: true });
    child.stdout.on("data", (chunk) => output.push(chunk));
    child.stderr.on("data", (chunk) => output.push(chunk));
    child.on("close", (code) => {
      console.log(`${code === 0 ? "✓" : "✗"} ${workspace}: ${command}`);
      if (code !== 0) console.log(Buffer.concat(output).toString("utf8"));
      resolve(code === 0);
    });
  });
}

const selected = CHECKS[process.argv[2]];
if (!selected) {
  console.error(`Usage: node scripts/checks.mjs <${Object.keys(CHECKS).join("|")}>`);
  process.exit(2);
}

const jobs = Object.entries(selected)
  .filter(([workspace]) => existsSync(path.join(root, MANIFESTS[workspace])))
  .flatMap(([workspace, commands]) => commands.map((command) => run(command, workspace)));

const results = await Promise.all(jobs);
process.exitCode = results.every(Boolean) ? 0 : 1;
