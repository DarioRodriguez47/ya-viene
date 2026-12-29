import json
from collections.abc import Sequence
from itertools import groupby
from pathlib import Path

import asyncpg
from asyncpg.pool import PoolConnectionProxy
from yaviene_platform.contracts import Direction
from yaviene_platform.migrations import run_migrations
from yaviene_platform.network import Line, LineDirection, Stop

from network.domain.model import LineSummary, NearbyStop

SCHEMA = "network"
MIGRATIONS = Path(__file__).parent / "migrations"

_SUMMARY_COLUMNS = "id, code, name, system, south_terminal, north_terminal"
_STOP_COLUMNS = (
    "id, line_id, direction, name, progress_meters, "
    "ST_Y(location::geometry) AS latitude, ST_X(location::geometry) AS longitude"
)


async def migrate(pool: asyncpg.Pool) -> None:
    await run_migrations(pool, MIGRATIONS, SCHEMA)


class PostgresNetworkRepository:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def replace(self, lines: Sequence[Line]) -> None:
        """Make the stored network equal to `lines`; safe to repeat and to run concurrently."""
        async with self._pool.acquire() as connection, connection.transaction():
            await connection.execute("SELECT pg_advisory_xact_lock(hashtext('network.import'))")
            await connection.execute("DELETE FROM network.lines")
            for position, line in enumerate(lines):
                await _insert_line(connection, position, line)

    async def list_lines(self) -> Sequence[LineSummary]:
        rows = await self._pool.fetch(
            f"SELECT {_SUMMARY_COLUMNS} FROM network.lines ORDER BY position"
        )
        return [LineSummary(**row) for row in rows]

    async def find_line(self, line_id: str) -> Line | None:
        # One snapshot, so an import running meanwhile cannot yield half a line.
        async with (
            self._pool.acquire() as connection,
            connection.transaction(isolation="repeatable_read", readonly=True),
        ):
            return await _read_line(connection, line_id)

    async def nearby_stops(
        self, latitude: float, longitude: float, radius_meters: int, limit: int
    ) -> Sequence[NearbyStop]:
        rows = await self._pool.fetch(
            f"SELECT {_STOP_COLUMNS}, ST_Distance(location, origin) AS distance "
            "FROM network.stops, "
            "(SELECT ST_SetSRID(ST_MakePoint($1, $2), 4326)::geography AS origin) AS here "
            "WHERE ST_DWithin(location, origin, $3) ORDER BY distance, id LIMIT $4",
            longitude,
            latitude,
            radius_meters,
            limit,
        )
        return [
            NearbyStop(
                stop=_stop(row),
                line_id=row["line_id"],
                direction=Direction(row["direction"]),
                distance_meters=round(row["distance"], 1),
            )
            for row in rows
        ]


async def _insert_line(connection: PoolConnectionProxy, position: int, line: Line) -> None:
    await connection.execute(
        f"INSERT INTO network.lines (position, {_SUMMARY_COLUMNS}) "
        "VALUES ($1, $2, $3, $4, $5, $6, $7)",
        position,
        line.id,
        line.code,
        line.name,
        line.system,
        line.south_terminal,
        line.north_terminal,
    )
    for direction in line.directions:
        await _insert_direction(connection, line.id, direction)


async def _insert_direction(
    connection: PoolConnectionProxy, line_id: str, direction: LineDirection
) -> None:
    await connection.execute(
        "INSERT INTO network.directions VALUES ($1, $2, $3, ST_GeomFromGeoJSON($4)::geography)",
        line_id,
        direction.direction.value,
        direction.length_meters,
        json.dumps({"type": "LineString", "coordinates": direction.path}),
    )
    await connection.executemany(
        "INSERT INTO network.stops VALUES "
        "($1, $2, $3, $4, $5, ST_SetSRID(ST_MakePoint($6, $7), 4326)::geography)",
        [
            (
                stop.id,
                line_id,
                direction.direction.value,
                stop.name,
                stop.progress_meters,
                stop.longitude,
                stop.latitude,
            )
            for stop in direction.stops
        ],
    )


async def _read_line(connection: PoolConnectionProxy, line_id: str) -> Line | None:
    summary = await connection.fetchrow(
        f"SELECT {_SUMMARY_COLUMNS} FROM network.lines WHERE id = $1", line_id
    )
    if summary is None:
        return None
    directions = await connection.fetch(
        "SELECT direction, length_meters, ST_AsGeoJSON(path, 9) AS path "
        "FROM network.directions WHERE line_id = $1 ORDER BY direction",
        line_id,
    )
    stop_rows = await connection.fetch(
        f"SELECT {_STOP_COLUMNS} FROM network.stops WHERE line_id = $1 "
        "ORDER BY direction, progress_meters",
        line_id,
    )
    stops = {
        direction: tuple(map(_stop, rows))
        for direction, rows in groupby(stop_rows, key=lambda row: row["direction"])
    }
    return Line(
        **summary,
        directions=tuple(
            LineDirection(
                direction=Direction(row["direction"]),
                length_meters=row["length_meters"],
                path=tuple((lon, lat) for lon, lat in json.loads(row["path"])["coordinates"]),
                stops=stops[row["direction"]],
            )
            for row in directions
        ),
    )


def _stop(row: asyncpg.Record) -> Stop:
    return Stop(
        id=row["id"],
        name=row["name"],
        latitude=row["latitude"],
        longitude=row["longitude"],
        progress_meters=row["progress_meters"],
    )
