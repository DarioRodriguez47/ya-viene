CREATE TABLE vehicles (
    vehicle_id          text PRIMARY KEY,
    trip_id             uuid NOT NULL,
    at                  timestamptz NOT NULL,
    progress_meters     double precision NOT NULL,
    crossing_stop_index integer,
    crossing_at         timestamptz,
    published_at        timestamptz
);

CREATE TABLE segments (
    line_id       text NOT NULL,
    direction     text NOT NULL,
    segment_index integer NOT NULL,
    mean_seconds  double precision NOT NULL,
    variance      double precision NOT NULL,
    PRIMARY KEY (line_id, direction, segment_index)
);

CREATE TABLE calibration (
    horizon text PRIMARY KEY,
    factor  double precision NOT NULL
);

CREATE TABLE predictions (
    trip_id     uuid NOT NULL,
    stop_id     text NOT NULL,
    horizon     text NOT NULL,
    earliest_at timestamptz NOT NULL,
    expected_at timestamptz NOT NULL,
    latest_at   timestamptz NOT NULL,
    baseline_at timestamptz NOT NULL,
    observed_at timestamptz,
    PRIMARY KEY (trip_id, stop_id, horizon)
);

CREATE INDEX predictions_observed ON predictions (observed_at);
CREATE INDEX predictions_expected ON predictions (expected_at);
