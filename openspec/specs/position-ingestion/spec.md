# position-ingestion Specification

## Purpose

Recibe posiciones GPS de los buses con rapidez y protege al resto del sistema cuando hay demasiada carga.

## Requirements

### Requirement: Device authentication
The system SHALL reject position reports without a valid device key.

#### Scenario: Wrong key
- **WHEN** a device sends a wrong key
- **THEN** the response is 401 and nothing is queued

### Requirement: Partial acceptance
The system SHALL queue the valid positions of a batch and report the index and reason of each invalid one.

#### Scenario: Mixed batch
- **WHEN** a batch has two valid positions and one with latitude 200
- **THEN** the response is 202 with accepted 2 and one rejection at its index

### Requirement: Backpressure
The system SHALL refuse new positions with 503 and Retry-After while the unprocessed backlog exceeds the configured limit.

#### Scenario: Saturated backlog
- **WHEN** the backlog exceeds the limit
- **THEN** the response is 503 with Retry-After

#### Scenario: Recovered backlog
- **WHEN** the backlog falls below the limit
- **THEN** positions are accepted again
