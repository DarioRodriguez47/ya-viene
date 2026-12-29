# Measured results

**Preliminary.** Other work was running on the machine while these were taken. They are to be
repeated on a quiet machine before any figure is quoted elsewhere.

## Summary

- The latest run met the three load thresholds: 2,000 accepted positions per second, no failed
  requests, ingestion p95 36.3 ms.
- **The same profile also missed all three, three times**, while containers of other projects
  were running. See "Runs that missed".
- **The live view falls far behind at this rate**: in the latest run a position took 10.0 s (p50)
  and 12.2 s (p95) to reach the WebSocket. There is no threshold on this delay.
- Arrivals also falls behind (peak backlog 33,069 movements in the latest run).
- The crash test passed: every vehicle ended at its last reported position, and the partitions of
  the crashed worker had a new owner 5.2 s after the fault request.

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

## Latest runs

### Load test

- Date: 2026-12-29T23:43:28.815Z
- Machine: 13th Gen Intel(R) Core(TM) i9-13900H, 20 logical CPUs, 15.7 GiB RAM, Windows_NT 10.0.26300
- Docker 28.3.0: 20 CPUs, 7.6 GiB memory
- Containers of other projects running at the end: 1
- Commit: 153b1ac
- Command: `node load/load.mjs`
- Profile: ramp 30 s, hold 60 s at 2000 positions/s, batches of 50 positions per request, 4000 vehicles

| Measure | Result | Threshold |
|---|---|---|
| Accepted positions per second (hold) | 2000.8 | `count>=118800` met |
| Failed requests, ramp and hold (not 202, or a position rejected) | 0.000 % | `rate<0.01` met |
| Ingestion latency p50 / p95 / p99 / max (hold) | 9.4 ms / 36.3 ms / 177.9 ms / 357.8 ms | `p(95)<200` met |
| End-to-end delay p50 / p95 / p99 / max | 9995.0 ms / 12223.0 ms / 12515.0 ms / 12642.0 ms |  |
| Positions of the hold seen on the live socket | 120050 of 120050 (100.00 %) |  |
| Live sockets closed by the server | 0 |  |
| Request iterations k6 could not start | 0 |  |
| Peak tracking backlog (sampled every second) | 675 |  |
| Peak arrivals backlog (sampled every second) | 33069 |  |
| Time to empty both backlogs after k6 ended | 0.0 s |  |

The last row is zero because k6 keeps listening for 30 s after it stops sending.

### Crash test

- Date: 2026-12-29T23:44:02.805Z
- Machine: 13th Gen Intel(R) Core(TM) i9-13900H, 20 logical CPUs, 15.7 GiB RAM, Windows_NT 10.0.26300
- Docker 28.3.0: 20 CPUs, 7.6 GiB memory
- Containers of other projects running at the end: 1
- Commit: 153b1ac
- Command: `node load/crash.mjs`
- Traffic: 400 vehicles, one report each per second, stopped 2 s after the fault

| Measure | Result |
|---|---|
| Verdict | passed |
| From the fault request until the dead worker's partitions all had a new owner | 5.2 s |
| Tracking backlog emptied | yes |
| Vehicles that reported | 400 of 400 |
| Failed sends | 0 |
| Vehicles missing from the live snapshot | 0 |
| Vehicles behind their last report | 0 |
| Vehicles more than 50 m from their last report | 0 |
| Largest distance between a shown and a reported position | 0.0 m |

## Runs that missed

Same profile (ramp 30 s, hold 60 s, 2,000 positions per second, batches of 50) on the same
machine and date, with the load scripts before they were committed. Later edits to the scripts
changed only the report.

| Run | Other containers running | Accepted/s | Failed requests | Ingestion p95 | Delay p50 / p95 | Positions seen on live |
|---|---|---|---|---|---|---|
| 1 | 13 | 1901.7 | 3.500 % | 2581.1 ms | 33.8 s / 57.3 s | 29.85 % |
| 2 | 13 | 1730.8 | 9.637 % | 3271.1 ms | 46.5 s / 58.0 s | 22.94 % |
| 3 | 5 | 1637.5 | 13.688 % | 3038.0 ms | 48.0 s / 57.2 s | 23.39 % |

In all three the server closed the three live sockets of the test as too slow. Peak arrivals
backlog was 99,519 and 92,360 movements in runs 1 and 2.

## Looking for the bottleneck

Run 3 was followed, from a clean stack each time, by three more runs of the full profile:

| Run | Ingestion replicas | Other containers running | Accepted/s | Failed requests | Ingestion p95 | Delay p50 / p95 |
|---|---|---|---|---|---|---|
| 3 | 1 | 5 | 1637.5 | 13.688 % | 3038.0 ms | 48.0 s / 57.2 s |
| 4 | 2 | 1 | 2000.8 | 0.000 % | 31.5 ms | 11.1 s / 12.5 s |
| 5 | 1 | 1 | 2000.8 | 0.000 % | 45.3 ms | 12.3 s / 15.5 s |
| 6 | 2 | 1 | 2000.8 | 0.000 % | 32.3 ms | 3.6 s / 13.2 s |

One replica meets the thresholds when little else is running, so no second replica was added and
no code was changed. The misses coincide with other projects' containers, but the number of
containers is not a measure of their load: **the cause of the multi-second latency is not proven**.

What the evidence does show:

- **Live is limited to one core.** It used a full core during the holds, including with arrivals
  stopped. A sampling profile showed no single hotspot: reading the streams, validating, encoding
  and writing to sockets each take a share. The delay grows during sustained load: a 15 s run had
  a p50 of 108 ms, the 90 s profile about 10 s.
- **Arrivals is a single instance by design** (ADR 5) and does not keep up with 2,000 movements
  per second.
- **Ingestion is sensitive to what else runs.** With arrivals stopped, four shorter runs (ramp
  10 s, hold 30 s) met the error threshold, with p95 of 131.8, 141.4, 246.1 and 627.5 ms. In a
  stalled period with the whole pipeline running, its event loop had no idle samples, and failed
  requests came from waiting more than 2 s for one of its 8 Redis connections. Measured alone,
  parsing, building and serialising a batch of 50 costs about 0.8 ms of CPU.
- **Redis itself did not stall for seconds**: its latency monitor recorded at most 59 ms.

Possible next steps, none of them small or measured here: make live do less work per event or
split it by line, and partition `vehicles.moved` by line so arrivals can scale (ADR 5).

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
- One passing run is not a distribution. Repeats of the same profile varied widely.
- Backlogs are sampled about once a second, so peaks are lower bounds.
- The crash test proves that the **latest** position of each vehicle survives, not that every
  intermediate event was processed, and it does not check arrivals. Its 50 m tolerance is for
  path snapping: tracking prefers the less advanced spot within 45 m where a path passes twice
  close to itself. The time and trip of the report must match exactly.
- The takeover time includes the lease of the dead worker expiring (up to 5 s) and is measured
  by polling every 100 ms.
