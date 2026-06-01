from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.cv import router as cv_router
from app.config import get_settings
from app.ml.skill_taxonomy import get_skill_taxonomy
from app.services.storage import ensure_bucket_exists

app = FastAPI(title="Resume Critique IT")

settings = get_settings()
allowed_origins = [
    origin.strip()
    for origin in settings.BACKEND_CORS_ORIGINS.split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(cv_router, prefix="/api")


@app.on_event("startup")
async def startup() -> None:
    # TODO TICKET-xx: thêm recover_stuck_jobs() sau đây
    get_skill_taxonomy()
    # TODO TICKET-11: thêm get_model_registry() sau đây
    await ensure_bucket_exists()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
