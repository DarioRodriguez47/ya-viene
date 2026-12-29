# 3. Publish, then persist, then acknowledge

**Decision.** Handlers publish the resulting event, save state, and acknowledge last. Event ids are deterministic.

**Why.** If state were saved first, a crash before publishing would make the retry look like a duplicate and the event would be lost. An outbox also solves it, but adds a table, a relay and delay to positions that go stale in seconds.

**Cost.** Consumers can see the same event twice, so all of them must be idempotent.
