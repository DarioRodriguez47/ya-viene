# Architecture

Ya viene tells a passenger when the next bus reaches their stop, with a range instead of a false exact minute.

```mermaid
flowchart LR
  SIM[simulator] -->|POST /v1/positions| EDGE[edge: Caddy]
  EDGE --> ING[ingestion]
  ING -->|positions.reported| R[(Redis Streams, 8 partitions)]
  R --> TRK[tracking x2]
  TRK -->|vehicles.moved| R
  R --> ARR[arrivals]
  ARR -->|arrivals.predicted| R
  R --> LIVE[live]
  NET[network] --> TRK & ARR & LIVE & SIM
  WEB[web] & MOB[mobile] --> EDGE
  EDGE --> LIVE & NET & ARR
```

## Services

| Service | Owns | Why it is separate |
|---|---|---|
| network | lines, paths, stops (PostGIS, schema `network`) | Changes rarely; everyone else reads it |
| ingestion | nothing | Must stay up and fast even when processing is down |
| tracking | last position per vehicle (schema `tracking`) | CPU per event; scales by partition |
| arrivals | segment speeds, predictions, observed arrivals (schema `arrivals`) | The model changes at its own pace |
| live | in-memory view, open sockets | Scales with viewers, not with buses |
| simulator | virtual fleet | Stands in for real GPS devices |

A service never reads another service's schema. Each has its own database role.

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
backend/libs/platform/   event bus, partition leases, migrations, telemetry, HTTP errors, contract models
backend/services/    one folder per microservice
frontend/packages/client/   TypeScript client shared by web and mobile
frontend/apps/       web, mobile
data/                network.json built from OpenStreetMap
infra/  load/        Caddy, Postgres roles, Grafana; k6 scenarios
openspec/            changes in progress and fulfilled specs
```
