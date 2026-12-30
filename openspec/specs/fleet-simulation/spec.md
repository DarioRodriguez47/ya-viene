# fleet-simulation Specification

## Purpose

Sustituye a los GPS reales para poder mostrar y medir el sistema sin presentar datos simulados como reales.

## Requirements

### Requirement: Realistic trips
The simulator SHALL run vehicles in both directions of every line, with speeds that vary by segment and over time and with dwell time at stops.

#### Scenario: Trip ends
- **WHEN** a vehicle reaches its terminal
- **THEN** it starts a trip in the opposite direction with a new trip id

### Requirement: Imperfect signal
The simulator SHALL add position noise, duplicates, late reports and losses at configurable rates.

#### Scenario: Reproducible run
- **WHEN** it runs twice with the same seed and clock
- **THEN** it produces the same reports

### Requirement: Respect backpressure
The simulator SHALL wait the indicated time after a 503.

#### Scenario: Refused batch
- **WHEN** ingestion answers 503 with Retry-After 2
- **THEN** the next attempt happens at least 2 seconds later
