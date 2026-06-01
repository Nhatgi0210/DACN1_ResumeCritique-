import asyncio
import importlib
import os
import time
from io import BytesIO
from collections.abc import AsyncIterator, Iterator
from uuid import UUID, uuid4

import fitz
import pytest
from docx import Document
from fastapi.testclient import TestClient
from minio import Minio
from minio.error import S3Error
from sqlalchemy import select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool


TEST_DATABASE_URL = os.getenv(
    "TICKET04_TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/resume_critique_ticket04_test",
)

os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("MINIO_ENDPOINT", "localhost:9000")
os.environ.setdefault("MINIO_ACCESS_KEY", "minioadmin")
os.environ.setdefault("MINIO_SECRET_KEY", "minioadmin")
os.environ.setdefault("MINIO_BUCKET_NAME", "cv-uploads-ticket04-test")
os.environ.setdefault("MINIO_USE_SSL", "false")
os.environ.setdefault("GEMINI_API_KEY", "test-gemini-key")
os.environ.setdefault("JWT_SECRET_KEY", "x" * 32)

from app.db.base import Base  # noqa: E402
from app.db.models import CVUpload  # noqa: E402
from app.db.session import get_db_session  # noqa: E402
from app.main import app  # noqa: E402

importlib.import_module("app.db.models")

TEST_LOOP = asyncio.new_event_loop()
DOCX_CONTENT_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


def run_async(coro):
    return TEST_LOOP.run_until_complete(coro)


def _make_docx_bytes(lines: list[str]) -> bytes:
    document = Document()
    for line in lines:
        document.add_paragraph(line)
    output = BytesIO()
    document.save(output)
    return output.getvalue()


def _database_name(database_url: str) -> str:
    return database_url.rsplit("/", maxsplit=1)[-1].split("?", maxsplit=1)[0]


def _assert_test_database(database_url: str) -> None:
    database_name = _database_name(database_url)
    if "test" not in database_name:
        raise RuntimeError(
            "TICKET-04 API tests refuse to reset a database whose name "
            "does not contain 'test'"
        )


def _maintenance_database_url(database_url: str) -> str:
    return make_url(database_url).set(database="postgres").render_as_string(
        hide_password=False
    )


