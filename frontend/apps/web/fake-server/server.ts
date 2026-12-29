// Stands in for network, arrivals and live behind the edge proxy, for development and e2e.
// FIXTURE points at another JSON array of contract `Line`s; FAKE_PORT changes the port.
// FAULTS_ENABLED=false refuses faults; FAULT_COOLDOWN_MS shortens the wait between them.
import { readFileSync } from "node:fs";
import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import { pathToFileURL } from "node:url";
import type { Line } from "@yaviene/client";
import { WebSocketServer } from "ws";
import { ACCURACY, FakePipeline } from "./operations.ts";
import { fleetOf, snapshotOf, updatesOf } from "./simulation.ts";

const PORT = Number(process.env.FAKE_PORT ?? 4791);
const TICK_MS = 2_000;
const UNKNOWN_LINE_CODE = 4404;

const fixture = process.env.FIXTURE
  ? pathToFileURL(process.env.FIXTURE)
  : new URL("fixture.json", import.meta.url);
const lines = JSON.parse(readFileSync(fixture, "utf8")) as Line[];
const faultsEnabled = process.env.FAULTS_ENABLED !== "false";
const cooldown = process.env.FAULT_COOLDOWN_MS;
const pipeline = new FakePipeline(cooldown ? Number(cooldown) : undefined);
const activeVehicles = lines.reduce((total, line) => total + fleetOf(line).length, 0);

type Reply = { status: number; body?: unknown; headers?: Record<string, string> };
type Route = [method: string, path: RegExp, handle: (match: RegExpMatchArray) => Reply];

const problem = (status: number, title: string, headers?: Record<string, string>): Reply => ({
  status,
  headers: { "content-type": "application/problem+json", ...headers },
  body: { type: "about:blank", title, status },
});

const summaryOf = ({ directions: _directions, ...summary }: Line) => summary;

const routes: Route[] = [
  ["GET", /^\/api\/network\/v1\/lines$/, () => ({ status: 200, body: lines.map(summaryOf) })],
  [
    "GET",
    /^\/api\/network\/v1\/lines\/([^/]+)$/,
    ([, id]) => {
      const line = lines.find((candidate) => candidate.id === id);
      return line ? { status: 200, body: line } : problem(404, "Unknown line");
    },
  ],
  ["GET", /^\/api\/arrivals\/v1\/accuracy$/, () => ({ status: 200, body: ACCURACY })],
  [
    "GET",
    /^\/api\/live\/v1\/operations\/pipeline$/,
    () => ({ status: 200, body: pipeline.read(Date.now(), activeVehicles) }),
  ],
  [
    "POST",
    /^\/api\/live\/v1\/operations\/faults$/,
    () => {
      if (!faultsEnabled) return problem(403, "Fault injection is disabled");
      const wait = pipeline.crash(Date.now());
      return wait === null ? { status: 202 } : problem(429, "Too soon", { "retry-after": String(wait) });
    },
  ],
];

function answer(request: IncomingMessage, response: ServerResponse) {
  const path = new URL(request.url ?? "/", "http://fake").pathname;
  for (const [method, pattern, handle] of routes) {
    const match = request.method === method ? path.match(pattern) : null;
    if (!match) continue;
    const { status, body, headers } = handle(match);
    response.writeHead(status, { "content-type": "application/json", ...headers });
    response.end(body === undefined ? "" : JSON.stringify(body));
    return;
  }
  response.writeHead(404).end();
}

const server = createServer(answer);
const sockets = new WebSocketServer({ server });

sockets.on("connection", (socket, request) => {
  const id = request.url?.match(/^\/api\/live\/v1\/lines\/([^/]+)\/stream$/)?.[1];
  const line = lines.find((candidate) => candidate.id === id);
  if (!line) {
    socket.close(UNKNOWN_LINE_CODE, "unknown line");
    return;
  }
  socket.send(JSON.stringify(snapshotOf(line, Date.now())));
  const timer = setInterval(() => {
    for (const message of updatesOf(line, Date.now())) socket.send(JSON.stringify(message));
  }, TICK_MS);
  socket.on("close", () => clearInterval(timer));
});

server.listen(PORT, () => console.log(`Fake server on http://localhost:${PORT}`));
