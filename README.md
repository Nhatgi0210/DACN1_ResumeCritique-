# Resume Critique IT

Local development environment for the Resume Critique IT project.

## Prerequisites

- Docker Desktop with Docker Compose v2
- Git

## First Run

The stack can start with safe local defaults from `docker-compose.yml`.
For real development, create a `.env` file first:

```bash
cp .env.example .env
```

Fill these required values in `.env` before starting the stack:

- `GEMINI_API_KEY`
- `JWT_SECRET_KEY` with a random value of at least 32 characters

Then start all services:

```bash
docker compose up --build
```

Services:

- Frontend: http://localhost:5173
- Backend health: http://localhost:8000/health
- MinIO API: http://localhost:9000
- MinIO console: http://localhost:9001
- PostgreSQL: localhost:5432

Default local MinIO credentials come from `.env`:

- User: `MINIO_ACCESS_KEY`
- Password: `MINIO_SECRET_KEY`

## Development

Backend and frontend source directories are mounted into their containers.
FastAPI runs with Uvicorn `--reload`, and Vite provides frontend hot reload.

Run backend tests locally:

```bash
cd backend
python -m pytest tests/ -v
```

Run all contract tests from the repo root:

```bash
python -m pytest tests backend/tests -v
```
