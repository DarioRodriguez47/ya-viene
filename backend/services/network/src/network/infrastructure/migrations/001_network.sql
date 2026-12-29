CREATE TABLE lines (
    id             text PRIMARY KEY,
    position       integer NOT NULL,
    code           text NOT NULL,
    name           text NOT NULL,
    system         text NOT NULL,
    south_terminal text NOT NULL,
    north_terminal text NOT NULL
);

CREATE TABLE directions (
    line_id       text NOT NULL REFERENCES lines ON DELETE CASCADE,
    direction     text NOT NULL CHECK (direction IN ('northbound', 'southbound')),
    length_meters double precision NOT NULL,
    path          geography(LineString, 4326) NOT NULL,
    PRIMARY KEY (line_id, direction)
);

CREATE TABLE stops (
    id              text PRIMARY KEY,
    line_id         text NOT NULL,
    direction       text NOT NULL,
    name            text NOT NULL,
    progress_meters double precision NOT NULL,
    location        geography(Point, 4326) NOT NULL,
    FOREIGN KEY (line_id, direction) REFERENCES directions ON DELETE CASCADE
);

CREATE INDEX stops_location ON stops USING gist (location);
