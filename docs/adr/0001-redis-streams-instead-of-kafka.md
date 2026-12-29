# 1. Redis Streams instead of Kafka

**Decision.** Use Redis Streams with 8 explicit partitions per channel.

**Why.** We need order per vehicle, replay after a crash and consumer lag. Streams give all three, and the whole system must run on a laptop. RabbitMQ gives no simple ordered partitions; Kafka costs memory and operations this load does not justify.

**Cost.** We own partition assignment (see ADR 2). Retention is limited by memory. Past roughly one Redis node of throughput, Kafka becomes the right choice; only `libs/platform` would change.
