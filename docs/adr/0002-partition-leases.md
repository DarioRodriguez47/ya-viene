# 2. Partition leases for tracking workers

**Decision.** A worker consumes a partition only while it holds a Redis lease (`SET NX PX`, 5 s, renewed every 1.5 s). The consumer name is the partition, not the worker, so the next owner first reads the entries its predecessor left unacknowledged.

**Why.** Plain consumer groups hand events of one vehicle to different workers and break order.

**Cost.** A crash stops a partition for up to about 5 s. A paused worker may keep writing after its lease expires; storage only accepts a newer `recordedAt`, so a late write cannot move a bus backwards.
