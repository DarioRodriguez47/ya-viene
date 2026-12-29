import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

import asyncpg
import pytest
from yaviene_platform.migrations import MigrationError, run_migrations

pytestmark = pytest.mark.integration


@pytest.fixture
async def pool(postgres_dsn: str) -> AsyncIterator[asyncpg.Pool]:
    async with asyncpg.create_pool(postgres_dsn) as pool:
        yield pool


def write(directory: Path, name: str, sql: str) -> None:
    (directory / name).write_text(sql, encoding="utf-8")


async def test_applies_each_file_once_in_numeric_order(pool: asyncpg.Pool, tmp_path: Path) -> None:
    write(tmp_path, "2_create.sql", "CREATE TABLE stop (id int);")
    write(tmp_path, "10_insert.sql", "INSERT INTO stop VALUES (1);")

    await asyncio.gather(*(run_migrations(pool, tmp_path, "once") for _ in range(4)))
    await run_migrations(pool, tmp_path, "once")

    assert await pool.fetchval("SELECT count(*) FROM once.stop") == 1


async def test_a_failing_file_leaves_nothing_behind(pool: asyncpg.Pool, tmp_path: Path) -> None:
    write(tmp_path, "001_create.sql", "CREATE TABLE stop (id int);")
    write(tmp_path, "002_broken.sql", "NOT SQL;")

    with pytest.raises(asyncpg.PostgresSyntaxError):
        await run_migrations(pool, tmp_path, "atomic")

    assert await pool.fetchval("SELECT to_regnamespace('atomic')") is None


async def test_works_without_the_right_to_create_schemas(
    pool: asyncpg.Pool, postgres_dsn: str, tmp_path: Path
) -> None:
    write(tmp_path, "001_create.sql", "CREATE TABLE stop (id int);")
    await pool.execute("CREATE ROLE narrow LOGIN PASSWORD 'narrow'")
    await pool.execute("CREATE SCHEMA owned AUTHORIZATION narrow")

    async with asyncpg.create_pool(postgres_dsn, user="narrow", password="narrow") as narrow:
        await run_migrations(narrow, tmp_path, "owned")

    assert await pool.fetchval("SELECT to_regclass('owned.stop')") is not None


@pytest.mark.parametrize("names", [["create.sql"], ["001_a.sql", "1_b.sql"]])
async def test_rejects_ambiguous_files(
    pool: asyncpg.Pool, tmp_path: Path, names: list[str]
) -> None:
    for name in names:
        write(tmp_path, name, "SELECT 1;")

    with pytest.raises(MigrationError):
        await run_migrations(pool, tmp_path, "ambiguous")
