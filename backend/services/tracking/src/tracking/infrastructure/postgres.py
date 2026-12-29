from collections.abc import Collection, Mapping
from pathlib import Path

import asyncpg
from yaviene_platform.migrations import run_migrations

from tracking.domain.values import Direction, LastPosition, Trip

SCHEMA = "tracking"
MIGRATIONS = Path(__file__).parent / "migrations"

_LOAD = """
SELECT vehicle_id, trip_id, line_id, direction, recorded_at, progress_meters
FROM tracking.last_positions WHERE vehicle_id = ANY($1::text[])
"""

# Rows are locked in vehicle order so that two writers cannot deadlock, and the condition
# keeps a worker that outlived its lease from moving a bus backwards.
_SAVE = """
INSERT INTO tracking.last_positions AS stored
SELECT * FROM unnest($1::text[], $2::uuid[], $3::text[], $4::text[],
                     $5::timestamptz[], $6::float8[]) AS incoming
ORDER BY 1
ON CONFLICT (vehicle_id) DO UPDATE SET
    trip_id = excluded.trip_id,
    line_id = excluded.line_id,
    direction = excluded.direction,
    recorded_at = excluded.recorded_at,
    progress_meters = excluded.progress_meters
WHERE excluded.recorded_at > stored.recorded_at
"""


async def migrate(pool: asyncpg.Pool) -> None:
    await run_migrations(pool, MIGRATIONS, SCHEMA)


class PostgresPositionStore:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def load(self, vehicle_ids: Collection[str]) -> Mapping[str, LastPosition]:
        rows = await self._pool.fetch(_LOAD, list(vehicle_ids))
        return {row["vehicle_id"]: _position(row) for row in rows}

    async def save(self, positions: Mapping[str, LastPosition]) -> None:
        if not positions:
            return
        rows = [
            (
                vehicle_id,
                last.trip.trip_id,
                last.trip.line_id,
                last.trip.direction.value,
                last.recorded_at,
                last.progress_meters,
            )
            for vehicle_id, last in positions.items()
        ]
        await self._pool.execute(_SAVE, *map(list, zip(*rows, strict=True)))


def _position(row: asyncpg.Record) -> LastPosition:
    trip = Trip(row["trip_id"], row["line_id"], Direction(row["direction"]))
    return LastPosition(trip, row["recorded_at"], row["progress_meters"])
