# What would change in production

Ya viene **has not been deployed**. It runs on one machine with Docker Compose. This page separates
what exists from what would have to be done; none of the latter is implemented or tested.

## Redis

**Today:** one instance, with AOF `everysec` and a volume; `noeviction`, `maxmemory` 768 MB and a
1 GB container limit. When full it refuses writes and `ingestion` answers 503.

**Needed:**

- Replication with automatic failover: today losing it stops the whole flow. Redis replication is
  asynchronous, so a failover can lose recent writes and partition leases. The `tracking` database
  already refuses positions older than the stored one.
- Do not assume Redis Cluster works as is: reading a partition uses the lease key and the stream key
  in one script, and setting an event aside or replaying it writes to two streams in one
  transaction. Cluster requires those keys to share a slot, and the current names do not ensure it.
- Authentication and TLS. Today there is no password and it is only reachable inside the Compose
  network.

### Retention and memory

**Today:** each stream is trimmed to about 20,000 entries, across 8 partitions of 3 channels, plus
the dead-letter streams. The worst case with all three channels full is **estimated** at about
450 MB. `ingestion` refuses batches when the `tracking` backlog exceeds 10,000.

**Needed:** choose retention by recovery time rather than by count. By calculation, at 2,000
positions per second spread evenly, 20,000 entries per partition are 80 s of history: a consumer
stopped for longer loses events. More retention needs more memory, or a move to Kafka
([ADR 1](adr/0001-redis-streams-instead-of-kafka.md)).

## PostgreSQL

**Today:** one instance; a schema and a role per service; each service applies its migrations on
start. `arrivals` deletes predictions older than 24 hours.

**Needed:**

- A replica with automatic failover, or a managed service.
- Migrations compatible with the previous version, to upgrade without stopping.

## Backups

**Today:** none. The volumes are the only copy.

**Needed:** PostgreSQL backups with point-in-time recovery, and restore drills. What `arrivals` has
learned (segment times and calibration) takes operating time to rebuild; Redis queues lose their
value within minutes.

## Device authentication

**Today:** a single shared key (`X-Device-Key`) with a public default. Whoever has it can report the
position of any vehicle.

**Needed:** a key or certificate per device, bound to its `vehicleId`, with revocation and rotation.
A leaked key then affects one bus, not the fleet.

## Public access

**Today:** Caddy serves plain HTTP on all of the machine's interfaces. The read API, the WebSocket
and the pipeline status need no authentication and have no rate limit. A slow WebSocket client is
disconnected.

**Needed:** TLS (a release build of the mobile app already requires `https://`), rate and connection
limits, and restricted access to the operations screen and endpoints.

## Secrets

**Today:** default passwords and device key in `compose.yaml`, overridable with `.env`. PostgreSQL
passwords are only applied when the volume is created.

**Needed:** a secrets manager, no default values, rotation.

## Fault injection

**Today:** enabled by default (`FAULTS_ENABLED=true`), without authentication; only a 30 s cooldown
limits it.

**Needed:** disable it with `FAULTS_ENABLED=false`. The endpoint then answers 403 and `tracking`
stops listening for those orders.

## Scaling

| Service | Today | To grow |
|---|---|---|
| `ingestion` | 1 replica, no state of its own | More replicas behind a load balancer |
| `tracking` | 2 replicas sharing 8 partitions | Up to 8 are useful; more needs more partitions |
| `arrivals` | 1 instance ([ADR 5](adr/0005-single-arrivals-instance.md)) | Partition `vehicles.moved` by line; with 3 lines, up to 3 useful instances |
| `live` | 1 instance | More replicas spread the clients, but each reads every event; spreading that work means splitting by line |

Changing the number of partitions or their key requires draining or migrating the queues, to keep
the order per vehicle.

## Alerts and observability

**Today:** optional traces, metrics and a dashboard in a single demo container, sampling 100 %, with
no persistent data configured and Grafana open as administrator to the local machine only. **There
are no alerts.**

**Needed:** a persistent telemetry backend, lower sampling and alerts on at least:

- backlog of each consumer and delay up to `live`;
- 503 answers from `ingestion`;
- events in the `.dead` streams;
- partitions without an owner and process restarts;
- Redis memory.

## Events that fail

**Today:** an event that breaks its contract is set aside and can be replayed. A batch that satisfies
the contract but always fails to process is retried without limit and blocks its partition.

**Needed:** alerts on retries, and a rule for when to set such a batch aside.

## Delivery

**Today:** images are built locally. CI workflows exist but have never run, and none publishes images
or deploys.

**Needed:** run CI, publish versioned images and deploy with a way to roll back.
