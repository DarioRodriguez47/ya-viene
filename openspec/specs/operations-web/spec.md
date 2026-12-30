# operations-web Specification

## Purpose

Muestra a personas técnicas el estado real del sistema y cómo se recupera de una caída provocada.

## Requirements

### Requirement: Live health
The page SHALL show status, active buses, lag and the owner of each partition, refreshed at least every 2 seconds.

#### Scenario: Backend unreachable
- **WHEN** the API does not answer
- **THEN** the page says so and keeps the last known data marked as old

### Requirement: Provoke a fault
The page SHALL let the visitor crash a worker and SHALL measure the time until every partition has an owner again.

#### Scenario: Recovery
- **WHEN** the visitor crashes a worker
- **THEN** the affected partitions are marked and the recovery time is shown when it ends

#### Scenario: Too soon
- **WHEN** the API answers 429
- **THEN** the page says how many seconds to wait

### Requirement: Measured accuracy
The page SHALL show error, baseline error and coverage per horizon, with the number of samples.

#### Scenario: No samples
- **WHEN** there are no buckets
- **THEN** the page explains that it needs observed arrivals
