from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

import asyncpg
from asyncpg.pool import PoolConnectionProxy
from yaviene_platform.migrations import run_migrations

from arrivals.application.ports import Changes, ObservedPrediction
from arrivals.domain.horizon import Horizon
from arrivals.domain.measurement import PredictionRecord
from arrivals.domain.movement import Direction
from arrivals.domain.prediction import Arrival
from arrivals.domain.state import ModelState
from arrivals.domain.travel_time import TravelTime
from arrivals.domain.trip import Crossing, TripState

SCHEMA = "arrivals"
MIGRATIONS = Path(__file__).parent / "migrations"

_HORIZONS = {horizon.label: horizon for horizon in Horizon}
_RECORD_COLUMNS = "trip_id, stop_id, horizon, earliest_at, expected_at, latest_at, baseline_at"


async def migrate(pool: asyncpg.Pool) -> None:
    await run_migrations(pool, MIGRATIONS, SCHEMA)


class PostgresArrivalsStore:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def load(self) -> ModelState:
        async with (
            self._pool.acquire() as connection,
            connection.transaction(isolation="repeatable_read", readonly=True),
        ):
            vehicles = await connection.fetch("SELECT * FROM arrivals.vehicles")
            segments = await connection.fetch("SELECT * FROM arrivals.segments")
            factors = await connection.fetch("SELECT * FROM arrivals.calibration")
            # Trips that no vehicle is on any more will never be observed.
            pending = await connection.fetch(
                f"SELECT {_RECORD_COLUMNS} FROM arrivals.predictions "
                "WHERE observed_at IS NULL "
                "AND trip_id IN (SELECT trip_id FROM arrivals.vehicles)"
            )
        return ModelState(
            trips={row["vehicle_id"]: _trip(row) for row in vehicles},
            segments={
                ((row["line_id"], Direction(row["direction"])), row["segment_index"]): TravelTime(
                    row["mean_seconds"], row["variance"]
                )
                for row in segments
            },
            factors={_HORIZONS[row["horizon"]]: row["factor"] for row in factors},
            pending=tuple(map(_record, pending)),
        )

    async def save(self, changes: Changes, expire_before: datetime) -> None:
        async with self._pool.acquire() as connection, connection.transaction():
            await _save_vehicles(connection, changes)
            await _save_statistics(connection, changes)
            # New predictions first: a batch may both make one and see its bus arrive.
            await _save_predictions(connection, changes)
            await connection.execute(
                "DELETE FROM arrivals.predictions WHERE expected_at < $1", expire_before
            )

    async def observed_since(self, since: datetime) -> Sequence[ObservedPrediction]:
        rows = await self._pool.fetch(
            f"SELECT {_RECORD_COLUMNS}, observed_at FROM arrivals.predictions "
            "WHERE observed_at >= $1",
            since,
        )
        return [ObservedPrediction(_record(row), row["observed_at"]) for row in rows]


async def _save_vehicles(connection: PoolConnectionProxy, changes: Changes) -> None:
    await connection.executemany(
        "INSERT INTO arrivals.vehicles VALUES ($1, $2, $3, $4, $5, $6, $7) "
        "ON CONFLICT (vehicle_id) DO UPDATE SET trip_id = excluded.trip_id, at = excluded.at, "
        "progress_meters = excluded.progress_meters, "
        "crossing_stop_index = excluded.crossing_stop_index, "
        "crossing_at = excluded.crossing_at, published_at = excluded.published_at",
        [_vehicle_row(vehicle_id, trip) for vehicle_id, trip in changes.trips.items()],
    )


async def _save_statistics(connection: PoolConnectionProxy, changes: Changes) -> None:
    await connection.executemany(
        "INSERT INTO arrivals.segments VALUES ($1, $2, $3, $4, $5) "
        "ON CONFLICT (line_id, direction, segment_index) DO UPDATE "
        "SET mean_seconds = excluded.mean_seconds, variance = excluded.variance",
        [
            (line_id, direction.value, index, time.mean_seconds, time.variance)
            for ((line_id, direction), index), time in changes.segments.items()
        ],
    )
    await connection.executemany(
        "INSERT INTO arrivals.calibration VALUES ($1, $2) "
        "ON CONFLICT (horizon) DO UPDATE SET factor = excluded.factor",
        [(horizon.label, factor) for horizon, factor in changes.factors.items()],
    )


async def _save_predictions(connection: PoolConnectionProxy, changes: Changes) -> None:
    await connection.executemany(
        f"INSERT INTO arrivals.predictions ({_RECORD_COLUMNS}) "
        "VALUES ($1, $2, $3, $4, $5, $6, $7) ON CONFLICT DO NOTHING",
        [
            (
                record.trip_id,
                record.arrival.stop_id,
                record.horizon.label,
                record.arrival.earliest_at,
                record.arrival.expected_at,
                record.arrival.latest_at,
                record.baseline_at,
            )
            for record in changes.records
        ],
    )
    await connection.executemany(
        "UPDATE arrivals.predictions SET observed_at = $3 "
        "WHERE trip_id = $1 AND stop_id = $2 AND observed_at IS NULL",
        [(seen.trip_id, seen.stop_id, seen.at) for seen in changes.observations],
    )


def _vehicle_row(vehicle_id: str, trip: TripState) -> tuple[object, ...]:
    crossing = trip.last_crossing
    return (
        vehicle_id,
        trip.trip_id,
        trip.at,
        trip.progress_meters,
        crossing.stop_index if crossing else None,
        crossing.at if crossing else None,
        trip.published_at,
    )


def _trip(row: asyncpg.Record) -> TripState:
    index = row["crossing_stop_index"]
    return TripState(
        row["trip_id"],
        row["at"],
        row["progress_meters"],
        None if index is None else Crossing(index, row["crossing_at"]),
        row["published_at"],
    )


def _record(row: asyncpg.Record) -> PredictionRecord:
    return PredictionRecord(
        row["trip_id"],
        _HORIZONS[row["horizon"]],
        Arrival(row["stop_id"], row["earliest_at"], row["expected_at"], row["latest_at"]),
        row["baseline_at"],
    )
