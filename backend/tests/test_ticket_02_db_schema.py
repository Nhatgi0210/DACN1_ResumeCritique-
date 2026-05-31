import asyncio
import os
import subprocess
import sys
import uuid

import pytest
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
    if "test" not in database_name:
        raise RuntimeError(
            "TICKET-02 migration tests refuse to reset a database whose name "
            "does not contain 'test'"
        )


def test_assert_test_database_rejects_non_test_database() -> None:
    with pytest.raises(RuntimeError, match="does not contain 'test'"):
        _assert_test_database(
            "postgresql+asyncpg://postgres:postgres@localhost:5432/resume_critique"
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


async def _fetch_all_dicts(query: str) -> list[dict[str, object]]:
    engine = create_async_engine(TEST_DATABASE_URL)
    try:
        async with engine.connect() as connection:
            result = await connection.execute(text(query))
            return [dict(row) for row in result.mappings().all()]
    finally:
        await engine.dispose()


async def _fetch_schema_state() -> dict[str, object]:
    table_rows = await _fetch_all_dicts(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
        ORDER BY table_name
        """
    )
    column_rows = await _fetch_all_dicts(
        """
        SELECT table_name, column_name, data_type, udt_name, is_nullable,
               column_default
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position
        """
    )
    index_rows = await _fetch_all_dicts(
        """
        SELECT indexname, tablename, indexdef
        FROM pg_indexes
        WHERE schemaname = 'public'
        ORDER BY indexname
        """
    )
    fk_rows = await _fetch_all_dicts(
        """
        SELECT tc.table_name, kcu.column_name, ccu.table_name AS foreign_table_name,
               ccu.column_name AS foreign_column_name, rc.delete_rule
        FROM information_schema.table_constraints AS tc
        JOIN information_schema.key_column_usage AS kcu
          ON tc.constraint_name = kcu.constraint_name
         AND tc.constraint_schema = kcu.constraint_schema
        JOIN information_schema.constraint_column_usage AS ccu
          ON ccu.constraint_name = tc.constraint_name
         AND ccu.constraint_schema = tc.constraint_schema
        JOIN information_schema.referential_constraints AS rc
          ON rc.constraint_name = tc.constraint_name
         AND rc.constraint_schema = tc.constraint_schema
        WHERE tc.constraint_type = 'FOREIGN KEY'
          AND tc.table_schema = 'public'
        ORDER BY tc.table_name, kcu.column_name
        """
    )
    return {
        "tables": {row["table_name"] for row in table_rows},
        "columns": {
            (row["table_name"], row["column_name"]): row for row in column_rows
        },
        "indexes": {row["indexname"]: row for row in index_rows},
        "foreign_keys": {
            (row["table_name"], row["column_name"]): row for row in fk_rows
        },
    }


async def _delete_cv_upload_parent_after_inserting_children() -> tuple[int, int]:
    cv_upload_id = str(uuid.uuid4())
    feedback_id = str(uuid.uuid4())
    rewrite_id = str(uuid.uuid4())
    params = {
        "cv_upload_id": cv_upload_id,
        "feedback_id": feedback_id,
        "rewrite_id": rewrite_id,
    }
    engine = create_async_engine(TEST_DATABASE_URL)
    try:
        async with engine.begin() as connection:
            await connection.execute(
                text(
                    """
                    INSERT INTO cv_uploads (
                        id, file_name, status, progress_json, cv_json, feature_vector
                    )
                    VALUES (
                        CAST(:cv_upload_id AS uuid),
                        'cascade.pdf',
                        'uploaded',
                        '{}'::jsonb,
                        '{}'::jsonb,
                        ARRAY[0.1, 0.2]::double precision[]
                    )
                    """
                ),
                params,
            )
            await connection.execute(
                text(
                    """
                    INSERT INTO feedback_results (
                        id, cv_upload_id, scores, ml_result, feedback
                    )
                    VALUES (
                        CAST(:feedback_id AS uuid),
                        CAST(:cv_upload_id AS uuid),
                        '{}'::jsonb,
                        '{}'::jsonb,
                        '{}'::jsonb
                    )
                    """
                ),
                params,
            )
            await connection.execute(
                text(
                    """
                    INSERT INTO rewrites (
                        id, cv_upload_id, section, original_text, rewritten_text
                    )
                    VALUES (
                        CAST(:rewrite_id AS uuid),
                        CAST(:cv_upload_id AS uuid),
                        'summary',
                        'old summary',
                        'new summary'
                    )
                    """
                ),
                params,
            )

            await connection.execute(
                text(
                    """
                    DELETE FROM cv_uploads
                    WHERE id = CAST(:cv_upload_id AS uuid)
                    """
                ),
                params,
            )
            feedback_count = await connection.scalar(
                text(
                    """
                    SELECT COUNT(*)
                    FROM feedback_results
                    WHERE cv_upload_id = CAST(:cv_upload_id AS uuid)
                    """
                ),
                params,
            )
            rewrite_count = await connection.scalar(
                text(
                    """
                    SELECT COUNT(*)
                    FROM rewrites
                    WHERE cv_upload_id = CAST(:cv_upload_id AS uuid)
                    """
                ),
                params,
            )
            return int(feedback_count), int(rewrite_count)
    finally:
        await engine.dispose()


def _upgrade_empty_database() -> None:
    asyncio.run(_reset_public_schema())
    result = _run_alembic("upgrade", "head")
    assert result.returncode == 0, result.stderr


def test_ticket_02_tables_columns_indexes_and_foreign_keys_exist() -> None:
    _upgrade_empty_database()

    state = asyncio.run(_fetch_schema_state())

    assert {
        "users",
        "cv_uploads",
        "feedback_results",
        "cluster_profiles",
        "rewrites",
    } <= state["tables"]

    columns = state["columns"]
    expected_columns = {
        ("users", "id"): ("uuid", "uuid", "NO"),
        ("users", "email"): ("character varying", "varchar", "NO"),
        ("users", "hashed_password"): ("character varying", "varchar", "NO"),
        ("users", "created_at"): ("timestamp with time zone", "timestamptz", "NO"),
        ("cv_uploads", "id"): ("uuid", "uuid", "NO"),
        ("cv_uploads", "user_id"): ("uuid", "uuid", "YES"),
        ("cv_uploads", "file_name"): ("character varying", "varchar", "NO"),
        ("cv_uploads", "file_url"): ("character varying", "varchar", "YES"),
        ("cv_uploads", "status"): ("character varying", "varchar", "NO"),
        ("cv_uploads", "progress_json"): ("jsonb", "jsonb", "YES"),
        ("cv_uploads", "cv_json"): ("jsonb", "jsonb", "YES"),
        ("cv_uploads", "feature_vector"): ("ARRAY", "_float8", "YES"),
        ("cv_uploads", "llm_model"): ("character varying", "varchar", "NO"),
        (
            "cv_uploads",
            "created_at",
        ): ("timestamp with time zone", "timestamptz", "NO"),
        ("feedback_results", "id"): ("uuid", "uuid", "NO"),
        ("feedback_results", "cv_upload_id"): ("uuid", "uuid", "NO"),
        ("feedback_results", "scores"): ("jsonb", "jsonb", "NO"),
        ("feedback_results", "ml_result"): ("jsonb", "jsonb", "NO"),
        ("feedback_results", "feedback"): ("jsonb", "jsonb", "NO"),
        ("feedback_results", "jd_match"): ("jsonb", "jsonb", "YES"),
        ("feedback_results", "token_count"): ("integer", "int4", "YES"),
        (
            "feedback_results",
            "created_at",
        ): ("timestamp with time zone", "timestamptz", "NO"),
        ("cluster_profiles", "cluster_id"): ("integer", "int4", "NO"),
        ("cluster_profiles", "cluster_name"): ("character varying", "varchar", "NO"),
        ("cluster_profiles", "cluster_description"): ("text", "text", "NO"),
        ("cluster_profiles", "top_skills"): ("jsonb", "jsonb", "NO"),
        ("rewrites", "id"): ("uuid", "uuid", "NO"),
        ("rewrites", "cv_upload_id"): ("uuid", "uuid", "NO"),
        ("rewrites", "section"): ("character varying", "varchar", "NO"),
        ("rewrites", "original_text"): ("text", "text", "NO"),
        ("rewrites", "rewritten_text"): ("text", "text", "NO"),
        ("rewrites", "created_at"): ("timestamp with time zone", "timestamptz", "NO"),
    }
    for key, (data_type, udt_name, is_nullable) in expected_columns.items():
        assert key in columns
        assert columns[key]["data_type"] == data_type
        assert columns[key]["udt_name"] == udt_name
        assert columns[key]["is_nullable"] == is_nullable

    assert columns[("cv_uploads", "llm_model")]["column_default"] in {
        "'gemini-2.0-flash'::character varying",
        "'gemini-2.0-flash'::varchar",
    }
    assert "now()" in str(columns[("cv_uploads", "created_at")]["column_default"])
    assert "now()" in str(
        columns[("feedback_results", "created_at")]["column_default"]
    )

    indexes = state["indexes"]
    assert "idx_cv_uploads_user_id" in indexes
    assert indexes["idx_cv_uploads_user_id"]["tablename"] == "cv_uploads"
    assert "user_id" in indexes["idx_cv_uploads_user_id"]["indexdef"]
    assert "idx_cv_uploads_created_at" in indexes
    assert indexes["idx_cv_uploads_created_at"]["tablename"] == "cv_uploads"
    assert "created_at DESC" in indexes["idx_cv_uploads_created_at"]["indexdef"]
    assert "idx_feedback_cv_id" in indexes
    assert indexes["idx_feedback_cv_id"]["tablename"] == "feedback_results"
    assert "cv_upload_id" in indexes["idx_feedback_cv_id"]["indexdef"]

    foreign_keys = state["foreign_keys"]
    assert foreign_keys[("cv_uploads", "user_id")]["foreign_table_name"] == "users"
    assert (
        foreign_keys[("feedback_results", "cv_upload_id")]["foreign_table_name"]
        == "cv_uploads"
    )
    assert foreign_keys[("feedback_results", "cv_upload_id")]["delete_rule"] == "CASCADE"
    assert foreign_keys[("rewrites", "cv_upload_id")]["foreign_table_name"] == "cv_uploads"
    assert foreign_keys[("rewrites", "cv_upload_id")]["delete_rule"] == "CASCADE"


def test_cv_upload_delete_cascades_to_feedback_results_and_rewrites() -> None:
    _upgrade_empty_database()

    feedback_count, rewrite_count = asyncio.run(
        _delete_cv_upload_parent_after_inserting_children()
    )

    assert feedback_count == 0
    assert rewrite_count == 0


def test_sqlalchemy_model_metadata_matches_ticket_02_tables() -> None:
    from app.db.base import Base

    import app.db.models  # noqa: F401

    assert {
        "users",
        "cv_uploads",
        "feedback_results",
        "cluster_profiles",
        "rewrites",
    } <= set(Base.metadata.tables)

    cv_uploads = Base.metadata.tables["cv_uploads"]
    assert cv_uploads.c.llm_model.default.arg == "gemini-2.0-flash"
    assert cv_uploads.c.feature_vector.type.item_type.python_type is float
    assert cv_uploads.c.progress_json.nullable is True

    feedback_results = Base.metadata.tables["feedback_results"]
    assert feedback_results.c.token_count.nullable is True
    assert any(index.name == "idx_feedback_cv_id" for index in feedback_results.indexes)

    for table in Base.metadata.tables.values():
        for column in table.columns:
            if column.name in {"created_at", "updated_at", "expires_at", "analyzed_at"}:
                assert column.type.timezone is True


def test_alembic_downgrade_minus_one_removes_ticket_02_schema() -> None:
    _upgrade_empty_database()

    result = _run_alembic("downgrade", "-1")

    assert result.returncode == 0, result.stderr
    state = asyncio.run(_fetch_schema_state())
    assert {
        "users",
        "cv_uploads",
        "feedback_results",
        "cluster_profiles",
        "rewrites",
    }.isdisjoint(state["tables"])
    assert {
        "idx_cv_uploads_user_id",
        "idx_cv_uploads_created_at",
        "idx_feedback_cv_id",
    }.isdisjoint(state["indexes"])
