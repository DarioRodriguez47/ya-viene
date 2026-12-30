# Measured results

Taken on 2026-12-29 (local time) on one laptop: 13th Gen Intel Core i9-13900H, 20 logical CPUs,
15.7 GiB RAM, Windows 11; Docker 28.3.0 with 20 CPUs and 7.6 GiB. All data is simulated.

## Summary

- **Load, 2,000 positions per second:** 8 of 10 full runs of the current code met the three
  thresholds. One missed the latency threshold by little (p95 208 ms) and one failed clearly
  (2.2 % of requests failed, p95 2.3 s). **The cause of that variation was not found.** Read 2,000
  positions per second as the edge of what this setup takes, not as a comfortable capacity.
- **Delay until the live socket:** p95 between 0.11 and 1.2 s in nine runs, 6.6 s in the failed one.
- **Crash of a tracking worker:** passed. All 400 vehicles ended at their last reported position, and
  the partitions of the dead worker had a new owner 5.9 s after the fault request.
- **Trace:** one position appears in one trace in ingestion, tracking, live and arrivals.
- The demo fleet is 48 buses, about 24 positions per second.

## How to run

Needs Docker and Node 22. Both commands build and start their own stack (Compose project
`yaviene-load`, edge on port 8082) without the simulator, print a Markdown block like the ones
below and exit non-zero on failure. They were run on Windows; they have not been run on Linux.

```sh
node load/load.mjs     # load test: about 3 minutes
node load/crash.mjs    # crash test: under a minute
docker compose -p yaviene-load down -v    # clean up
```

For a comparable load figure, clean up first so the run starts from empty streams and tables.
`--no-up` uses the stack as it is. `EDGE_PORT` and `LOAD_PROJECT` move the stack elsewhere.

The load test sends **batches of 50 positions per request** (40 requests per second at the
target), from 4,000 vehicles on the paths of `data/network.json`, each reporting about every 2 s.
It ramps for 30 s and holds for 60 s. Latency is measured by k6 through the edge proxy. The
end-to-end delay runs from the moment a batch is built to the moment k6 receives the position on
the line's WebSocket; both ends use the clock of the one k6 process. k6 is pinned by digest in
`load/load.mjs`.

## Load test

Commit `28eb262`, command `node load/load.mjs`: ramp 30 s, hold 60 s at 2,000 positions per second,
batches of 50, 4,000 vehicles. Each run started from an empty stack. These are all the full runs made
with that code, in order. Every one kept its live sockets open.

| Run | Accepted/s | Failed requests | Ingestion p50 / p95 | Delay p50 / p95 / max | Seen on the socket | Peak arrivals backlog | Thresholds |
|---|---|---|---|---|---|---|---|
| 1 | about 2,000 | 0 % | p95 8 ms | 62 / 114 / 641 ms | 100 % | 2,374 | met |
| 2 | about 2,000 | 0 % | p95 60 ms | 73 / 390 / 731 ms | 100 % | 7,703 | met |
| 3 | about 2,000 | 0 % | p95 7 ms | 60 / 111 / 261 ms | 100 % | 992 | met |
| 4 | about 2,000 | 0 % | p95 30 ms | 73 / 714 / 1,056 ms | 100 % | 11,096 | met |
| 5 | 1,946.7 | 2.189 % | 10.3 / 2,285.8 ms | 112 / 6,636 / 12,498 ms | 97.39 % | 56,468 | **all missed** |
| 6 | 2,000.0 | 0 % | 8.6 / 130.0 ms | 95 / 927 / 1,501 ms | 100 % | 19,140 | met |
| 7 | 2,000.0 | 0 % | 6.2 / 35.2 ms | 74 / 262 / 714 ms | 100 % | 7,137 | met |
| 8 | 2,000.8 | 0 % | 13.1 / 208.3 ms | 147 / 1,202 / 2,154 ms | 100 % | 32,172 | **latency missed** |
| 9 | 2,000.8 | 0 % | 6.1 / 28.6 ms | 71 / 177 / 640 ms | 100 % | 6,459 | met |
| 10 | 2,000.0 | 0 % | 5.1 / 38.6 ms | 70 / 244 / 538 ms | 100 % | 6,947 | met |

Thresholds: at least 118,800 positions accepted in the hold, under 1 % of failed requests, ingestion
p95 under 200 ms. The delay has no threshold in the test.

### What was ruled out about the variation

- Run 8 was sampled every few seconds: Redis reported no delayed fsync, and the pressure counters of
  the Docker VM showed no waiting for memory and at most about 4 % for CPU and 2 % for disk.
