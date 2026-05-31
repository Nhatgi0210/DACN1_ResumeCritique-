import asyncio
import uuid
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import CVUpload
from app.db.session import AsyncSessionLocal, get_db_session
from app.services import storage


router = APIRouter(prefix="/cv", tags=["cv"])

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
ALLOWED_EXTENSIONS = {".pdf", ".docx"}


class UploadResponse(BaseModel):
    analysis_id: uuid.UUID
    status: Literal["processing"]


class StatusResponse(BaseModel):
    status: Literal["pending", "processing", "done", "error"]
    current_step: int
    step_label: str
    error_message: str | None = None


def _validate_upload(filename: str, content_type: str | None, file_size: int) -> None:
    suffix = f".{filename.rsplit('.', maxsplit=1)[-1].lower()}" if "." in filename else ""
    if suffix not in ALLOWED_EXTENSIONS or content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are allowed")

    max_size_bytes = get_settings().MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file_size > max_size_bytes:
        raise HTTPException(status_code=400, detail="File exceeds upload size limit")


async def run_pipeline_stub(analysis_id: uuid.UUID) -> None:
    try:
        await update_progress(analysis_id, 1, "Đang trích xuất text từ CV...")
        await asyncio.sleep(5)
        async with AsyncSessionLocal() as session:
            cv_upload = await session.get(CVUpload, analysis_id)
            if cv_upload is None:
                return
            cv_upload.status = "done"
            cv_upload.progress_json = None
            await session.commit()
    except Exception as exc:
        async with AsyncSessionLocal() as session:
            cv_upload = await session.get(CVUpload, analysis_id)
            if cv_upload is None:
                return
            cv_upload.status = "error"
            cv_upload.progress_json = {
                "current_step": 1,
                "step_label": "Không thể xử lý CV.",
                "error_message": str(exc),
            }
            await session.commit()


async def update_progress(analysis_id: uuid.UUID, step: int, label: str) -> None:
    async with AsyncSessionLocal() as session:
        cv_upload = await session.get(CVUpload, analysis_id)
        if cv_upload is None:
            return
        cv_upload.status = "processing"
        cv_upload.progress_json = {
            "current_step": step,
            "step_label": label,
            "error_message": None,
        }
        await session.commit()


@router.post("/upload", response_model=UploadResponse)
async def upload_cv(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    jd_text: str | None = Form(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> UploadResponse:
    _ = jd_text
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
            progress_json={
                "current_step": 0,
                "step_label": "Đang chuẩn bị...",
                "error_message": None,
            },
        )
    )
    await session.commit()

    background_tasks.add_task(run_pipeline_stub, analysis_id)
    return UploadResponse(analysis_id=analysis_id, status="processing")


@router.get("/{analysis_id}/status", response_model=StatusResponse)
async def get_status(
    analysis_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
) -> StatusResponse:
    result = await session.execute(select(CVUpload).where(CVUpload.id == analysis_id))
    cv_upload = result.scalar_one_or_none()
    if cv_upload is None:
        raise HTTPException(status_code=404, detail="Analysis not found")

    progress = cv_upload.progress_json or {}
    return StatusResponse(
        status=cv_upload.status,
        current_step=int(progress.get("current_step", 4 if cv_upload.status == "done" else 1)),
        step_label=str(progress.get("step_label", "Hoàn tất phân tích CV." if cv_upload.status == "done" else "")),
        error_message=progress.get("error_message"),
    )
