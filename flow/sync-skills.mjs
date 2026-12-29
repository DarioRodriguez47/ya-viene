#!/usr/bin/env node
// Copia .agents/skills a .claude/skills y .github/skills para que cualquier cliente las cargue.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const src = path.join(ROOT, ".agents", "skills");
for (const dest of [".claude/skills"]) {
  for (const d of fs.readdirSync(src).filter((n) => n.startsWith("flow-"))) {
    fs.cpSync(path.join(src, d), path.join(ROOT, dest, d), { recursive: true });
  }
  console.log(`✓ skills flow-* sincronizadas en ${dest}`);
}
