# passenger-mobile Specification

## Purpose

Da al pasajero las llegadas de sus paradas habituales al abrir el teléfono, incluso con mala señal.

## Requirements

### Requirement: Saved stops
The app SHALL keep saved stops on the device and show the next arrival range of each.

#### Scenario: Reopen
- **WHEN** the passenger saves a stop and reopens the app
- **THEN** the stop is there

#### Scenario: First use
- **WHEN** there are no saved stops
- **THEN** the app offers nearby stops and lines

### Requirement: Offline data
The app SHALL show the last received data with its time when offline, and SHALL NOT show arrivals whose latest time has passed.

#### Scenario: No signal
- **WHEN** the app opens offline with data from 3 minutes ago
- **THEN** it shows the remaining valid arrivals and states the time of the data

### Requirement: Nearby stops
The app SHALL request location only when the passenger opens nearby stops, and SHALL offer choosing by line when it is denied.

#### Scenario: Permission denied
- **WHEN** the passenger denies location
- **THEN** the app offers the list of lines

### Requirement: Declare the simulation
The app SHALL state that the buses are simulated and credit OpenStreetMap.

#### Scenario: Any arrival screen
- **WHEN** the passenger sees arrivals
- **THEN** the statement is reachable on that screen
