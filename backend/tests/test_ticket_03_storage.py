import asyncio
import os

import httpx
import pytest
from minio import Minio
from minio.error import S3Error

from app.services.storage import StorageService


TEST_MINIO_ENDPOINT = os.getenv("TICKET03_TEST_MINIO_ENDPOINT", "localhost:9000")
TEST_MINIO_ACCESS_KEY = os.getenv("TICKET03_TEST_MINIO_ACCESS_KEY", "minioadmin")
TEST_MINIO_SECRET_KEY = os.getenv("TICKET03_TEST_MINIO_SECRET_KEY", "minioadmin")
TEST_MINIO_BUCKET = os.getenv("TICKET03_TEST_MINIO_BUCKET", "cv-uploads-ticket03-test")


@pytest.fixture
def minio_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/resume_critique")
    monkeypatch.setenv("MINIO_ENDPOINT", TEST_MINIO_ENDPOINT)
    monkeypatch.setenv("MINIO_ACCESS_KEY", TEST_MINIO_ACCESS_KEY)
    monkeypatch.setenv("MINIO_SECRET_KEY", TEST_MINIO_SECRET_KEY)
    monkeypatch.setenv("MINIO_BUCKET_NAME", TEST_MINIO_BUCKET)
    monkeypatch.setenv("MINIO_USE_SSL", "false")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setenv("JWT_SECRET_KEY", "x" * 32)

    from app.config import get_settings
    from app.services.storage import get_storage_service

    get_settings.cache_clear()
    get_storage_service.cache_clear()
    yield
    get_storage_service.cache_clear()
    get_settings.cache_clear()


@pytest.fixture
def minio_client(minio_env: None) -> Minio:
    return Minio(
        TEST_MINIO_ENDPOINT,
        access_key=TEST_MINIO_ACCESS_KEY,
        secret_key=TEST_MINIO_SECRET_KEY,
        secure=False,
    )


@pytest.fixture
def created_objects(minio_client: Minio) -> list[str]:
    object_names: list[str] = []
    yield object_names
    for object_name in object_names:
        try:
            minio_client.remove_object(TEST_MINIO_BUCKET, object_name)
        except S3Error as exc:
            if exc.code != "NoSuchKey":
                raise


def test_upload_file_stores_object_in_minio(
    minio_client: Minio,
    created_objects: list[str],
) -> None:
    from app.services.storage import ensure_bucket_exists, upload_file

    asyncio.run(ensure_bucket_exists())

    object_name = asyncio.run(
        upload_file(
            b"ticket-03 resume bytes",
            "Nguyen Van A Resume.pdf",
            "application/pdf",
        )
    )
    created_objects.append(object_name)

    stat = minio_client.stat_object(TEST_MINIO_BUCKET, object_name)
    assert stat.object_name == object_name
    assert stat.size == len(b"ticket-03 resume bytes")


def test_ensure_bucket_exists_does_not_raise_when_minio_is_unavailable(caplog: pytest.LogCaptureFixture) -> None:
    class UnavailableMinio:
        def bucket_exists(self, bucket_name: str) -> bool:
            raise OSError("connection refused")

    service = StorageService(client=UnavailableMinio(), bucket_name="cv-uploads")

    asyncio.run(service.ensure_bucket_exists())

    assert "Could not ensure MinIO bucket exists" in caplog.text


def test_get_file_url_returns_downloadable_presigned_url(
    created_objects: list[str],
) -> None:
    from app.services.storage import get_file_url, upload_file

    file_bytes = b"downloadable resume bytes"
    object_name = asyncio.run(
        upload_file(file_bytes, "download-me.pdf", "application/pdf")
    )
    created_objects.append(object_name)

    file_url = asyncio.run(get_file_url(object_name))

    assert "X-Amz-Expires=3600" in file_url
    response = httpx.get(file_url)
    assert response.status_code == 200
    assert response.content == file_bytes


def test_delete_file_removes_object_from_minio(
    minio_client: Minio,
    created_objects: list[str],
) -> None:
    from app.services.storage import delete_file, upload_file

    object_name = asyncio.run(
        upload_file(b"delete me", "delete-me.pdf", "application/pdf")
    )
    created_objects.append(object_name)

    asyncio.run(delete_file(object_name))

    with pytest.raises(S3Error) as exc_info:
        minio_client.stat_object(TEST_MINIO_BUCKET, object_name)
    assert exc_info.value.code == "NoSuchKey"


def test_delete_file_missing_object_does_not_raise(minio_env: None) -> None:
    from app.services.storage import delete_file, ensure_bucket_exists

    asyncio.run(ensure_bucket_exists())
    asyncio.run(delete_file("cv/non-existent-key"))


def test_ensure_bucket_exists_is_idempotent(minio_client: Minio) -> None:
    from app.services.storage import ensure_bucket_exists

    asyncio.run(ensure_bucket_exists())
    asyncio.run(ensure_bucket_exists())

    assert minio_client.bucket_exists(TEST_MINIO_BUCKET)


def test_startup_invokes_storage_bucket_setup(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.main as main

    called = False

    async def fake_ensure_bucket_exists() -> None:
        nonlocal called
        called = True

    monkeypatch.setattr(main, "ensure_bucket_exists", fake_ensure_bucket_exists)

    asyncio.run(main.startup())

    assert called is True
