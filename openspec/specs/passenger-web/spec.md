# passenger-web Specification

## Purpose

Permite a un pasajero ver en segundos entre qué minutos llega el próximo bus a su parada.

## Requirements

### Requirement: Choose line and direction
The page SHALL let the passenger choose line and direction, and SHALL keep line, direction and stop in the URL.

#### Scenario: Shared link
- **WHEN** someone opens a link with line, direction and stop
- **THEN** the page shows that same selection

### Requirement: Arrival range
The page SHALL show each arrival as a range in whole minutes, nearest first, and SHALL NOT show a single exact minute as certain.

#### Scenario: Bus on its way
- **WHEN** a bus is expected between 4 and 6 minutes from now
- **THEN** the page shows 4 a 6 min

#### Scenario: Bus at the stop
- **WHEN** the earliest time has passed and the latest is under one minute away
- **THEN** the page shows Llegando

#### Scenario: No buses
- **WHEN** no bus is heading to the stop
- **THEN** the page says so and suggests what to do

### Requirement: Connection state
The page SHALL reconnect with increasing delay and show the age of its data while disconnected.

#### Scenario: Connection lost
- **WHEN** the connection drops for 10 seconds
- **THEN** the data stays visible with its time and updates after reconnecting

### Requirement: Declare the simulation
The page SHALL state that the buses are simulated and credit OpenStreetMap.

#### Scenario: First visit
- **WHEN** a visitor opens the page
- **THEN** both statements are visible without opening a menu

### Requirement: Accessible use
Every action SHALL work with the keyboard, text SHALL meet WCAG AA contrast, and motion SHALL stop when the visitor prefers reduced motion.

#### Scenario: Keyboard only
- **WHEN** a visitor uses only the keyboard
- **THEN** they can choose line, direction and stop with visible focus
