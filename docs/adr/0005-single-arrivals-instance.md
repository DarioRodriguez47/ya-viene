# 5. One active arrivals instance

**Decision.** Run a single `arrivals` instance. It keeps segment statistics, calibration and trips in memory, writes them through to PostgreSQL and reloads them on start. If publishing or saving fails, the process exits and restarts from the saved state instead of trying to undo changes in memory.

**Why.** Partitions follow the vehicle, but segment speeds and calibration belong to the line. Two instances would learn from half the buses each and overwrite one another. One process handles far more than the city's trunk fleet.

**Cost.** Predictions pause while it restarts; bus positions keep flowing. To scale out, repartition `vehicles.moved` by line, so one instance owns everything a line needs.
