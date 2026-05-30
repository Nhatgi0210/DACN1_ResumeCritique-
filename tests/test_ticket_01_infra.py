from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def load_compose() -> dict:
    compose_path = ROOT / "docker-compose.yml"
    assert compose_path.exists(), "docker-compose.yml must exist at repo root"
    with compose_path.open(encoding="utf-8") as compose_file:
        return yaml.safe_load(compose_file)


def test_compose_defines_required_services_only() -> None:
    compose = load_compose()

    assert set(compose["services"]) == {"frontend", "backend", "db", "minio"}


def test_db_uses_postgres_15_with_healthcheck_and_named_volume() -> None:
    compose = load_compose()
    db = compose["services"]["db"]

    assert str(db["image"]).startswith("postgres:15")
    assert "healthcheck" in db
    assert any(str(volume).startswith("postgres_data:") for volume in db["volumes"])
    assert "postgres_data" in compose["volumes"]


def test_minio_exposes_api_console_and_has_healthcheck() -> None:
    compose = load_compose()
    minio = compose["services"]["minio"]
    ports = {str(port) for port in minio["ports"]}

    assert "9000:9000" in ports
    assert "9001:9001" in ports
    assert "healthcheck" in minio


def test_backend_waits_for_db_and_minio_health() -> None:
    compose = load_compose()
    depends_on = compose["services"]["backend"]["depends_on"]

    assert depends_on["db"]["condition"] == "service_healthy"
    assert depends_on["minio"]["condition"] == "service_healthy"


def test_backend_and_frontend_use_volume_mounts_for_hot_reload() -> None:
    compose = load_compose()
    backend = compose["services"]["backend"]
    frontend = compose["services"]["frontend"]

    assert "./backend:/app" in backend["volumes"]
    assert "--reload" in backend["command"]
    assert "./frontend:/app" in frontend["volumes"]
    assert "--host 0.0.0.0" in frontend["command"]
    assert frontend["environment"]["CHOKIDAR_USEPOLLING"] == "true"


def test_env_example_contains_all_prd_section_6_variables() -> None:
    env_path = ROOT / ".env.example"
    assert env_path.exists(), ".env.example must exist"
    env_text = env_path.read_text(encoding="utf-8")

    expected_keys = {
        "DATABASE_URL",
        "MINIO_ENDPOINT",
        "MINIO_ACCESS_KEY",
        "MINIO_SECRET_KEY",
        "MINIO_BUCKET_NAME",
        "MINIO_USE_SSL",
        "GEMINI_API_KEY",
        "GEMINI_MODEL",
        "JWT_SECRET_KEY",
        "JWT_ALGORITHM",
        "ACCESS_TOKEN_EXPIRE_MINUTES",
        "REFRESH_TOKEN_EXPIRE_DAYS",
        "GITHUB_TOKEN",
        "BACKEND_CORS_ORIGINS",
        "MAX_UPLOAD_SIZE_MB",
        "CLEANUP_HOUR",
        "STUCK_JOB_TIMEOUT_MINUTES",
    }

    defined_keys = {
        line.split("=", maxsplit=1)[0].strip()
        for line in env_text.splitlines()
        if line and not line.startswith("#") and "=" in line
    }

    assert expected_keys <= defined_keys
