from fastapi import FastAPI

from app.services.storage import ensure_bucket_exists

app = FastAPI(title="Resume Critique IT")


@app.on_event("startup")
async def startup() -> None:
    await ensure_bucket_exists()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
