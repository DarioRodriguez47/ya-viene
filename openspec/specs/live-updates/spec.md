# live-updates Specification

## Purpose

Mantiene al pasajero al día con los buses de su línea sin recargar y tras perder la conexión.

## Requirements

### Requirement: Snapshot first
The system SHALL send the full current state of the line as the first message of each connection.

#### Scenario: Connect
- **WHEN** a client opens an existing line
- **THEN** it receives a snapshot and then only changes of that line

#### Scenario: Service restart
- **WHEN** the service restarts and a client reconnects
- **THEN** the snapshot contains the vehicles active in the last 60 seconds

### Requirement: Unknown line
The system SHALL close connections to unknown lines with code 4404.

#### Scenario: Wrong line
- **WHEN** a client opens a line that does not exist
- **THEN** the connection closes with 4404

### Requirement: Remove silent vehicles
The system SHALL announce that a vehicle is gone after 60 seconds without a position.

#### Scenario: Lost signal
- **WHEN** a vehicle stops reporting
- **THEN** clients receive vehicle-gone and new snapshots omit it

### Requirement: Isolate slow clients
A slow client SHALL NOT delay others and SHALL be disconnected with code 1013 when its queue is full.

#### Scenario: One slow client
- **WHEN** one of two clients stops reading
- **THEN** the other keeps receiving updates on time
