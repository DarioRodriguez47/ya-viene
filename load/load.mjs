#!/usr/bin/env node
// Load test: node load/load.mjs [--no-up]. Exits non-zero when a threshold is missed.
import { spawn } from "node:child_process";
import path from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import {
  backlogOf,
  commandLine,
  context,
  deviceKey,
  drain,
  pipeline,
  project,
  root,
  startStack,
} from "./lib/stack.mjs";

const IMAGE =
  "grafana/k6:1.4.2@sha256:3656673de3f30424e8ebcfa46acd9558d83b6a43612d0f668ffeac953950c6c7";
const DRAIN_LIMIT_SECONDS = 180;

const DEFAULTS = {
  LOAD_RATE: 2000,
  LOAD_BATCH: 50,
  LOAD_VEHICLES: 4000,
  LOAD_RAMP: 30,
  LOAD_HOLD: 60,
  LOAD_P95_MS: 200,
};
const settings = Object.fromEntries(
  Object.entries(DEFAULTS).map(([name, value]) => [name, Number(process.env[name] ?? value)]),
);

function runK6() {
  const env = { ...settings, BASE_URL: "http://edge", DEVICE_KEY: deviceKey };
  const args = [
    "run",
    "--rm",
    "--network",
    `${project}_default`,
    "-v",
    `${path.join(root, "load")}:/work/load:ro`,
    "-v",
    `${path.join(root, "data")}:/work/data:ro`,
    ...Object.entries(env).flatMap(([name, value]) => ["-e", `${name}=${value}`]),
    IMAGE,
    "run",
    "--quiet",
    "/work/load/k6/positions.js",
  ];
  const child = spawn("docker", args, { stdio: ["ignore", "pipe", "inherit"] });
  let stdout = "";
  child.stdout.on("data", (chunk) => (stdout += chunk));
  return new Promise((resolve, reject) => {
    child.on("error", reject);
    child.on("close", (code) => resolve({ code, stdout }));
  });
}

/** Largest backlog of each consumer group seen until `running` settles. */
async function peakBacklog(running) {
  const peaks = { tracking: 0, arrivals: 0 };
  let finished = false;
  running.finally(() => (finished = true)).catch(() => {});
  while (!finished) {
    // A probe that fails under load loses one sample, not the run.
    const health = await pipeline().catch(() => ({ consumers: [] }));
    for (const consumer of health.consumers)
      peaks[consumer.group] = Math.max(peaks[consumer.group], backlogOf(consumer));
    await sleep(1000);
  }
  return peaks;
}

const ms = (value) => `${value.toFixed(1)} ms`;
const spread = (trend) => ["p(50)", "p(95)", "p(99)", "max"].map((k) => ms(trend.values[k])).join(" / ");
const verdict = (metric) =>
  Object.entries(metric.thresholds)
    .map(([rule, { ok }]) => `\`${rule}\` ${ok ? "met" : "**MISSED**"}`)
    .join(", ");

function rowsOf(metrics, peaks, drained) {
  const latency = metrics["http_req_duration{scenario:hold}"];
  const delay = metrics.end_to_end_delay_ms;
  const errors = metrics.ingest_errors;
  const accepted = metrics.accepted_in_hold.values.count;
  const delivered = metrics.seen_on_live?.values.count ?? 0;
  const count = (name) => String(metrics[name]?.values.count ?? 0);
  const emptied =
    drained === null ? `**not empty after ${DRAIN_LIMIT_SECONDS} s**` : `${drained.toFixed(1)} s`;
  return [
    [
      "Accepted positions per second (hold)",
      (accepted / settings.LOAD_HOLD).toFixed(1),
      verdict(metrics.accepted_in_hold),
    ],
    [
      "Failed requests, ramp and hold (not 202, or a position rejected)",
      `${(errors.values.rate * 100).toFixed(3)} %`,
      verdict(errors),
    ],
    ["Ingestion latency p50 / p95 / p99 / max (hold)", spread(latency), verdict(latency)],
    ["End-to-end delay p50 / p95 / p99 / max", delivered ? spread(delay) : "no samples", ""],
    [
      "Positions of the hold seen on the live socket",
      `${delivered} of ${accepted} (${((delivered / accepted) * 100).toFixed(2)} %)`,
      "",
    ],
    ["Live sockets closed by the server", count("watchers_dropped"), ""],
    ["Request iterations k6 could not start", count("dropped_iterations"), ""],
    ["Peak tracking backlog (sampled every second)", String(peaks.tracking), ""],
    ["Peak arrivals backlog (sampled every second)", String(peaks.arrivals), ""],
    ["Time to empty both backlogs after k6 ended", emptied, ""],
  ];
}

function report(rows) {
  const { LOAD_RAMP, LOAD_HOLD, LOAD_RATE, LOAD_BATCH, LOAD_VEHICLES } = settings;
  return [
    "### Load test",
    "",
    ...context(commandLine("load.mjs")),
    `- Profile: ramp ${LOAD_RAMP} s, hold ${LOAD_HOLD} s at ${LOAD_RATE} positions/s, batches of ${LOAD_BATCH} positions per request, ${LOAD_VEHICLES} vehicles`,
    "",
    "| Measure | Result | Threshold |",
    "|---|---|---|",
    ...rows.map((row) => `| ${row.join(" | ")} |`),
  ].join("\n");
}

startStack();
if ((await drain(DRAIN_LIMIT_SECONDS)) === null)
  throw new Error("the pipeline was still busy before the test");
const running = runK6();
const peaks = await peakBacklog(running);
const { code, stdout } = await running;
const summary = stdout.split("\n").find((line) => line.startsWith("K6SUMMARY "));
if (!summary) throw new Error(`k6 exited with ${code} without a summary`);
const drained = await drain(DRAIN_LIMIT_SECONDS);
console.log(report(rowsOf(JSON.parse(summary.slice("K6SUMMARY ".length)), peaks, drained)));
process.exitCode = code;
