# Spec Delta

## Purpose

Permite ver qué ocurre dentro del sistema y sostener con mediciones lo que se afirma de su capacidad.

## ADDED Requirements

### Requirement: End-to-end trace
With observability enabled, a position SHALL be traceable from ingestion to the live service in one trace.

#### Scenario: One position
- **WHEN** a position is reported
- **THEN** its trace contains ingestion, tracking and live

### Requirement: Optional
The system SHALL run without the observability components.

#### Scenario: Disabled
- **WHEN** the system starts without them
- **THEN** every service is healthy and logs no export errors

### Requirement: Repeatable load test
The project SHALL include a load test with explicit thresholds that reports accepted positions per second, p95 latency and end-to-end delay.

#### Scenario: Threshold missed
- **WHEN** a threshold is not met
- **THEN** the test ends with a failure code

### Requirement: No loss on crash
An automated test SHALL prove that the latest position of every vehicle survives a tracking crash.

#### Scenario: Crash under traffic
- **WHEN** a worker is crashed while positions arrive
- **THEN** every vehicle ends at its last reported position
