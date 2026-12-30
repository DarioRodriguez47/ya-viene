# transit-network Specification

## Purpose

Da a pasajeros y servicios una única fuente sobre las líneas troncales de Quito, sus trazados y sus paradas.

## Requirements

### Requirement: List lines
The system SHALL list every line with its code, system and terminals.

#### Scenario: Loaded network
- **WHEN** a client requests the lines
- **THEN** the response contains trole-c1, trole-c4 and ecovia-e1

### Requirement: Line detail
The system SHALL return, for both directions, the path and the stops ordered by strictly increasing progress.

#### Scenario: Existing line
- **WHEN** a client requests trole-c1
- **THEN** each direction starts at progress 0, ends at the last stop and every stop lies within 60 m of the path

#### Scenario: Unknown line
- **WHEN** a client requests a line that does not exist
- **THEN** the response is 404 with problem details

### Requirement: Nearby stops
The system SHALL return stops within a radius ordered by distance.

#### Scenario: Stops in range
- **WHEN** a client sends a point next to La Alameda
- **THEN** the nearest stop comes first with its distance in metres

#### Scenario: Nothing in range
- **WHEN** a client sends a point outside Quito
- **THEN** the response is an empty list

### Requirement: Data attribution
The system SHALL ship the network data with its OpenStreetMap attribution and licence.

#### Scenario: Reading the data
- **WHEN** someone opens the network data file
- **THEN** it states the source, the licence and the extraction date
