#!/usr/bin/env node
// Builds and starts the whole system from empty volumes on its own project and port, waits for
// buses to move and removes it. Unit tests cannot see a service that fails to start in a container.
import { spawnSync } from "node:child_process";
import path from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const port = process.env.START_CHECK_PORT ?? "8089";

const compose = (...args) =>
  spawnSync("docker", ["compose", "-p", "yaviene-start-check", ...args], {
    cwd: root,
    env: { ...process.env, EDGE_PORT: port },
    stdio: "inherit",
  }).status === 0;

async function activeVehicles() {
  const url = `http://127.0.0.1:${port}/api/live/v1/operations/pipeline`;
  for (let attempt = 0; attempt < 30; attempt += 1) {
    const response = await fetch(url).catch(() => null);
    const vehicles = response?.ok ? (await response.json()).activeVehicles : 0;
    if (vehicles > 0) return vehicles;
    await sleep(1000);
  }
  return 0;
}

try {
  const vehicles = compose("up", "--build", "--wait") ? await activeVehicles() : 0;
  if (!vehicles) compose("logs", "--tail", "20");
  console.log(vehicles ? `✓ started, ${vehicles} active buses` : "✗ the system did not start");
  process.exitCode = vehicles ? 0 : 1;
} finally {
  compose("down", "-v");
}
