from fastapi import FastAPI

from app.api.routes.cv import router as cv_router
from app.services.storage import ensure_bucket_exists

app = FastAPI(title="Resume Critique IT")
app.include_router(cv_router, prefix="/api")


@app.on_event("startup")
async def startup() -> None:
    await ensure_bucket_exists()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
