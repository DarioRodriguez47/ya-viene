# Architecture

Ya viene tells a passenger when the next bus reaches their stop, with a range instead of a false exact minute. Bus positions are simulated.

Why it is built this way, with its costs and failure modes: [case study](case-study.md). Measured
figures: [results](results.md). What production would need: [production](production.md).

```mermaid
flowchart LR
  SIM[simulator] -->|POST /v1/positions| ING[ingestion]
  EDGE[edge: Caddy] -->|positions from outside| ING
  ING -->|positions.reported| R[(Redis Streams, 8 partitions)]
  R --> TRK[tracking x2]
  TRK -->|vehicles.moved| R
  R --> ARR[arrivals]
  ARR -->|arrivals.predicted| R
  R --> LIVE[live]
  NET[network] --> TRK & ARR & LIVE & SIM
  WEB[web] & MOB[mobile] --> EDGE
  EDGE --> LIVE & NET & ARR
  TRK & ARR & NET --> DB[(PostgreSQL + PostGIS)]
```

Compose runs the simulator next to `ingestion`, so it skips the proxy; a real device would go
through it. The `observability` profile adds one container with the collector, Tempo, Prometheus and
Grafana. Nothing depends on it.

## Services

| Service | Owns | Why it is separate |
|---|---|---|
| network | lines, paths, stops (PostGIS, schema `network`) | Changes rarely; everyone else reads it |
| ingestion | nothing | Must stay up and fast even when processing is down |
| tracking | last position per vehicle (schema `tracking`) | CPU per event; scales by partition |
| arrivals | segment speeds, predictions, observed arrivals (schema `arrivals`) | The model changes at its own pace |
| live | in-memory view, open sockets | Holds the sockets; its load grows with viewers and with buses |
| simulator | virtual fleet | Stands in for real GPS devices |

A service never reads another service's schema. Each has its own database role.

## How an event travels

- **Order.** The vehicle decides the partition, 8 per channel. Each `tracking` worker holds a 5 s
  lease per partition, so one vehicle is handled by one worker at a time ([ADR 2](adr/0002-partition-leases.md)).
- **No loss, but repeats.** Consumers publish, save and only then acknowledge
  ([ADR 3](adr/0003-publish-before-persist.md)). Every consumer ignores what is not newer.
- **Bad events.** One that breaks its contract goes to `<channel>.dead`; an operator lists and
  replays it with `python -m yaviene_platform.dead_letters`. `live` only skips it. A valid event
  that makes the code fail is retried and stops its partition.
- **Too much input.** `ingestion` answers 503 with `Retry-After` when `tracking` has more than
  10,000 positions waiting. It does not watch `arrivals`.
- **Retention.** Streams keep about 20,000 entries per partition. A consumer further behind than
  that loses the oldest without warning.
- **Live view.** `live` keeps no database: on start it replays the last 90 s. It validates each event,
  turns its data into JSON once and sends that same text to every client. A client that falls more than
  100 messages behind is disconnected and gets a full snapshot when it returns.
- **Trace.** The envelope carries `traceparent`, so one trace follows a position across services.

## What limits each part

| Part | Today | To grow |
|---|---|---|
| ingestion | One replica, no state | Add replicas |
| tracking | Two replicas | Up to 8, one per partition |
| arrivals | One instance ([ADR 5](adr/0005-single-arrivals-instance.md)) | Repartition `vehicles.moved` by line |
| live | One process reads every event | Replicas split the viewers, not the events; splitting those needs a division by line |
| Redis, PostgreSQL, edge | One instance each | Accepted locally; see [production](production.md) |

## Layers inside a Python service

```
backend/services/<name>/src/<name>/
  domain/          pure rules and value objects; no I/O, no framework imports
  application/     one class per use case; depends on Protocol ports it declares in ports.py
  infrastructure/  adapters: Redis, PostgreSQL, HTTP
  entrypoints/     FastAPI routers or stream handlers; translate and delegate
  settings.py      pydantic-settings
  main.py          composition root; the only place that builds adapters
```

Dependencies point inwards. `import-linter` enforces it in CI.

## Code rules

- Guard clauses and early returns. No nested conditionals. Variation goes in a mapping or a polymorphic object, not in an if/elif chain.
- Frozen dataclasses for domain values; pydantic only at the edges.
- Time comes from an injected `Clock`. Tests never sleep on wall time.
- Errors are named exceptions, translated to problem+json in one place.
- Functions do one thing. Comments explain why, never what.
- No base class or option without a second real user.

## Front end

`frontend/` talks to the back end only through `/contracts`: REST and WebSocket behind the edge proxy. It never sees Redis or PostgreSQL. Code is grouped by feature (`features/line`, `features/arrivals`, `features/operations`), because hexagonal layers would only add files there.

## Repository

```
contracts/           event schemas, OpenAPI, AsyncAPI, WebSocket messages; the only thing both sides share
backend/libs/platform/   event bus, partition leases, dead letters, migrations, telemetry, HTTP errors, contract models
backend/services/    one folder per microservice
frontend/packages/client/   TypeScript client shared by web and mobile
frontend/apps/       web, mobile
data/                network.json built from OpenStreetMap
infra/               Caddy, Postgres roles, Grafana dashboard
load/                k6 load test and crash test
scripts/             checks, contract compatibility, trace check
openspec/            changes in progress and fulfilled specs
```
