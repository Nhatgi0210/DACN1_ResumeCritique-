import asyncio
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import CVUpload
from app.db.session import get_db_session
from app.services import storage


router = APIRouter(prefix="/cv", tags=["cv"])

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
ALLOWED_EXTENSIONS = {".pdf", ".docx"}


class UploadResponse(BaseModel):
    analysis_id: uuid.UUID
    status: str


def _validate_upload(filename: str, content_type: str | None, file_size: int) -> None:
    suffix = f".{filename.rsplit('.', maxsplit=1)[-1].lower()}" if "." in filename else ""
    if suffix not in ALLOWED_EXTENSIONS or content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are allowed")

    max_size_bytes = get_settings().MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file_size > max_size_bytes:
        raise HTTPException(status_code=400, detail="File exceeds upload size limit")


async def run_pipeline_stub(analysis_id: uuid.UUID) -> None:
    await asyncio.sleep(5)


@router.post("/upload", response_model=UploadResponse)
async def upload_cv(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db_session),
) -> UploadResponse:
    file_bytes = await file.read()
    _validate_upload(file.filename or "", file.content_type, len(file_bytes))

    file_url = await storage.upload_file(
        file_bytes,
        file.filename or "cv",
        file.content_type or "application/octet-stream",
    )
    analysis_id = uuid.uuid4()
    session.add(
        CVUpload(
            id=analysis_id,
            file_name=file.filename or "cv",
            file_url=file_url,
            status="pending",
        )
    )
    await session.commit()

    background_tasks.add_task(run_pipeline_stub, analysis_id)
    return UploadResponse(analysis_id=analysis_id, status="processing")
