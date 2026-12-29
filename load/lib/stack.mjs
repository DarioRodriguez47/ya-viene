// The isolated Compose stack the measurements run against, and what both of them report.
import { execFileSync, spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

export const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
export const project = process.env.LOAD_PROJECT ?? "yaviene-load";
const port = process.env.EDGE_PORT ?? "8082";
export const baseUrl = `http://127.0.0.1:${port}`;
export const deviceKey = process.env.DEVICE_KEY ?? "local-demo-key";
export const network = JSON.parse(readFileSync(path.join(root, "data/network.json"), "utf8"));

/** Builds and starts the stack without the simulator, unless --no-up says it is ready. */
export function startStack() {
  if (process.argv.includes("--no-up")) return;
  const args = ["compose", "-p", project, "up", "-d", "--build", "--wait", "--scale", "simulator=0"];
  const { status } = spawnSync("docker", args, {
    cwd: root,
    env: { ...process.env, EDGE_PORT: port },
    // Standard output is kept for the report.
    stdio: ["ignore", 2, 2],
  });
  if (status !== 0) throw new Error("the stack did not start");
}

export async function pipeline() {
  const response = await fetch(`${baseUrl}/api/live/v1/operations/pipeline`, {
    signal: AbortSignal.timeout(10_000),
  });
  if (!response.ok) throw new Error(`pipeline answered ${response.status}`);
  return response.json();
}

export const backlogOf = (consumer) => consumer.lag + consumer.pending;

/** Seconds until no consumer has anything left to process, or null past the limit. */
export async function drain(limitSeconds, groups = ["tracking", "arrivals"]) {
  const started = Date.now();
  while (Date.now() - started < limitSeconds * 1000) {
    const { consumers } = await pipeline();
    const busy = consumers.filter((c) => groups.includes(c.group) && backlogOf(c) > 0);
    if (!busy.length) return (Date.now() - started) / 1000;
    await sleep(500);
  }
  return null;
}

const output = (command, args) => execFileSync(command, args, { cwd: root, encoding: "utf8" }).trim();

function otherContainers() {
  const format = '{{.Label "com.docker.compose.project"}}|{{.ID}}';
  return output("docker", ["ps", "--format", format])
    .split("\n")
    .filter((line) => line && !line.startsWith(`${project}|`)).length;
}

/** Markdown lines saying when, where and on what a figure was measured. */
export function context(command) {
  const docker = JSON.parse(output("docker", ["info", "--format", "{{json .}}"]));
  const gib = (bytes) => `${(bytes / 2 ** 30).toFixed(1)} GiB`;
  const dirty = output("git", ["status", "--porcelain"]) ? " with uncommitted changes" : "";
  const cpus = os.cpus();
  return [
    `- Date: ${new Date().toISOString()}`,
    `- Machine: ${cpus[0].model.trim()}, ${cpus.length} logical CPUs, ${gib(os.totalmem())} RAM, ${os.type()} ${os.release()}`,
    `- Docker ${docker.ServerVersion}: ${docker.NCPU} CPUs, ${gib(docker.MemTotal)} memory`,
    `- Containers of other projects running at the end: ${otherContainers()}`,
    `- Commit: ${output("git", ["rev-parse", "--short", "HEAD"])}${dirty}`,
    `- Command: \`${command}\``,
  ];
}

/** The command as typed, with the settings that change what it measures. */
export function commandLine(script) {
  const settings = Object.entries(process.env)
    .filter(([name]) => name.startsWith("LOAD_"))
    .map(([name, value]) => `${name}=${value} `);
  return `${settings.join("")}node load/${script} ${process.argv.slice(2).join(" ")}`.trim();
}
