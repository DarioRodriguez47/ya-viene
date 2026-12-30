# pipeline-operations Specification

## Purpose

Deja ver a cualquiera si el sistema está sano y comprobar en directo cómo se recupera de una caída.

## Requirements

### Requirement: Pipeline health
The system SHALL report status, active vehicles, lag per consumer and the owner of each tracking partition.

#### Scenario: Worker crash
- **WHEN** a worker dies
- **THEN** its partitions show no owner until another worker takes them

### Requirement: Fault requests
The system SHALL accept a fault request only when faults are enabled and at most once every 30 seconds.

#### Scenario: Disabled
- **WHEN** faults are disabled
- **THEN** the response is 403

#### Scenario: Too soon
- **WHEN** a second request arrives after 5 seconds
- **THEN** the response is 429 with Retry-After