async def _ensure_test_database_exists() -> None:
    _assert_test_database(TEST_DATABASE_URL)
    database_name = _database_name(TEST_DATABASE_URL)
    engine = create_async_engine(
        _maintenance_database_url(TEST_DATABASE_URL),
        isolation_level="AUTOCOMMIT",
        poolclass=NullPool,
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


async def _reset_schema() -> None:
    await _ensure_test_database_exists()
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
            await connection.run_sync(Base.metadata.create_all)
    finally:
        await engine.dispose()


async def _insert_cv_upload(
    analysis_id,
    status: str = "pending",
    progress_json: dict[str, object] | None = None,
) -> None:
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    sessionmaker = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    try:
        async with sessionmaker() as session:
            session.add(
                CVUpload(
                    id=analysis_id,
                    file_name="resume.pdf",
                    file_url="cv/resume.pdf",
                    status=status,
                    progress_json=progress_json,
                )
            )
            await session.commit()
    finally:
        await engine.dispose()


async def _fetch_cv_upload(analysis_id):
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    sessionmaker = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    try:
        async with sessionmaker() as session:
            result = await session.execute(
                select(CVUpload).where(CVUpload.id == analysis_id)
            )
            return result.scalar_one()
    finally:
        await engine.dispose()


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    from app.api.routes import cv as cv_route

    run_async(_reset_schema())
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    sessionmaker = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    monkeypatch.setattr(cv_route, "AsyncSessionLocal", sessionmaker)

    async def override_db_session() -> AsyncIterator[AsyncSession]:
        async with sessionmaker() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_db_session
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        run_async(engine.dispose())


def test_upload_returns_processing_response_under_500ms(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.routes import cv as cv_route

    scheduled_tasks: list[tuple[object, tuple[object, ...], dict[str, object]]] = []

    async def fake_upload_file(
        file_bytes: bytes,
        filename: str,
        content_type: str,
    ) -> str:
        return f"cv/test_{filename}"

    def fake_add_task(self, func, *args, **kwargs) -> None:  # noqa: ANN001
        scheduled_tasks.append((func, args, kwargs))

    monkeypatch.setattr(cv_route.storage, "upload_file", fake_upload_file)
    monkeypatch.setattr(cv_route.BackgroundTasks, "add_task", fake_add_task)

    started_at = time.perf_counter()
    response = client.post(
        "/api/cv/upload",
        files={"file": ("resume.pdf", b"%PDF-1.4 test resume", "application/pdf")},
        data={"jd_text": "Backend developer role"},
    )
    elapsed_ms = (time.perf_counter() - started_at) * 1000

    assert response.status_code == 200, response.text
    assert elapsed_ms < 500
    payload = response.json()
    assert payload["status"] == "processing"
    assert isinstance(payload["analysis_id"], str)
    analysis_id = UUID(payload["analysis_id"])
    assert scheduled_tasks == [
        (
            cv_route.run_pipeline_v2,
            (analysis_id, b"%PDF-1.4 test resume", "application/pdf"),
            {},
        ),
    ]


def test_upload_openapi_accepts_optional_jd_text_form_field() -> None:
    schema = app.openapi()
    request_body_ref = schema["paths"]["/api/cv/upload"]["post"]["requestBody"][
        "content"
    ]["multipart/form-data"]["schema"]["$ref"]
    schema_name = request_body_ref.rsplit("/", maxsplit=1)[-1]
    properties = schema["components"]["schemas"][schema_name]["properties"]

    assert "file" in properties
    assert "jd_text" in properties


def test_cv_response_schemas_constrain_status_values() -> None:
    schema = app.openapi()

    upload_response_schema = schema["components"]["schemas"]["UploadResponse"]
    assert upload_response_schema["properties"]["status"] == {
        "const": "processing",
        "title": "Status",
        "type": "string",
    }

    status_response_schema = schema["components"]["schemas"]["StatusResponse"]
    assert status_response_schema["properties"]["status"] == {
        "enum": ["pending", "processing", "done", "error"],
        "title": "Status",
        "type": "string",
    }


def test_status_returns_current_step_and_step_label(
    client: TestClient,
) -> None:
    from app.api.routes.cv import update_progress

    analysis_id = uuid4()
    run_async(_insert_cv_upload(analysis_id))

    run_async(
        update_progress(
            analysis_id,
            2,
            "Đang tính điểm và trích xuất đặc trưng...",
        )
    )

    response = client.get(f"/api/cv/{analysis_id}/status")

    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "processing",
        "current_step": 2,
        "step_label": "Đang tính điểm và trích xuất đặc trưng...",
        "error_message": None,
    }


def test_status_returns_404_for_unknown_analysis_id(
    client: TestClient,
) -> None:
    response = client.get(f"/api/cv/{uuid4()}/status")

    assert response.status_code == 404


def test_result_returns_404_for_unknown_analysis_id(
    client: TestClient,
) -> None:
    response = client.get(f"/api/cv/{uuid4()}")

    assert response.status_code == 404


def test_upload_pipeline_parses_cv_and_result_endpoint_returns_cv_json(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.routes import cv as cv_route

    async def fake_upload_file(
        file_bytes: bytes,
        filename: str,
        content_type: str,
    ) -> str:
        return f"cv/test_{filename}"

    monkeypatch.setattr(cv_route.storage, "upload_file", fake_upload_file)

    cv_bytes = _make_docx_bytes(
        [
            "Nguyen Van A",
            "nguyen@example.com",
            "Summary",
            "Backend developer focused on APIs.",
            "Skills",
            "Python, FastAPI, PostgreSQL, Docker",
            "Experience",
            "Backend Developer",
            "Example Corp",
            "- Built FastAPI services with PostgreSQL.",
            "Projects",
            "Resume Analyzer",
            "A CV parser using Python and FastAPI.",
            "Education",
            "Example University",
        ]
    )

    response = client.post(
        "/api/cv/upload",
        files={"file": ("resume.docx", cv_bytes, DOCX_CONTENT_TYPE)},
    )

    assert response.status_code == 200, response.text
    analysis_id = response.json()["analysis_id"]

    status_response = client.get(f"/api/cv/{analysis_id}/status")
    assert status_response.status_code == 200, status_response.text
    assert status_response.json()["status"] == "done"

    cv_upload = run_async(_fetch_cv_upload(analysis_id))
    assert cv_upload.cv_json["contact"]["email"] == "nguyen@example.com"
    assert cv_upload.cv_json["projects"][0]["name"] == "Resume Analyzer"

    result_response = client.get(f"/api/cv/{analysis_id}")

    assert result_response.status_code == 200, result_response.text
    payload = result_response.json()
    assert payload["analysis_id"] == analysis_id
    assert payload["status"] == "done"
    assert payload["file_name"] == "resume.docx"
    assert "created_at" in payload
    assert payload["cv_json"]["contact"]["email"] == "nguyen@example.com"
    assert payload["cv_json"]["summary"] == "Backend developer focused on APIs."
    assert "Python" in payload["cv_json"]["skills"]["languages"]
    assert "FastAPI" in payload["cv_json"]["skills"]["frameworks"]
    assert payload["cv_json"]["experience"][0]["title"] == "Backend Developer"
    assert payload["cv_json"]["projects"][0]["name"] == "Resume Analyzer"


def test_upload_scan_cv_sets_status_error_with_clear_parse_message(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.routes import cv as cv_route

    async def fake_upload_file(
        file_bytes: bytes,
        filename: str,
        content_type: str,
    ) -> str:
        return f"cv/test_{filename}"

    monkeypatch.setattr(cv_route.storage, "upload_file", fake_upload_file)

    document = fitz.open()
    document.new_page()
    scan_pdf_bytes = document.tobytes()
    document.close()

    response = client.post(
        "/api/cv/upload",
        files={"file": ("scan.pdf", scan_pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 200, response.text
    analysis_id = response.json()["analysis_id"]

    status_response = client.get(f"/api/cv/{analysis_id}/status")

    assert status_response.status_code == 200, status_response.text
    assert status_response.json() == {
        "status": "error",
        "current_step": 1,
        "step_label": "Không thể xử lý CV.",
        "error_message": "Không thể trích xuất text từ CV scan",
    }


def test_upload_sends_file_to_storage_and_persists_object_name(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.routes import cv as cv_route

    calls: list[dict[str, object]] = []

    async def fake_upload_file(
        file_bytes: bytes,
        filename: str,
        content_type: str,
    ) -> str:
        calls.append(
            {
                "file_bytes": file_bytes,
                "filename": filename,
                "content_type": content_type,
            }
        )
        return "cv/test_resume.pdf"

    async def fake_run_pipeline_v2(*args) -> None:  # noqa: ANN002
        return None

    monkeypatch.setattr(cv_route.storage, "upload_file", fake_upload_file)
    monkeypatch.setattr(cv_route, "run_pipeline_v2", fake_run_pipeline_v2)

    response = client.post(
        "/api/cv/upload",
        files={"file": ("resume.pdf", b"%PDF-1.4 storage check", "application/pdf")},
    )

    assert response.status_code == 200, response.text
    assert calls == [
        {
            "file_bytes": b"%PDF-1.4 storage check",
            "filename": "resume.pdf",
            "content_type": "application/pdf",
        }
    ]
    cv_upload = run_async(_fetch_cv_upload(response.json()["analysis_id"]))
    assert cv_upload.file_url == "cv/test_resume.pdf"
    assert cv_upload.file_name == "resume.pdf"
    assert cv_upload.progress_json == {
        "current_step": 0,
        "step_label": "Đang chuẩn bị...",
        "error_message": None,
    }


def test_upload_stores_file_in_minio(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.routes import cv as cv_route
    from app.config import get_settings
    from app.services.storage import get_storage_service

    async def fake_run_pipeline_v2(*args) -> None:  # noqa: ANN002
        return None

    get_settings.cache_clear()
    get_storage_service.cache_clear()
    monkeypatch.setattr(cv_route, "run_pipeline_v2", fake_run_pipeline_v2)

    response = client.post(
        "/api/cv/upload",
        files={
            "file": (
                "minio-check.pdf",
                b"%PDF-1.4 file should be in minio",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 200, response.text
    cv_upload = run_async(_fetch_cv_upload(response.json()["analysis_id"]))
    assert cv_upload.file_url is not None

    settings = get_settings()
    minio_client = Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=settings.MINIO_USE_SSL,
    )
    try:
        stat = minio_client.stat_object(settings.MINIO_BUCKET_NAME, cv_upload.file_url)
        assert stat.object_name == cv_upload.file_url
        assert stat.size == len(b"%PDF-1.4 file should be in minio")
    finally:
        try:
            minio_client.remove_object(settings.MINIO_BUCKET_NAME, cv_upload.file_url)
        except S3Error as exc:
            if exc.code != "NoSuchKey":
                raise
        get_storage_service.cache_clear()
        get_settings.cache_clear()


def test_upload_rejects_invalid_file_format(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.routes import cv as cv_route

    storage_called = False

    async def fake_upload_file(
        file_bytes: bytes,
        filename: str,
        content_type: str,
    ) -> str:
        nonlocal storage_called
        storage_called = True
        return "cv/invalid.txt"

    monkeypatch.setattr(cv_route.storage, "upload_file", fake_upload_file)

    response = client.post(
        "/api/cv/upload",
        files={"file": ("notes.txt", b"not a resume", "text/plain")},
    )

    assert response.status_code == 400
    assert storage_called is False


def test_upload_rejects_file_over_size_limit(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.routes import cv as cv_route

    storage_called = False

    async def fake_upload_file(
        file_bytes: bytes,
        filename: str,
        content_type: str,
    ) -> str:
        nonlocal storage_called
        storage_called = True
        return "cv/too-large.pdf"

    monkeypatch.setattr(cv_route.storage, "upload_file", fake_upload_file)
    monkeypatch.setattr(cv_route.get_settings(), "MAX_UPLOAD_SIZE_MB", 1)

    response = client.post(
        "/api/cv/upload",
        files={
            "file": (
                "too-large.pdf",
                b"x" * (1024 * 1024 + 1),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 400
    assert storage_called is False


def test_pipeline_v2_transitions_status_to_error_on_failure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.api.routes import cv as cv_route

    async def failing_update_progress(
        analysis_id,  # noqa: ANN001
        step: int,
        label: str,
    ) -> None:
        raise RuntimeError("pipeline failed")

    analysis_id = uuid4()
    run_async(_insert_cv_upload(analysis_id))
    monkeypatch.setattr(cv_route, "update_progress", failing_update_progress)

    run_async(
        cv_route.run_pipeline_v2(
            analysis_id,
            b"%PDF-1.4 pipeline failure",
            "application/pdf",
        )
    )

    cv_upload = run_async(_fetch_cv_upload(analysis_id))
    assert cv_upload.status == "error"
    assert cv_upload.progress_json is not None
    assert cv_upload.progress_json["error_message"] == "pipeline failed"

    response = client.get(f"/api/cv/{analysis_id}/status")

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["status"] == "error"
    assert payload["error_message"]


def test_pipeline_v2_transitions_status_to_done_and_stub_keeps_legacy_signature(
    client: TestClient,
) -> None:
    from app.api.routes import cv as cv_route

    analysis_id = uuid4()
    run_async(_insert_cv_upload(analysis_id))

    cv_bytes = _make_docx_bytes(
        [
            "Ada Lovelace",
            "ada@example.com",
            "Skills",
            "Python, FastAPI",
        ]
    )
    run_async(cv_route.run_pipeline_v2(analysis_id, cv_bytes, DOCX_CONTENT_TYPE))

    cv_upload = run_async(_fetch_cv_upload(analysis_id))
    assert cv_upload.status == "done"
    assert cv_upload.cv_json["contact"]["email"] == "ada@example.com"
    assert cv_upload.progress_json is None

    response = client.get(f"/api/cv/{analysis_id}/status")

    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "done",
        "current_step": 4,
        "step_label": "Hoàn tất phân tích CV.",
        "error_message": None,
    }

    legacy_analysis_id = uuid4()
    run_async(_insert_cv_upload(legacy_analysis_id))

    run_async(cv_route.run_pipeline_stub(legacy_analysis_id))

    legacy_cv_upload = run_async(_fetch_cv_upload(legacy_analysis_id))
    assert legacy_cv_upload.status == "done"
    assert legacy_cv_upload.cv_json is None
    assert legacy_cv_upload.progress_json is None
