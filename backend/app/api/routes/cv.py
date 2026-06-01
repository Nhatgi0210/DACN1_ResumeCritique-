import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import CVUpload
from app.db.session import AsyncSessionLocal, get_db_session
from app.ml.cv_parser import ParseError, parse_cv_to_json
from app.services import storage


router = APIRouter(prefix="/cv", tags=["cv"])

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
ALLOWED_EXTENSIONS = {".pdf", ".docx"}

PARSE_STEP = 1
PARSE_STEP_LABEL = "\u0110ang tr\u00edch xu\u1ea5t text t\u1eeb CV..."
INITIAL_STEP_LABEL = "\u0110ang chu\u1ea9n b\u1ecb..."
DONE_STEP_LABEL = "Ho\u00e0n t\u1ea5t ph\u00e2n t\u00edch CV."
PIPELINE_ERROR_LABEL = "Kh\u00f4ng th\u1ec3 x\u1eed l\u00fd CV."


class UploadResponse(BaseModel):
    analysis_id: uuid.UUID
    status: Literal["processing"]


class StatusResponse(BaseModel):
    status: Literal["pending", "processing", "done", "error"]
    current_step: int
    step_label: str
    error_message: str | None = None


class ParseResultResponse(BaseModel):
    analysis_id: uuid.UUID
    status: Literal["pending", "processing", "done", "error"]
    created_at: datetime
    file_name: str
    cv_json: dict[str, object] | None


def _validate_upload(filename: str, content_type: str | None, file_size: int) -> None:
    suffix = f".{filename.rsplit('.', maxsplit=1)[-1].lower()}" if "." in filename else ""
    if suffix not in ALLOWED_EXTENSIONS or content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are allowed")

    max_size_bytes = get_settings().MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file_size > max_size_bytes:
        raise HTTPException(status_code=400, detail="File exceeds upload size limit")


async def run_pipeline_stub(analysis_id: uuid.UUID) -> None:
    try:
        await update_progress(analysis_id, PARSE_STEP, PARSE_STEP_LABEL)
        async with AsyncSessionLocal() as session:
            cv_upload = await session.get(CVUpload, analysis_id)
            if cv_upload is None:
                return
            cv_upload.status = "done"
            cv_upload.progress_json = None
            await session.commit()
    except Exception as exc:
        await mark_pipeline_error(analysis_id, str(exc))


async def run_pipeline_v2(
    analysis_id: uuid.UUID,
    file_bytes: bytes,
    content_type: str,
) -> None:
    try:
        await update_progress(analysis_id, PARSE_STEP, PARSE_STEP_LABEL)
        cv_json = parse_cv_to_json(file_bytes, content_type)
        async with AsyncSessionLocal() as session:
            cv_upload = await session.get(CVUpload, analysis_id)
            if cv_upload is None:
                return
            cv_upload.status = "done"
            cv_upload.cv_json = cv_json
            cv_upload.progress_json = None
            await session.commit()
    except ParseError as exc:
        await mark_pipeline_error(analysis_id, str(exc))
    except Exception as exc:
        await mark_pipeline_error(analysis_id, str(exc))


async def mark_pipeline_error(analysis_id: uuid.UUID, error_message: str) -> None:
    async with AsyncSessionLocal() as session:
        cv_upload = await session.get(CVUpload, analysis_id)
        if cv_upload is None:
            return
        cv_upload.status = "error"
        cv_upload.progress_json = {
            "current_step": PARSE_STEP,
            "step_label": PIPELINE_ERROR_LABEL,
            "error_message": error_message,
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
    content_type = file.content_type or "application/octet-stream"
    _validate_upload(file.filename or "", content_type, len(file_bytes))

    file_url = await storage.upload_file(
        file_bytes,
        file.filename or "cv",
        content_type,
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
                "step_label": INITIAL_STEP_LABEL,
                "error_message": None,
            },
        )
    )
    await session.commit()

    background_tasks.add_task(run_pipeline_v2, analysis_id, file_bytes, content_type)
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
        current_step=int(
            progress.get("current_step", 4 if cv_upload.status == "done" else 1)
        ),
        step_label=str(
            progress.get(
                "step_label",
                DONE_STEP_LABEL if cv_upload.status == "done" else "",
            )
        ),
        error_message=progress.get("error_message"),
    )


@router.get("/{analysis_id}", response_model=ParseResultResponse)
async def get_result(
    analysis_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
) -> ParseResultResponse:
    result = await session.execute(select(CVUpload).where(CVUpload.id == analysis_id))
    cv_upload = result.scalar_one_or_none()
    if cv_upload is None:
        raise HTTPException(status_code=404, detail="Analysis not found")

    return ParseResultResponse(
        analysis_id=cv_upload.id,
        status=cv_upload.status,
        created_at=cv_upload.created_at,
        file_name=cv_upload.file_name,
        cv_json=cv_upload.cv_json,
    )
