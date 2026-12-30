# event-delivery Specification

## Purpose

Define qué garantiza el transporte de eventos a los servicios que publican y consumen, incluso cuando un proceso cae.

## Requirements

### Requirement: Order per vehicle
Events of one vehicle SHALL be handled in publication order.

#### Scenario: Several workers
- **WHEN** two workers consume a channel with events of many vehicles
- **THEN** each vehicle's events are handled in order

### Requirement: At least once
An event SHALL remain pending until its handler finishes.

#### Scenario: Crash before acknowledging
- **WHEN** a worker dies while handling a batch
- **THEN** the next owner of the partition handles that batch before newer events

#### Scenario: Temporary handler failure
- **WHEN** a handler fails and then recovers
- **THEN** the batch is retried with increasing delay and is not lost

### Requirement: Single owner
A partition SHALL have at most one active owner per consumer group.

#### Scenario: Owner disappears
- **WHEN** an owner stops renewing its lease
- **THEN** another worker takes the partition within 7 seconds

### Requirement: Poison events
An event that violates its contract SHALL be moved to a dead-letter stream with the reason and SHALL NOT block its partition.

#### Scenario: Malformed event
- **WHEN** a partition contains an invalid event between two valid ones
- **THEN** both valid events are handled and the invalid one is in the dead-letter stream
