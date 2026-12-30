# Spec Delta

## Purpose

Define el fondo de calles que ubica cada línea en la ciudad y cómo acercarse a una parada.

## ADDED Requirements

### Requirement: Streets under the route
The route panel SHALL draw the streets, parks and water of Quito under the route, the stops and the buses, aligned with them, and SHALL fill the panel for every line at every zoom.

#### Scenario: Any line
- **WHEN** a passenger opens any line
- **THEN** the streets cover the whole panel and the route follows them

#### Scenario: Readable labels
- **WHEN** a label lies over the streets
- **THEN** it keeps WCAG AA contrast and is not cut

### Requirement: Zoom to a stop
The map SHALL move close to a stop when the passenger chooses it, SHALL offer buttons to zoom in, zoom out and see the whole line, and SHALL NOT move outside the drawn area.

#### Scenario: Choosing a stop
- **WHEN** the passenger chooses a stop
- **THEN** the map centres on it, shows the names of the stops in view, and the buses keep moving

#### Scenario: Whole line
- **WHEN** the passenger presses "Ver toda la línea"
- **THEN** the map shows both terminals again

#### Scenario: Keyboard only
- **WHEN** the passenger uses only the keyboard
- **THEN** the map can be zoomed, moved and reset

#### Scenario: Reduced motion
- **WHEN** the device asks for reduced motion
- **THEN** the map changes view without animation

### Requirement: The page still scrolls
The map SHALL NOT trap the scrolling of the page.

#### Scenario: Wheel over the map
- **WHEN** the passenger turns the wheel up over the map, or turns it either way with Ctrl
- **THEN** the map zooms and the page does not move

#### Scenario: Wheel down on the whole line
- **WHEN** the passenger turns the wheel down without Ctrl over the map while it shows the whole line
- **THEN** the page scrolls and the zoom does not change

#### Scenario: Finger on the whole line
- **WHEN** the passenger drags one finger up over the map while it shows the whole line
- **THEN** the page scrolls

### Requirement: Self-contained and light
The background SHALL be served from the web's own origin, SHALL transfer at most 200 KB compressed, and SHALL NOT be needed to use the page.

#### Scenario: Background missing
- **WHEN** the background does not load
- **THEN** the route, the stops and the buses are shown on the plain panel, with no broken image mark

### Requirement: Reproducible source
The background SHALL be built from an OpenStreetMap extract kept in the repository, and the page SHALL credit OpenStreetMap contributors.

#### Scenario: Rebuild
- **WHEN** the generator runs twice on the same extract
- **THEN** both outputs are identical
