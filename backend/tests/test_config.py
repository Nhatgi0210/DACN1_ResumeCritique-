from app.config import Settings


def test_settings_loads_prd_environment_variables() -> None:
    settings = Settings(
        DATABASE_URL="postgresql+asyncpg://postgres:postgres@db:5432/resume_critique",
        MINIO_ENDPOINT="minio:9000",
        MINIO_ACCESS_KEY="minioadmin",
        MINIO_SECRET_KEY="minioadmin",
        MINIO_BUCKET_NAME="cv-uploads",
        MINIO_USE_SSL=False,
        GEMINI_API_KEY="test-gemini-key",
        GEMINI_MODEL="gemini-2.0-flash",
        JWT_SECRET_KEY="x" * 32,
        JWT_ALGORITHM="HS256",
        ACCESS_TOKEN_EXPIRE_MINUTES=30,
        REFRESH_TOKEN_EXPIRE_DAYS=7,
        GITHUB_TOKEN="",
        BACKEND_CORS_ORIGINS="http://localhost:3000,http://localhost:5173",
        MAX_UPLOAD_SIZE_MB=5,
        CLEANUP_HOUR=3,
        STUCK_JOB_TIMEOUT_MINUTES=5,
    )

    assert "@db:" in str(settings.DATABASE_URL)
    assert settings.MINIO_ENDPOINT == "minio:9000"
    assert settings.GEMINI_MODEL == "gemini-2.0-flash"
    assert settings.JWT_ALGORITHM == "HS256"
