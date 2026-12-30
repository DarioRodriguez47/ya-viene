# web-design Specification

## Purpose

Define cómo la web presenta la próxima llegada, el recorrido y la operación para que se entiendan de un vistazo en cualquier pantalla y estado.

## Requirements

### Requirement: Next arrival first
The line page SHALL give the next arrival the largest text on the page, SHALL show up to two later arrivals below it, and SHALL draw each range on a scale from 0 to 30 minutes.

#### Scenario: Phone
- **WHEN** a passenger opens a line with a chosen stop on a 390 x 844 screen
- **THEN** the next arrival is visible without scrolling

#### Scenario: Scrolling the stops
- **WHEN** the passenger scrolls down the stops on a phone
- **THEN** the next arrival stays visible

#### Scenario: Wide range
- **WHEN** the range is as long as "12 a 17 min"
- **THEN** it fits its block without being cut

### Requirement: Every state in the same place
The arrivals block SHALL say what is happening when there is no arrival to show, and SHALL use yellow only for a real next arrival.

#### Scenario: No stop chosen
- **WHEN** no stop is chosen
- **THEN** the block asks for one, is not yellow, and shows how many buses of the line run in that direction and between which stops each one is

#### Scenario: Bus without prediction
- **WHEN** a bus is heading to the stop but no prediction has arrived yet
- **THEN** the block says the arrival is being calculated instead of saying that no bus is coming

#### Scenario: No buses
- **WHEN** no bus is heading to the stop
- **THEN** the block says so and offers the other direction

#### Scenario: Connection lost
- **WHEN** the connection is lost with data on screen
- **THEN** a notice shows the time of the data and the arrivals stay visible, marked as old

### Requirement: Recognisable stop and buses
The page SHALL mark the chosen stop with a label in the stops and in the route, and each bus SHALL point to where it is going.

#### Scenario: Southbound
- **WHEN** the passenger chooses south
- **THEN** the buses point down the list and the line selector shows southern destinations

#### Scenario: Real route
- **WHEN** a line is shown
- **THEN** its route is drawn from the real geometry and no label is cut

### Requirement: Readable operations
The operations page SHALL give each worker a symbol of its own, and SHALL tell a partition without owner and an affected one apart from a normal one with words.

#### Scenario: Worker crash
- **WHEN** a worker crashes
- **THEN** its partitions say "Sin dueño", keep an "Afectada" mark after the takeover, and the recovery time is shown

#### Scenario: Server down
- **WHEN** the server does not answer
- **THEN** the status band says so and the last data is marked as old

### Requirement: Recognisable tab
Each page SHALL have an icon and a title of its own.

#### Scenario: Several tabs
- **WHEN** a passenger has a line with a chosen stop and the operations page open
- **THEN** each tab title says which line and stop, or that it is the operations page

### Requirement: Any screen
The web SHALL work from 320 to 1920 pixels wide and with text at 200 % without cut text or sideways scrolling, SHALL meet WCAG AA contrast, and SHALL NOT load fonts, styles or scripts from other sites.

#### Scenario: Narrow screen
- **WHEN** the page is 320 pixels wide
- **THEN** every action is reachable and nothing overflows sideways

#### Scenario: No third parties
- **WHEN** a page loads
- **THEN** every request goes to its own origin
