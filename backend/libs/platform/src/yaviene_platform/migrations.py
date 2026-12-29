import re
from pathlib import Path
from typing import NamedTuple

import asyncpg
from asyncpg.pool import PoolConnectionProxy

_FILE_NAME = re.compile(r"^(\d+)_\w+\.sql$")


class MigrationError(Exception):
    pass


class Migration(NamedTuple):
    version: int
    path: Path


async def run_migrations(pool: asyncpg.Pool, directory: Path, schema: str) -> None:
    """Apply the pending `NNN_name.sql` files of a schema, all or none.

    An advisory lock makes replicas starting together take turns.
    """
    migrations = _discover(directory)
    quoted = '"' + schema.replace('"', '""') + '"'
    async with pool.acquire() as connection, connection.transaction():
        await connection.execute("SELECT pg_advisory_xact_lock(hashtext($1))", schema)
        await _ensure_schema(connection, schema, quoted)
        await connection.execute(f"SET LOCAL search_path TO {quoted}, public")
        await connection.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations "
            "(version integer PRIMARY KEY, name text NOT NULL)"
        )
        rows = await connection.fetch("SELECT version FROM schema_migrations")
        applied = {row["version"] for row in rows}
        for migration in (item for item in migrations if item.version not in applied):
            await connection.execute(migration.path.read_text(encoding="utf-8"))
            await connection.execute(
                "INSERT INTO schema_migrations VALUES ($1, $2)",
                migration.version,
                migration.path.name,
            )


async def _ensure_schema(connection: PoolConnectionProxy, schema: str, quoted: str) -> None:
    # CREATE SCHEMA IF NOT EXISTS demands CREATE on the database even when the schema exists,
    # which a per-service role does not have.
    if await connection.fetchval("SELECT 1 FROM pg_namespace WHERE nspname = $1", schema):
        return
    await connection.execute(f"CREATE SCHEMA {quoted}")


def _discover(directory: Path) -> list[Migration]:
    matches = [(path, _FILE_NAME.match(path.name)) for path in directory.glob("*.sql")]
    misnamed = [path.name for path, match in matches if match is None]
    if misnamed:
        raise MigrationError(f"migration files must be named NNN_name.sql: {misnamed}")
    migrations = sorted(Migration(int(match[1]), path) for path, match in matches if match)
    if len({migration.version for migration in migrations}) != len(migrations):
        raise MigrationError(f"repeated migration version in {directory}")
    return migrations
