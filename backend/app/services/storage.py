import asyncio
import io
import logging
import re
import uuid
from dataclasses import dataclass
from datetime import timedelta
from functools import lru_cache

from minio import Minio

from app.config import get_settings


logger = logging.getLogger(__name__)
_SAFE_FILENAME_PATTERN = re.compile(r"[^A-Za-z0-9._-]+")


def _safe_filename(filename: str) -> str:
    cleaned = _SAFE_FILENAME_PATTERN.sub("_", filename.strip()).strip("._")
    return cleaned or "cv"


def _object_name(filename: str) -> str:
    return f"cv/{uuid.uuid4().hex}_{_safe_filename(filename)}"


@dataclass(frozen=True)
class StorageService:
    client: Minio
    bucket_name: str

    async def ensure_bucket_exists(self) -> None:
        try:
            exists = await asyncio.to_thread(self.client.bucket_exists, self.bucket_name)
            if not exists:
                await asyncio.to_thread(self.client.make_bucket, self.bucket_name)
        except Exception:
            logger.warning(
                "Could not ensure MinIO bucket exists: %s",
                self.bucket_name,
                exc_info=True,
            )

    async def upload_file(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: str,
    ) -> str:
        await self.ensure_bucket_exists()
        object_name = _object_name(filename)
        data = io.BytesIO(file_bytes)
        await asyncio.to_thread(
            self.client.put_object,
            self.bucket_name,
            object_name,
            data,
            len(file_bytes),
            content_type=content_type,
        )
        return object_name

    async def get_file_url(self, object_name: str) -> str:
        return await asyncio.to_thread(
            self.client.presigned_get_object,
            self.bucket_name,
            object_name,
            expires=timedelta(hours=1),
        )

    async def delete_file(self, object_name: str) -> None:
        await asyncio.to_thread(
            self.client.remove_object,
            self.bucket_name,
            object_name,
        )


@lru_cache(maxsize=1)
def get_storage_service() -> StorageService:
    settings = get_settings()
    client = Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=settings.MINIO_USE_SSL,
    )
    return StorageService(client=client, bucket_name=settings.MINIO_BUCKET_NAME)


async def ensure_bucket_exists() -> None:
    await get_storage_service().ensure_bucket_exists()


async def upload_file(file_bytes: bytes, filename: str, content_type: str) -> str:
    return await get_storage_service().upload_file(file_bytes, filename, content_type)


async def get_file_url(object_name: str) -> str:
    return await get_storage_service().get_file_url(object_name)


async def delete_file(object_name: str) -> None:
    await get_storage_service().delete_file(object_name)
