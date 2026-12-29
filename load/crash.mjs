#!/usr/bin/env node
// Crash test: node load/crash.mjs [--no-up]. Crashes a tracking worker under traffic and exits
// non-zero unless every vehicle ends at the last position it reported.
import { setTimeout as sleep } from "node:timers/promises";
import { distanceMeters, reportOf, routesOf } from "./lib/fleet.mjs";
import {
  baseUrl,
  commandLine,
  context,
  deviceKey,
  drain,
  network,
  pipeline,
  startStack,
} from "./lib/stack.mjs";

const VEHICLES = 400;
const BATCH = 50;
// Every vehicle reports once a second.
const BATCH_EVERY_MS = (1000 * BATCH) / VEHICLES;
const WARM_UP_MS = 10_000;
// Shorter than the 5 s lease: the last report of the crashed worker's vehicles is sent while
// their partitions have no live owner, so only a successor that processes the backlog shows it.
const AFTER_FAULT_MS = 2000;
const TAKEOVER_LIMIT_MS = 30_000;
// Longer than the whole test, so that no vehicle starts a new trip in the middle of it.
const LONGEST_RUN_SECONDS = 600;
// Positions are snapped to the path, and where it passes twice close to itself tracking prefers
// the less advanced spot within 45 m (TrackingPolicy.tie_margin_meters). The time of the report
// has no tolerance: it must be exactly the last one sent.
const TOLERANCE_METERS = 50;

const routes = routesOf(network);
const run = { id: Math.floor(Date.now() / 1000), startedAt: Date.now() };
const lastReports = new Map();
const failedSends = [];
const inFlight = [];
let sent = 0;

async function sendBatch() {
  const now = Date.now();
  const positions = Array.from({ length: BATCH }, (_, i) =>
    reportOf(routes, (sent + i) % VEHICLES, run, now, LONGEST_RUN_SECONDS),
  );
  sent += BATCH;
  const response = await fetch(`${baseUrl}/api/ingestion/v1/positions`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Device-Key": deviceKey },
    body: JSON.stringify({ positions }),
    signal: AbortSignal.timeout(10_000),
  });
  const receipt = response.status === 202 ? await response.json() : null;
  if (receipt?.accepted !== BATCH) throw new Error(`status ${response.status}`);
  for (const position of positions) lastReports.set(position.vehicleId, position);
}

async function sendFor(milliseconds) {
  const until = Date.now() + milliseconds;
  while (Date.now() < until) {
    inFlight.push(sendBatch().catch((error) => failedSends.push(error.message)));
    await sleep(BATCH_EVERY_MS);
  }
}

const ownersNow = async () => (await pipeline()).partitions.map(({ owner }) => owner);

async function injectFault() {
  for (;;) {
    const response = await fetch(`${baseUrl}/api/live/v1/operations/faults`, { method: "POST" });
    if (response.status === 202) return;
    if (response.status !== 429) throw new Error(`the faults endpoint answered ${response.status}`);
    const seconds = Number(response.headers.get("retry-after"));
    console.error(`a fault was injected recently, waiting ${seconds} s`);
    await sendFor(seconds * 1000);
  }
}

/**
 * Milliseconds until a previous owner is gone and every partition has one again, or null. The
 * lease of a dead worker outlives it, so "every partition has an owner" alone proves nothing.
 */
async function takeover(before, since) {
  while (Date.now() - since < TAKEOVER_LIMIT_MS) {
    const owners = await ownersNow();
    const oneIsGone = before.some((owner) => !owners.includes(owner));
    if (oneIsGone && owners.every(Boolean)) return Date.now() - since;
    await sleep(100);
  }
  return null;
}

function snapshot(lineId) {
  const socket = new WebSocket(`${baseUrl.replace("http", "ws")}/api/live/v1/lines/${lineId}/stream`);
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`no snapshot of ${lineId}`)), 10_000);
    socket.onerror = () => reject(new Error(`cannot open the stream of ${lineId}`));
    socket.onmessage = ({ data }) => {
      clearTimeout(timer);
      socket.close();
      resolve(JSON.parse(data).vehicles);
    };
  });
}

function faultOf(sentReport, shown) {
  if (!shown) return "missing";
  const sameReport = Date.parse(shown.recordedAt) === Date.parse(sentReport.recordedAt);
  if (!sameReport || shown.tripId !== sentReport.tripId) return "behind";
  return distanceMeters(sentReport, shown) > TOLERANCE_METERS ? "misplaced" : null;
}

async function compare() {
  const snapshots = await Promise.all(network.lines.map((line) => snapshot(line.id)));
  const shown = new Map(snapshots.flat().map((vehicle) => [vehicle.vehicleId, vehicle]));
  const result = { missing: 0, behind: 0, misplaced: 0, farthest: 0 };
  for (const [vehicleId, sentReport] of lastReports) {
    const seen = shown.get(vehicleId);
    const fault = faultOf(sentReport, seen);
    if (fault) result[fault] += 1;
    if (seen && fault !== "behind")
      result.farthest = Math.max(result.farthest, distanceMeters(sentReport, seen));
  }
  return result;
}

const wrong = (result) => result.missing + result.behind + result.misplaced;

/** The live service reads the streams on its own, so give it a moment to catch up. */
async function settle() {
  const until = Date.now() + 10_000;
  let result = await compare();
  while (wrong(result) && Date.now() < until) {
    await sleep(1000);
    result = await compare();
  }
  return result;
}

function report(passed, recovery, drained, result) {
  const replaced =
    recovery === null
      ? `**never (limit ${TAKEOVER_LIMIT_MS / 1000} s)**`
      : `${(recovery / 1000).toFixed(1)} s`;
  return [
    "### Crash test",
    "",
    ...context(commandLine("crash.mjs")),
    `- Traffic: ${VEHICLES} vehicles, one report each per second, stopped ${AFTER_FAULT_MS / 1000} s after the fault`,
    "",
    "| Measure | Result |",
    "|---|---|",
    `| Verdict | ${passed ? "passed" : "**FAILED**"} |`,
    `| From the fault request until the dead worker's partitions all had a new owner | ${replaced} |`,
    `| Tracking backlog emptied | ${drained === null ? "**no**" : "yes"} |`,
    `| Vehicles that reported | ${lastReports.size} of ${VEHICLES} |`,
    `| Failed sends | ${failedSends.length} |`,
    `| Vehicles missing from the live snapshot | ${result.missing} |`,
    `| Vehicles behind their last report | ${result.behind} |`,
    `| Vehicles more than ${TOLERANCE_METERS} m from their last report | ${result.misplaced} |`,
    `| Largest distance between a shown and a reported position | ${result.farthest.toFixed(1)} m |`,
  ].join("\n");
}

startStack();
if ((await drain(180, ["tracking"])) === null)
  throw new Error("tracking was still busy before the test");

await sendFor(WARM_UP_MS);
const before = await ownersNow();
if (!before.every(Boolean)) throw new Error("a partition had no owner before the fault");
await injectFault();
const [recovery] = await Promise.all([takeover(before, Date.now()), sendFor(AFTER_FAULT_MS)]);
await Promise.all(inFlight);
const drained = await drain(30, ["tracking"]);
const result = await settle();

const passed =
  recovery !== null &&
  drained !== null &&
  !failedSends.length &&
  lastReports.size === VEHICLES &&
  !wrong(result);
console.log(report(passed, recovery, drained, result));
process.exitCode = passed ? 0 : 1;
