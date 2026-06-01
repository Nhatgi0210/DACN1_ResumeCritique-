# TICKET-22 — Unit tests + integration tests

**Slice:** VS-5  
**Layer:** Testing  
**Blocks:** —  
**Blocked by:** TICKET-14, TICKET-17 (cần code thực để test)

## Mô tả

Viết đủ test coverage theo PRD Section 9. Có thể làm song song với TICKET-25.

## Việc cần làm

- [ ] `tests/test_cv_parser.py`: 20+ CV thực tế, edge cases (scan, multi-column, no skills, encrypted)
- [ ] `tests/test_feature_builder.py`: shape (80,), values [0,1], fuzzy match variants, bucket "other"
- [ ] `tests/test_ml_pipeline.py`: PCA output (15,), KMeans valid cluster_id (0–5), RoleClassifier valid role + confidence
- [ ] `tests/test_api.py` (pytest + httpx):
  - `POST /upload` → 200 + {analysis_id, processing} < 500ms
  - `POST /rewrite` lần 11 → 429
  - `POST /auth/register` + `login` → tokens
- [ ] Manual test checklist: startup validation (xóa .joblib → crash), docker-compose từ đầu

## Acceptance Criteria

- [ ] `pytest tests/` pass, không có failure
- [ ] Rate limit test: lần 11 confirm 429
- [ ] Manual: xóa `.joblib` → server crash với `RuntimeError` rõ ràng

---

# TICKET-23 — Dockerfile + docker-compose production

**Slice:** VS-5  
**Layer:** Infrastructure  
**Blocks:** TICKET-24  
**Blocked by:** Tất cả code đã hoàn thành

## Mô tả

Chuẩn bị production build. Khác với docker-compose dev (hot-reload), bản này build static assets và chạy production server.

## Việc cần làm

- [ ] `backend/Dockerfile`: multi-stage build, copy `.joblib` artifacts vào image
- [ ] `frontend/Dockerfile`: `npm run build` → serve static với nginx
- [ ] `docker-compose.prod.yml`: không có volume mount source code, dùng built images
- [ ] Nginx config: serve FE static + proxy `/api` sang BE
- [ ] Health check cho tất cả services
- [ ] `.env.example` đầy đủ và up-to-date
- [ ] `README.md` update: hướng dẫn deploy production

## Acceptance Criteria

- [ ] `docker-compose -f docker-compose.prod.yml up` trên máy mới (chưa có gì) → toàn bộ app hoạt động sau lần đầu tiên
- [ ] Không có source code nào mount vào container production

---

# TICKET-24 — Deploy lên VPS/Railway

**Slice:** VS-5  
**Layer:** Deployment  
**Blocks:** —  
**Blocked by:** TICKET-23

## Mô tả

Deploy production lên môi trường thực.

## Việc cần làm

- [ ] Chọn platform: VPS (Ubuntu) hoặc Railway
- [ ] Setup domain/subdomain (nếu có)
- [ ] Upload `.env` production với real secrets lên server
- [ ] Chạy `docker-compose.prod.yml` lần đầu
- [ ] Verify: upload CV thực → nhận full analysis
- [ ] Setup budget alert Gemini API (OQ-03)

## Acceptance Criteria

- [ ] URL public accessible
- [ ] Upload CV → nhận full analysis trên môi trường production
- [ ] Budget alert Gemini đã được set

---

# TICKET-25 — Báo cáo đồ án + slide demo

**Slice:** VS-5  
**Layer:** Documentation  
**Blocks:** —  
**Blocked by:** VS-4 done (cần có app hoạt động để chụp màn hình)

## Mô tả

Tài liệu học thuật. Có thể làm song song với TICKET-22/23.

## Việc cần làm

- [ ] Báo cáo: Problem Statement, Architecture diagram, ML methodology (PCA+KMeans+LR), kết quả đánh giá (F1, Silhouette), demo screenshots
- [ ] Ghi F1 score + Silhouette score từ notebooks vào báo cáo
- [ ] Slide demo: 10–15 slides, live demo flow
- [ ] Architecture diagram: FE → BE → ML/LLM → DB → MinIO

## Acceptance Criteria

- [ ] Báo cáo có đủ các mục theo yêu cầu đồ án
- [ ] Slide có thể present trong 10 phút
## Ghi chú từ TICKET-01 review
- [ ] Bổ sung integration test thật cho infrastructure:
      - docker compose up → 4 services healthy
      - GET http://localhost:8000/health → {"status": "ok"}
      - http://localhost:9001 → 200 OK
      - Hot reload verify qua container logs
  Lý do defer: runtime đã verify thủ công, test YAML-only là trade-off chấp nhận được ở VS-1.

  ## Ticket: JD file upload (sau VS-3)
- Thêm migration: cột jd_file_url vào cv_uploads
- Sửa POST /upload: nhận jd_file UploadFile, validate, lưu MinIO
- Sửa UploadPage: thêm file input cho JD (PDF/DOCX, max 2MB)
- Sửa useUpload: truyền jd_file vào FormData
- Làm SAU khi TICKET-17 (JD matcher) xong