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

### Requirement: Survive a broker restart
Queued events SHALL survive a restart of the event broker, losing at most the last second of writes.

#### Scenario: Broker restart
- **WHEN** the broker restarts with unprocessed events
- **THEN** consumers reconnect without manual action and process those events

### Requirement: Replay dead letters
An operator SHALL be able to list dead-letter events with their reason and send them back to their original channel.

#### Scenario: Cause fixed
- **WHEN** the operator replays a corrected dead-letter stream
- **THEN** its events are processed and leave the dead-letter stream

### Requirement: Compatible contracts
Continuous integration SHALL reject incompatible changes to a published contract unless its version increases.

#### Scenario: Required field removed
- **WHEN** a change removes a required response or event field without a new version
- **THEN** the build fails and names the contract
