// Ingestion load through the edge, and the delay until each position shows on the live socket.
// Both ends run in this one process, so sending and receiving are timed by the same clock.
import http from "k6/http";
import ws from "k6/ws";
import exec from "k6/execution";
import { Counter, Rate, Trend } from "k6/metrics";
import { reportOf, routesOf } from "../lib/fleet.mjs";

const setting = (name) => Number(__ENV[name]);
const RATE = setting("LOAD_RATE");
const BATCH = setting("LOAD_BATCH");
const VEHICLES = setting("LOAD_VEHICLES");
const RAMP = setting("LOAD_RAMP");
const HOLD = setting("LOAD_HOLD");
const P95_MS = setting("LOAD_P95_MS");
// How long the watchers keep listening for positions sent at the end of the hold.
const TAIL = 30;

const network = JSON.parse(open("../../data/network.json"));
const routes = routesOf(network);
const lines = network.lines.map((line) => line.id);

const errors = new Rate("ingest_errors");
const accepted = new Counter("accepted_in_hold");
const delay = new Trend("end_to_end_delay_ms", true);
const seen = new Counter("seen_on_live");
const dropped = new Counter("watchers_dropped");

const requestsPerSecond = Math.ceil(RATE / BATCH);
const sender = { exec: "send", timeUnit: "1s", preAllocatedVUs: 100, maxVUs: 600, gracefulStop: "10s" };

export const options = {
  summaryTrendStats: ["p(50)", "p(95)", "p(99)", "max"],
  scenarios: {
    watch: {
      exec: "watch",
      executor: "shared-iterations",
      vus: lines.length,
      iterations: lines.length,
      maxDuration: `${RAMP + HOLD + TAIL + 30}s`,
    },
    ramp: {
      ...sender,
      executor: "ramping-arrival-rate",
      startRate: 1,
      stages: [{ target: requestsPerSecond, duration: `${RAMP}s` }],
    },
    hold: {
      ...sender,
      executor: "constant-arrival-rate",
      rate: requestsPerSecond,
      duration: `${HOLD}s`,
      startTime: `${RAMP}s`,
    },
  },
  thresholds: {
    ingest_errors: ["rate<0.01"],
    "http_req_duration{scenario:hold}": [`p(95)<${P95_MS}`],
    // A generator that cannot keep the rate would make the other two figures meaningless.
    accepted_in_hold: [`count>=${Math.floor(RATE * HOLD * 0.99)}`],
    seen_on_live: ["count>0"],
  },
};

export function setup() {
  return { id: Math.floor(Date.now() / 1000), startedAt: Date.now() };
}

export function send(run) {
  const first = exec.scenario.iterationInTest * BATCH;
  const now = Date.now();
  const positions = Array.from({ length: BATCH }, (_, i) =>
    reportOf(routes, (first + i) % VEHICLES, run, now),
  );
  const response = http.post(
    `${__ENV.BASE_URL}/api/ingestion/v1/positions`,
    JSON.stringify({ positions }),
    {
      headers: { "Content-Type": "application/json", "X-Device-Key": __ENV.DEVICE_KEY },
      timeout: "10s",
    },
  );
  const count = response.status === 202 ? response.json("accepted") : 0;
  errors.add(count !== BATCH);
  if (exec.scenario.name === "hold") accepted.add(count);
}

export function watch(run) {
  const line = lines[exec.scenario.iterationInTest];
  const holdFrom = run.startedAt + RAMP * 1000;
  const holdTo = holdFrom + HOLD * 1000;
  const url = `${__ENV.BASE_URL.replace("http", "ws")}/api/live/v1/lines/${line}/stream`;
  ws.connect(url, null, (socket) => {
    let done = false;
    socket.on("message", (text) => {
      const { type, vehicle } = JSON.parse(text);
      if (type !== "vehicle" || !vehicle.vehicleId.startsWith(`T${run.id}-`)) return;
      const sentAt = Date.parse(vehicle.recordedAt);
      if (sentAt < holdFrom || sentAt >= holdTo) return;
      delay.add(Date.now() - sentAt);
      seen.add(1);
    });
    socket.on("close", () => {
      if (!done) dropped.add(1);
    });
    socket.setTimeout(() => {
      done = true;
      socket.close();
    }, holdTo + TAIL * 1000 - Date.now());
  });
}

export function handleSummary(data) {
  return { stdout: `K6SUMMARY ${JSON.stringify(data.metrics)}\n` };
}
