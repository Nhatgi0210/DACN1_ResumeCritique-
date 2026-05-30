# TICKET-01 — docker-compose dev environment

**Slice:** VS-1  
**Layer:** Infrastructure  
**Blocks:** TICKET-02, TICKET-03, TICKET-04  
**Blocked by:** —

## Mô tả

Khởi tạo toàn bộ môi trường dev local với Docker Compose. Đây là foundation — không ticket nào khác có thể bắt đầu trước khi ticket này xong.

## Việc cần làm

- [ ] Tạo `docker-compose.yml` với 4 services: `frontend`, `backend`, `db` (PostgreSQL 15), `minio`
- [ ] `backend`: FastAPI + Uvicorn, hot-reload với volume mount
- [ ] `frontend`: React + Vite, hot-reload với volume mount
- [ ] `db`: PostgreSQL 15, persist data với named volume
- [ ] `minio`: MinIO latest, expose port 9000 (API) + 9001 (console)
- [ ] `.env.example` với tất cả biến trong PRD Section 6
- [ ] `README.md` hướng dẫn: `cp .env.example .env` → điền `GEMINI_API_KEY` + `JWT_SECRET_KEY` → `docker-compose up`
- [ ] Health check cho `db` và `minio` trước khi `backend` start
- [ ] `backend/app/config.py` dùng `pydantic-settings` load từ `.env`

## Acceptance Criteria

- [ ] `docker-compose up` từ repo mới clone → 4 services up, không lỗi
- [ ] `GET http://localhost:8000/health` trả `{"status": "ok"}`
- [ ] MinIO console accessible tại `http://localhost:9001`
- [ ] Hot-reload hoạt động: sửa file Python/JSX → server tự reload

## Notes

- Service names trong docker-compose phải khớp với `.env`: `db`, `minio`
- Backend chờ db healthy trước khi start (`depends_on: condition: service_healthy`)
