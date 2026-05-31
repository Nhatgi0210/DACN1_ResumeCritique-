import asyncio
import os
import subprocess
import sys

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine


TEST_DATABASE_URL = os.getenv(
    "TICKET02_TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/resume_critique_ticket02_test",
)


def _database_name(database_url: str) -> str:
    return database_url.rsplit("/", maxsplit=1)[-1].split("?", maxsplit=1)[0]


def _assert_test_database(database_url: str) -> None:
    database_name = _database_name(database_url)
    assert "test" in database_name, (
        "TICKET-02 migration tests refuse to reset a database whose name "
        "does not contain 'test'"
    )


def _maintenance_database_url(database_url: str) -> str:
    return make_url(database_url).set(database="postgres").render_as_string(
        hide_password=False
    )


def _run_alembic(*args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["DATABASE_URL"] = TEST_DATABASE_URL
    env.setdefault("MINIO_ENDPOINT", "localhost:9000")
    env.setdefault("MINIO_ACCESS_KEY", "minioadmin")
    env.setdefault("MINIO_SECRET_KEY", "minioadmin")
    env.setdefault("MINIO_BUCKET_NAME", "cv-uploads")
    env.setdefault("GEMINI_API_KEY", "test-gemini-key")
    env.setdefault("JWT_SECRET_KEY", "x" * 32)
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd="backend",
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )


async def _ensure_test_database_exists() -> None:
    _assert_test_database(TEST_DATABASE_URL)
    database_name = _database_name(TEST_DATABASE_URL)
    engine = create_async_engine(
        _maintenance_database_url(TEST_DATABASE_URL),
        isolation_level="AUTOCOMMIT",
    )
    try:
        async with engine.begin() as connection:
            exists = await connection.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :database_name"),
                {"database_name": database_name},
            )
            if exists is None:
                await connection.exec_driver_sql(f'CREATE DATABASE "{database_name}"')
    finally:
        await engine.dispose()


async def _reset_public_schema() -> None:
    await _ensure_test_database_exists()
    engine = create_async_engine(TEST_DATABASE_URL)
    try:
        async with engine.begin() as connection:
            await connection.exec_driver_sql('DROP SCHEMA IF EXISTS public CASCADE')
            await connection.exec_driver_sql('CREATE SCHEMA public')
    finally:
        await engine.dispose()


def test_alembic_upgrade_head_succeeds_from_empty_database() -> None:
    asyncio.run(_reset_public_schema())

    result = _run_alembic("upgrade", "head")

    assert result.returncode == 0, result.stderr
