# vehicle-tracking Specification

## Purpose

Convierte posiciones GPS imperfectas en un avance confiable de cada bus a lo largo de su línea.

## Requirements

### Requirement: Snap to line
The system SHALL locate each accepted position on the path of its line and report progress from the first stop.

#### Scenario: Noisy position
- **WHEN** a position is 15 m away from the path
- **THEN** the published position lies on the path and offRouteMeters is close to 15

### Requirement: Ignore stale positions
The system SHALL ignore positions not newer than the last accepted one of the vehicle.

#### Scenario: Duplicate
- **WHEN** the same position arrives twice
- **THEN** the vehicle state changes once

#### Scenario: Late
- **WHEN** an older position arrives after a newer one
- **THEN** the vehicle does not move

### Requirement: No backward movement
Progress SHALL NOT decrease within a trip.

#### Scenario: Jitter at a stop
- **WHEN** noise places a stopped vehicle 10 m behind
- **THEN** progress stays the same

#### Scenario: New trip
- **WHEN** the vehicle starts a new trip
- **THEN** progress starts from the new position

### Requirement: Reject implausible positions
The system SHALL ignore positions over 150 m from the path, over 30 s in the future, or on an unknown line, and SHALL count each reason.

#### Scenario: Off route
- **WHEN** a position is 400 m from the path
- **THEN** no movement is published and the off-route counter grows

### Requirement: Controlled fault
Where faults are enabled, one request SHALL terminate exactly one tracking worker abruptly.

#### Scenario: Fault with two workers
- **WHEN** one fault is requested
- **THEN** one worker exits without cleanup, the other takes its partitions and no vehicle loses its latest position
