# arrival-prediction Specification

## Purpose

Predice en qué rango de tiempo llega cada bus a sus paradas y mide qué tan buenas resultan esas predicciones.

## Requirements

### Requirement: Predict a range
The system SHALL publish, for each remaining stop of a moving vehicle, earliest, expected and latest times with earliest <= expected <= latest.

#### Scenario: Remaining stops only
- **WHEN** a vehicle has passed five stops
- **THEN** the prediction does not include them

#### Scenario: Farther stops
- **WHEN** two stops are ahead
- **THEN** the farther one has a later expected time and a range at least as wide

### Requirement: Learn from observations
The system SHALL update the expected time of a segment each time a vehicle completes it, and SHALL use a documented default before any observation.

#### Scenario: Traffic slows down
- **WHEN** vehicles repeatedly take longer on a segment
- **THEN** later predictions through it increase

### Requirement: Calibrated range
The system SHALL adjust the width of its ranges so that about 80 percent of observed arrivals fall inside.

#### Scenario: Ranges too narrow
- **WHEN** most arrivals fall outside their range
- **THEN** later ranges become wider

### Requirement: Report accuracy
The system SHALL report mean absolute error, baseline error and range coverage by prediction horizon for the last hour.

#### Scenario: No observations
- **WHEN** no arrival has been observed
- **THEN** the report has no buckets

#### Scenario: Redelivered event
- **WHEN** the same movement is delivered twice
- **THEN** the observed arrivals are counted once
