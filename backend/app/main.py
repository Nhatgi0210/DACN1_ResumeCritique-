from fastapi import FastAPI

app = FastAPI(title="Resume Critique IT")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