- The processor stayed near 86 % of its nominal clock under load in runs 9 and 10, which passed, and
  near 85 % in run 8, which did not. Clock speed does not explain the difference.
- Run 5 was not sampled, so its cause is unknown. When a run goes badly the arrivals backlog is also
  high, but which one causes the other was not established.

## Crash test

Commit `28eb262`, command `node load/crash.mjs`, 2026-12-30T00:31Z: 400 vehicles, one report each per
second, stopped 2 s after the fault.

| Measure | Result |
|---|---|
| Verdict | passed |
| From the fault request until the dead worker's partitions all had a new owner | 5.9 s |
| Tracking backlog emptied | yes |
| Vehicles that reported / failed sends | 400 of 400 / 0 |
| Vehicles missing from the live snapshot, or behind their last report | 0 |
| Largest distance between a shown and a reported position | 0.0 m |

An earlier run, on commit `153b1ac`, took 5.2 s.

## Trace

With `infra/observability.env`, `python scripts/check_trace.py` on commit `28eb262` posted one
position and found a single trace holding ingestion, tracking, live and arrivals.

## Accuracy of the ranges

`GET /api/arrivals/v1/accuracy` at 2026-12-30T01:02Z, about 21 minutes after starting from an empty
database with the 48 simulated buses. Other tests ran on the machine meanwhile. The goal is that 80 %
of arrivals fall inside the predicted range.

| Minutes ahead | Arrivals measured | Inside the range | Mean error | Mean error assuming 18 km/h |
|---|---|---|---|---|
| 0 to 3 | 442 | 84.4 % | 19.6 s | 21.7 s |
| 3 to 10 | 374 | 84.8 % | 44.8 s | 48.9 s |
| 10 to 30 | 195 | 87.2 % | 78.2 s | 79.1 s |

The ranges hold slightly more than intended, so they are a little wider than needed. After this short
time the model beats the constant speed only by 1 to 10 %. This describes the simulation, not Quito's
traffic.

## How the delay was reduced

The first versions took seconds to show a position at this rate. Same profile, clean stack:

| Code | Change | Delay p95 |
|---|---|---|
| `153b1ac` | Before | 12.2 s |
| `e487257` | Native Redis parser, uvloop, no unpublished predictions | 34.4 s and 13.0 s |
| Working copy | Validated payload sent as is | 1.7 s, 8.8 s and 8.9 s |
| `28eb262` | Also no spans without telemetry, and one event loop turn per batch | the ten runs above |

- The first change did not help: **the guess was wrong**. A profile taken with clients connected showed
  where the time went. `live` used a full core, and about a quarter of it rebuilt messages that
  already had the right format.
- The effect of each later change was not isolated, and variation between runs is large.
- **A trap:** two runs against a stack already in use reported a p95 near 0.1 s. In the one whose full
  report was kept, the server had closed the test's sockets and only 1 % of the positions had been
  seen. A delay counts only next to the share of positions seen and the sockets closed, which is why
  the report prints them together.
- Before any of this, three runs with 5 to 13 containers of other projects running missed every
  threshold, with 3.5 to 13.7 % of failed requests.

Not done, and not measured: dividing `live` by line, and partitioning `vehicles.moved` by line so that
arrivals can scale ([ADR 5](adr/0005-single-arrivals-instance.md)).

## Proof that the tests can fail

- Load: `LOAD_P95_MS=1 LOAD_RAMP=5 LOAD_HOLD=10 node load/load.mjs --no-up` reported
  `p(95)<1` **MISSED** (measured 17.4 ms) and exited with code 99. In PowerShell, set the
  variables with `$env:NAME = "value"`.
- Crash: with a single tracking worker whose restart was disabled
  (`docker update --restart=no`), `node load/crash.mjs --no-up` reported **FAILED**: no takeover
  within 30 s, backlog not emptied, 400 of 400 vehicles missing from the snapshot (by then their
  positions had expired), exit code 1.

## Limits

- One laptop with Docker Desktop on Windows; k6, the services, Redis and PostgreSQL share it.
  Nothing here says what a server, or a real network between devices and the edge, would do.
- The load is uniform: valid positions, a steady rate, three WebSocket clients, one per line.
- Ten runs on one evening are not a distribution, and they varied widely (see above).
- Backlogs are sampled about once a second, so peaks are lower bounds.
- The crash test proves that the **latest** position of each vehicle survives, not that every
  intermediate event was processed, and it does not check arrivals. Its 50 m tolerance is for
  path snapping: tracking prefers the less advanced spot within 45 m where a path passes twice
  close to itself. The time and trip of the report must match exactly.
- The takeover time includes the lease of the dead worker expiring (up to 5 s) and is measured
  by polling every 100 ms.
