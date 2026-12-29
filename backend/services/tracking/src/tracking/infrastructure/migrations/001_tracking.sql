CREATE TABLE last_positions (
    vehicle_id      text PRIMARY KEY,
    trip_id         uuid NOT NULL,
    line_id         text NOT NULL,
    direction       text NOT NULL,
    recorded_at     timestamptz NOT NULL,
    progress_meters double precision NOT NULL
);
