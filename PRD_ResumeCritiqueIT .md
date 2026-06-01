# PRODUCT REQUIREMENTS DOCUMENT
## Resume Critique IT — CV Analyzer for IT Professionals

**Version:** 1.3 | **Derived from:** Grill Me Session + Post-review fixes (v1.2) + Schema & Env additions  
**Status:** ✅ Sẵn sàng để code — tất cả blocking decisions đã được resolve  
**Nguyên tắc dùng file này:** Đây là single source of truth khi code. Không cần đọc `phan-tich-du-an.md` trừ khi cần context lịch sử quyết định.

---

## Mục lục

1. [Problem Statement](#1-problem-statement)
2. [Phase Summary](#2-phase-summary)
3. [User Stories](#3-user-stories)
4. [API Contracts](#4-api-contracts)
5. [Schema Definitions](#5-schema-definitions)
6. [Environment Variables](#6-environment-variables)
7. [Implementation Decisions](#7-implementation-decisions)
8. [Blocking Dependencies](#8-blocking-dependencies)
9. [Testing Decisions](#9-testing-decisions)
10. [Danh sách Module Dự kiến Sửa đổi](#10-danh-sách-module-dự-kiến-sửa-đổi)
11. [Definition of Done](#11-definition-of-done)
12. [Câu hỏi còn mở](#12-câu-hỏi-còn-mở)

---

## 1. Problem Statement

Sinh viên IT và lập trình viên junior tại Việt Nam gặp khó khăn thực tế khi chuẩn bị CV:

- Không biết CV của mình thiếu gì so với yêu cầu thực tế của nhà tuyển dụng IT.
- Không tự phân loại được bản thân thuộc nhóm nào (Backend/Frontend/DevOps/Data) dựa trên kỹ năng hiện có.
- Không đánh giá được mức độ phù hợp của CV với một Job Description cụ thể.
- Các công cụ hiện tại (Resume.io, Canva) chỉ hỗ trợ format, không phân tích nội dung kỹ thuật.

**Giải pháp:** Xây dựng hệ thống web kết hợp ML truyền thống (PCA + K-Means + Logistic Regression) và LLM (Gemini 2.0 Flash) để tự động chấm điểm, phân loại vai trò, và sinh feedback ngôn ngữ tự nhiên cho CV IT — có so sánh với tập dữ liệu CV chuẩn ngành.

---

## 2. Phase Summary

> Dùng làm Kanban columns. Mỗi Phase có done-criteria rõ ràng trước khi chuyển Phase tiếp theo.

| Phase | Tuần | Nội dung chính | Done-criteria |
|-------|------|----------------|---------------|
| **Phase 1** — Setup & Upload | 1–2 | Git repo, Docker Compose (PG + MinIO), FastAPI init, React + Vite + Tailwind, `POST /api/cv/upload` end-to-end, `it_skills.json` hoàn thành | Upload CV → nhận JSON parse. `it_skills.json` commit vào repo. Chưa có AI. |
| **Phase 2** — ML Pipeline | 3–4 | Dataset download & clean, `build_feature_vector()`, train PCA + K-Means + Logistic Regression, lưu `.joblib`, `model_registry.py`, JD matcher, integrate vào FastAPI | Upload CV → nhận `role`, `level`, `scores`, `cluster_id` từ API. Chưa có LLM. |
| **Phase 3** — LLM + Auth | 5–6 | Gemini client, prompt engineering, full pipeline (Parse → ML → LLM → Save), rewrite endpoint, JWT auth (register/login/refresh) | Upload CV → nhận full analysis JSON gồm ML + LLM feedback. Auth hoạt động. |
| **Phase 4** — Frontend Dashboard | 7–8 | Result Page (ScoreRing, ScoreBar, FeedbackCard, KeywordTags, RewriteModal), ProcessingPage polling, HistoryPage, responsive | Toàn bộ user flow từ upload đến xem kết quả chạy được trên browser. |
| **Phase 5** — Polish & Deploy | 9–10 | Dockerfile, docker-compose hoàn chỉnh, unit tests, báo cáo đồ án, slide demo, deploy lên VPS/Railway | `docker-compose up` trên máy mới hoạt động. Báo cáo + slide done. |

---

## 3. User Stories

### 3.1 Upload & Phân tích CV

| ID | Vai trò | Tôi muốn... | Để... | Tiêu chí chấp nhận |
|----|---------|-------------|-------|--------------------|
| US-01 | Sinh viên IT | Upload file PDF/DOCX CV (tối đa 5MB) | Bắt đầu quá trình phân tích | Upload thành công, nhận `analysis_id` ngay lập tức, hệ thống xử lý background |
| US-02 | Sinh viên IT | Xem progress bar 4 bước trong lúc chờ (Parse → Score → Cluster → Feedback) | Biết hệ thống đang làm gì, không lo bị treo | Progress cập nhật real-time qua polling, timeout 60s có thông báo lỗi + nút retry |
| US-03 | Fresher IT | Paste Job Description vào cùng lúc upload CV | Nhận phân tích mức độ phù hợp với vị trí cụ thể | JD matching chạy song song, kết quả hiển thị trong dashboard cùng CV analysis |
| US-04 | Junior Developer | Xem điểm tổng thể (0–100) và điểm từng hạng mục | Hiểu nhanh điểm mạnh/yếu của CV | Dashboard hiển thị ScoreRing tổng thể + ScoreBar cho Skills/Experience/Projects |

### 3.2 Phân loại & Benchmark

| ID | Vai trò | Tôi muốn... | Để... | Tiêu chí chấp nhận |
|----|---------|-------------|-------|--------------------|
| US-05 | Sinh viên IT | Biết mình thuộc nhóm IT nào (Backend/Frontend/DevOps/Data/Mobile) | Định hướng phát triển kỹ năng đúng hướng | Hiển thị `predicted_role` + confidence %, ClusterBadge trên Result Page |
| US-06 | Fresher IT | Biết mình đang ở level nào (Junior/Mid/Senior) | Ứng tuyển vào vị trí phù hợp | Hiển thị `predicted_level` kèm mô tả cluster |
| US-07 | Career Switcher | So sánh CV của mình với nhóm tương đương | Biết cần cải thiện bao nhiêu để đạt chuẩn | Benchmark: "Điểm của bạn cao hơn X% trong nhóm Backend Developer" |

### 3.3 Feedback & Cải thiện

| ID | Vai trò | Tôi muốn... | Để... | Tiêu chí chấp nhận |
|----|---------|-------------|-------|--------------------|
| US-08 | Sinh viên IT | Đọc nhận xét chi tiết từng mục CV (Skills/Experience/Projects) | Biết cụ thể cần cải thiện chỗ nào | FeedbackCard collapse/expand, mỗi section có comment + strengths + improvements |
| US-09 | Fresher IT | Yêu cầu viết lại một bullet point theo chuẩn STAR | Có bản mẫu để học cách viết CV đúng | RewriteModal hiển thị original vs improved, giới hạn 10 rewrites/CV, response < 5s |
| US-10 | Junior Developer | Xem keyword kỹ thuật còn thiếu so với JD | Biết cần học thêm gì trước khi ứng tuyển | KeywordTags: màu đỏ (thiếu) / xanh (có) / vàng (yếu) |
| US-11 | User đã đăng nhập | Xem lại lịch sử các lần phân tích trước | Theo dõi tiến độ cải thiện CV | History Page list các analysis. Chỉ cho logged-in user. |

### 3.4 Guest Mode & Auth

| ID | Vai trò | Tôi muốn... | Để... | Tiêu chí chấp nhận |
|----|---------|-------------|-------|--------------------|
| US-12 | Guest | Dùng hệ thống không cần đăng ký | Thử ngay không cần tạo tài khoản | Upload và nhận kết quả đầy đủ. Guest record + file xóa sau 24h. |
| US-13 | User mới | Đăng ký tài khoản bằng email/password | Lưu lịch sử phân tích lâu dài | Register/Login hoạt động, JWT trả về, History Page unlock |

---

## 4. API Contracts

### `POST /api/cv/upload`
**Auth:** Optional | **Content-Type:** `multipart/form-data`

Request:
```
file: File          # PDF hoặc DOCX, tối đa 5MB
jd_text: str | None # Job Description (optional, plain text)
```

Response `200`:
```json
{
  "analysis_id": "uuid",
  "status": "processing"
}
```

Response `400`: file sai định dạng, quá 5MB, bị mã hóa  
Response `422`: Pydantic validation error

---

### `GET /api/cv/{analysis_id}/status`
**Auth:** Optional

Response `200`:
```json
{
  "status": "pending | processing | done | error",
  "current_step": 1,
  "step_label": "Đang trích xuất text từ CV...",
  "error_message": null
}
```

`current_step` mapping:
- `1` → Parse CV
- `2` → Score & Feature extraction
- `3` → ML Clustering & Classification
- `4` → LLM Feedback generation

---

### `GET /api/cv/{analysis_id}`
**Auth:** Optional

Response `200` — **AnalysisResult** (xem schema đầy đủ ở mục 5.2):
```json
{
  "analysis_id": "uuid",
  "status": "done",
  "created_at": "2025-01-01T00:00:00Z",
  "scores": {
    "overall": 72,
    "skills": 80,
    "experience": 65,
    "projects": 70
  },
  "ml_result": {
    "predicted_role": "Backend Developer",
    "role_confidence": 0.87,
    "predicted_level": "Junior",
    "cluster_id": 2,
    "cluster_name": "Backend Developer",
    "cluster_description": "Thành thạo Python/Java, quen với REST API và SQL",
    "benchmark_percentile": 62
  },
  "feedback": { },
  "jd_match": null
}
```

`feedback` theo `FeedbackSchema` — xem mục 5.1  
`jd_match` là `null` nếu không có JD, xem `JDMatchSchema` ở mục 5.3

Response `404`: `analysis_id` không tồn tại

---

### `POST /api/cv/{analysis_id}/rewrite`
**Auth:** Optional | **Content-Type:** `application/json`

Request:
```json
{
  "section": "experience | projects | skills | summary",
  "item_index": 2,
  "original_text": "Worked on backend systems",
  "format": "STAR | action-verb | concise"
}
```

Constraints: `original_text` min 10 / max 500 chars, `item_index` nullable

Response `200`:
```json
{
  "rewrite_id": "uuid",
  "rewritten_text": "Developed and maintained 3 RESTful microservices..."
}
```

Response `429`: đã vượt 10 rewrites/analysis  
Response `400`: `original_text` rỗng hoặc quá dài

---

### `POST /api/auth/register` & `POST /api/auth/login`
**Auth:** None

Request (cả hai):
```json
{ "email": "user@example.com", "password": "string" }
```

Response `200` (login):
```json
{
  "access_token": "jwt_string",
  "refresh_token": "jwt_string",
  "token_type": "bearer"
}
```

---

### `GET /api/user/history`
**Auth:** Required (Bearer token)

Response `200`:
```json
{
  "items": [
    {
      "analysis_id": "uuid",
      "created_at": "2025-01-01T00:00:00Z",
      "overall_score": 72,
      "predicted_role": "Backend Developer",
      "predicted_level": "Junior",
      "file_name": "my_cv.pdf"
    }
  ]
}
```

---

## 5. Schema Definitions

### 5.1 FeedbackSchema
> Contract giữa Gemini prompt, `parser.py`, và `FeedbackCard.jsx`. Ba nơi này phải dùng đúng schema này.

```typescript
FeedbackSchema {
  overall_comment: string           // Nhận xét tổng thể 2-4 câu
  overall_score_breakdown: {
    skills: number                  // 0-100
    experience: number              // 0-100
    projects: number                // 0-100
  }
  by_section: {
    skills: {
      comment: string
      strengths: string[]           // Tối đa 3 items
      improvements: string[]        // Tối đa 3 items
    }
    experience: {
      comment: string
      rewrites: Array<{
        original: string
        improved: string
        reason: string              // Giải thích ngắn tại sao viết lại
      }>
    }
    projects: {
      comment: string
      suggestions: string[]         // Tối đa 3 items
    }
  }
  missing_keywords: string[]        // Keywords IT còn thiếu
  ats_tips: string[]                // Tips tối ưu ATS, tối đa 3 items
  next_steps: string[]              // Hành động cụ thể tiếp theo, tối đa 3 items
}
```

**Gemini system prompt phải yêu cầu:** `response_mime_type: "application/json"` + schema trên trong user prompt.  
**`parser.py`** validate bằng Pydantic `FeedbackSchema` model — raise nếu thiếu field bắt buộc.  
**`FeedbackCard.jsx`** render từ `by_section`, `missing_keywords`, `next_steps`.

---

### 5.2 AnalysisResult (full response schema cho `GET /api/cv/{id}`)

```typescript
AnalysisResult {
  analysis_id: string               // UUID
  status: "done" | "error"
  created_at: string                // ISO 8601
  file_name: string

  scores: {
    overall: number                 // 0-100, tính weighted average
    skills: number
    experience: number
    projects: number
  }

  ml_result: {
    predicted_role: string          // "Backend Developer" | "Frontend Developer" | "DevOps Engineer" | "Data Engineer" | "Mobile Developer"
    role_confidence: number         // 0.0-1.0
    predicted_level: string         // "Junior" | "Mid-level" | "Senior"
    cluster_id: number              // 0-5
    cluster_name: string            // tên cluster từ KMeansBundle
    cluster_description: string     // mô tả cluster từ cluster_profiles
    benchmark_percentile: number    // 0-100, % CV trong cluster thấp hơn CV này
  }

  feedback: FeedbackSchema          // xem mục 5.1

  jd_match: JDMatchSchema | null    // null nếu không upload JD
}
```

---

### 5.3 JDMatchSchema

```typescript
JDMatchSchema {
  match_score: number               // 0-100 (cosine similarity × 100)
  match_by_category: {
    languages: number               // 0-100
    frameworks: number
    databases: number
    cloud_devops: number
    tools: number
  }
  missing_keywords: string[]        // có trong JD, thiếu trong CV
  irrelevant_keywords: string[]     // có trong CV, không liên quan JD
}
```

---

### 5.4 cv_json (output của `cv_parser.py`)

```typescript
cv_json {
  contact: {
    name: string | null
    email: string | null
    phone: string | null
    github_url: string | null
    linkedin_url: string | null
  }
  summary: string | null
  skills: {
    languages: string[]
    frameworks: string[]
    databases: string[]
    cloud_devops: string[]
    tools: string[]
    other: string[]                 // skill không nhận ra trong taxonomy
  }
  experience: Array<{
    title: string
    company: string
    duration_months: number | null
    tech_stack: string[]
    bullet_points: string[]
  }>
  projects: Array<{
    name: string
    description: string
    tech_stack: string[]
    github_url: string | null
    live_url: string | null
  }>
  education: {
    degree: string | null
    institution: string | null
    graduation_year: number | null
    gpa: number | null
  }
  certifications: string[]
  raw_text: string | null           // fallback nếu parse thất bại
}
```

**Implementation notes đã code (VS-1 / baseline):**
- Tất cả field thời gian trong ORM hiện tại (`created_at`; về sau nếu thêm `updated_at`, `expires_at`, `analyzed_at`) bắt buộc dùng `DateTime(timezone=True)` để map sang PostgreSQL `timestamp with time zone`.
- API response schema cho status dùng `typing.Literal`: `UploadResponse.status` chỉ nhận `"processing"`; `StatusResponse.status` chỉ nhận `"pending" | "processing" | "done" | "error"`.
- `cv_json.skills.other` không để trống mặc định nếu parser thấy kỹ năng ngoài taxonomy; các skill chưa nhận ra như `ROS`, `Julia`, `Simulink` được đưa vào bucket này.
- Khi insert `cv_uploads` từ `POST /api/cv/upload`, `progress_json` có initial value:
  ```json
  {
    "current_step": 0,
    "step_label": "Đang chuẩn bị...",
    "error_message": null
  }
  ```
- Đính chính D-07 theo code hiện tại: khi pipeline `done`, `progress_json = NULL`; khi pipeline `error`, `progress_json` giữ payload lỗi để `/status` trả được `error_message` rõ ràng.

---

## 6. Environment Variables

> Copy file này thành `.env` và điền giá trị trước khi chạy `docker-compose up`.  
> Tất cả biến này phải có trong `backend/app/config.py` dưới dạng `pydantic-settings`.

```bash
# ── DATABASE ──────────────────────────────────────────────
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/resume_critique
# asyncpg driver cho FastAPI async. Host "db" là service name trong docker-compose.

# ── MINIO / S3 ────────────────────────────────────────────
MINIO_ENDPOINT=minio:9000
# Host "minio" là service name trong docker-compose. Đổi thành endpoint thật khi deploy.
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET_NAME=cv-uploads
MINIO_USE_SSL=false
# Set true khi dùng S3 thật hoặc MinIO với TLS

# ── LLM ───────────────────────────────────────────────────
GEMINI_API_KEY=your_gemini_api_key_here
# Lấy từ https://aistudio.google.com/app/apikey
GEMINI_MODEL=gemini-2.0-flash
# Không đổi — đây là model đã được quyết định trong D-10

# ── AUTH / JWT ────────────────────────────────────────────
JWT_SECRET_KEY=your_random_secret_here_min_32_chars
# Generate bằng: python -c "import secrets; print(secrets.token_hex(32))"
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# ── GITHUB (OPTIONAL) ─────────────────────────────────────
GITHUB_TOKEN=
# Optional. Để trống nếu không dùng GitHub Integration.
# Rate limit: 60 req/hour khi không có token, 5000/hour khi có.

# ── APP CONFIG ────────────────────────────────────────────
BACKEND_CORS_ORIGINS=http://localhost:3000,http://localhost:5173
# Thêm domain production khi deploy, VD: https://your-app.railway.app
MAX_UPLOAD_SIZE_MB=5
CLEANUP_HOUR=3
# Giờ chạy APScheduler cleanup job (0-23, giờ server)
STUCK_JOB_TIMEOUT_MINUTES=5
# Thời gian tối đa một job "processing" trước khi bị recover_stuck_jobs() reset
```

**Implementation verification (đã đối chiếu với code hiện tại):**
- `backend/app/config.py` (`Settings`) và `.env.example` đang khớp 17 biến: `DATABASE_URL`, `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET_NAME`, `MINIO_USE_SSL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `GITHUB_TOKEN`, `BACKEND_CORS_ORIGINS`, `MAX_UPLOAD_SIZE_MB`, `CLEANUP_HOUR`, `STUCK_JOB_TIMEOUT_MINUTES`.
- `Settings.model_config` đọc `.env` và `../.env`, `extra="ignore"`, `case_sensitive=True`; `.env.example` không có biến thừa so với `Settings` tại thời điểm sync này.
- `JWT_SECRET_KEY` được validate bằng `Field(min_length=32)`. Các biến có default trong code vẫn phải tiếp tục xuất hiện trong `.env.example` để docker/dev onboarding đồng nhất.

**Checklist trước khi `docker-compose up` lần đầu:**
- [ ] `GEMINI_API_KEY` đã được điền
- [ ] `JWT_SECRET_KEY` đã được generate (không để mặc định)
- [ ] `MINIO_BUCKET_NAME` khớp với bucket sẽ tạo trong MinIO
- [ ] `BACKEND_CORS_ORIGINS` bao gồm URL frontend đang chạy

---

## 7. Implementation Decisions

> ⚠️ Không được thay đổi mà không có sự đồng ý của cả team.

### 7.1 Dataset & ML Training

| # | Quyết định | Chi tiết |
|---|-----------|----------|
| D-01 | Dataset 3 lớp | Lớp 1: `jillanisofttech/updated-resume-dataset` + `snehaanbhawal/resume-dataset` (raw CV text). Lớp 2: `Saba06huggingface/resume_dataset` — map role bằng keyword (React/Node → Frontend, AWS/K8s → DevOps). Lớp 3: `datasetmaster/resumes` (JSON có skills phân loại). Target: 400–500 CV IT sạch. |
| D-02 | Level labeling | CV không có level label: `years_experience < 2` → Junior, `2–5` → Mid-level, `≥5` → Senior. Keyword "intern"/"fresher" → Junior override. |
| D-03 | `it_skills.json` ownership | ML engineer viết thủ công, hoàn thành **cuối Phase 1**. Commit vào `backend/app/ml/artifacts/`. Hard dependency của `build_feature_vector()` — phải có trước Phase 2. |
| D-04 | KMeansBundle | Bundle lưu `model + cluster_names + top_skills` trong `.joblib`. `top_skills` tính từ data thực tế (top 10 skills phổ biến nhất per cluster). Source of truth khi inference. DB chỉ là display layer. |
| D-05 | Cluster-DB sync | Script `sync_cluster_profiles.py` chạy sau mỗi lần retrain. Dùng `ON CONFLICT DO UPDATE` — idempotent. Đặt trong `notebook 04_kmeans_clustering.ipynb` như bước cuối bắt buộc. |

### 7.2 Upload & Processing Flow

| # | Quyết định | Chi tiết |
|---|-----------|----------|
| D-06 | Async pipeline | `POST /api/cv/upload` trả `{analysis_id, status: "processing"}` ngay lập tức. BE chạy pipeline trong `FastAPI BackgroundTasks`. FE polling `GET /api/cv/{id}/status` mỗi 3 giây, max 20 lần (60s timeout). Khi `status = "done"` → gọi `GET /api/cv/{id}` lấy full result. |
| D-07 | Progress tracking | Thêm cột `progress_json JSONB NULL` vào `cv_uploads`. BE gọi `update_progress()` sau mỗi bước. `/status` trả `{status, current_step 1–4, step_label, error_message}`. Set `progress_json = NULL` khi done/error. |
| D-08 | Crash recovery | Startup hook `recover_stuck_jobs()`: set `status = "error"` cho record `processing` > `STUCK_JOB_TIMEOUT_MINUTES`. Pipeline wrap trong `try/except` toàn bộ. FE giữ file trong state, hiển thị nút retry khi nhận error. Không dùng message queue. |
| D-09 | File cleanup | APScheduler in-process (D-16). Xóa file MinIO sau 24h. Guest: xóa cả DB row (cascade). Logged-in: chỉ xóa file, set `file_url = NULL`. `try/except` per-record. |

### 7.3 LLM Integration

| # | Quyết định | Chi tiết |
|---|-----------|----------|
| D-10 | LLM Provider | Gemini 2.0 Flash. `response_mime_type: "application/json"` — bỏ JSON parsing/retry logic. Log `token_count` vào `feedback_results`. |
| D-11 | Prompt compression | `compress_cv_for_prompt()` trong `llm/prompts.py` — field filtering. Giữ: `summary`, `skills`, `experience[].title + bullet_points`, `projects[].name + tech_stack + description`. Bỏ: `contact`, `github_url`, `live_url`, `education.gpa`. |
| D-12 | Rewrite endpoint | Synchronous. Request/response schema xem mục 4. Rate limit: 10 rewrites/analysis bằng DB count → 429. |

### 7.4 Infrastructure & Startup

| # | Quyết định | Chi tiết |
|---|-----------|----------|
| D-13 | Startup sequence | Thứ tự bắt buộc: (1) `recover_stuck_jobs()`, (2) `get_skill_taxonomy()` — validate keys, (3) `get_model_registry()` — validate `.joblib` tồn tại. Cả ba dùng `@lru_cache(maxsize=1)`. Fail fast nếu thiếu. |
| D-14 | Skill normalization | `rapidfuzz` + lookup table auto-generated từ taxonomy khi startup. Fuzzy match là fallback. Skill không nhận ra → bucket `"other"` trong `cv_json.skills`. |
| D-15 | JWT Auth timing | Implement **cuối Phase 3**. Scope: `register + login + refresh + get_current_user + get_optional_user`. Access 30 phút, refresh 7 ngày. Không implement token blacklist. |
| D-16 | APScheduler | **In-process trong FastAPI.** Khởi động trong `app.on_event("startup")`. Restart server = restart scheduler. Đủ cho Monolith Modular scope đồ án. |

**Đính chính implementation hiện tại:** `app/main.py` trong baseline hiện mới gọi `ensure_bucket_exists()` ở startup. Các bước còn lại của D-13 và APScheduler D-16 vẫn là quyết định kiến trúc cho phase sau, chưa được implement đầy đủ trong code hiện tại.

### 7.5 Decisions đã phát sinh từ implementation hiện tại

| # | Quyết định | Chi tiết |
|---|-----------|----------|
| D-17 | CORS middleware order | Trong `app/main.py`, `CORSMiddleware` được add trước `app.include_router(...)`. Thứ tự này giữ CORS headers áp dụng cho toàn bộ API route, bao gồm `/api/cv/*`. |
| D-18 | MinIO bucket startup không crash app | `ensure_bucket_exists()` bắt exception và log `warning` kèm `exc_info=True` thay vì làm FastAPI crash khi MinIO tạm thời unavailable. Upload vẫn gọi lại `ensure_bucket_exists()` trước `put_object`. |
| D-19 | React upload hook chống update sau unmount | `useUpload.js` dùng `mounted` ref, `AbortController` riêng cho upload/status request, cleanup timer khi unmount, và abort request đang pending để tránh set state trên component đã unmount. |
| D-20 | Unicode-aware heading normalization | `cv_parser._normalize_heading()` dùng `unicodedata.normalize("NFC", ...)`, `casefold()`, `char.isalpha()` và whitespace normalization để hỗ trợ heading có dấu tiếng Việt. |
| D-21 | ParseError phân biệt PDF encrypted vs corrupt | PDF encrypted/protected trả message riêng (`mã hóa`/`bảo vệ`); PDF rỗng hoặc corrupt trả message `file PDF không hợp lệ hoặc bị hỏng`. API/pipeline phải giữ thông điệp này trong `error_message`. |
| D-22 | Vietnamese section headings | Parser support cả heading tiếng Việt có dấu và không dấu cho `summary`, `skills`, `experience`, `projects`, `education`, `certifications` (`Giới thiệu`/`Gioi thieu`, `Kỹ năng`/`Ky nang`, `Kinh nghiệm`/`Kinh nghiem`, `Dự án`/`Du an`, `Học vấn`/`Hoc van`, `Chứng chỉ`/`Chung chi`). |

---

## 8. Blocking Dependencies

> Task A phải hoàn thành trước khi bắt đầu task B. Dùng khi assign song song.

```
it_skills.json  (D-03, cuối Phase 1)
  └── feature_builder.py — build_feature_vector()
        └── Train PCA, K-Means, Logistic Regression  (Phase 2)
              └── model_registry.py
                    └── cv_analyzer.py (orchestrator)
                          └── Mọi endpoint trả ML/LLM result

skill_taxonomy.py singleton  (D-14)
  └── feature_builder.py (import singleton, không tự load)
  └── jd_matcher.py (import singleton)

DB schema migration (progress_json, token_count, indexes)
  └── cv_analyzer.py — gọi update_progress()
  └── POST /upload endpoint
  └── GET /status endpoint

APScheduler setup trong main.py  (D-16)
  └── cleanup.py có thể được register và test

Startup hooks hoàn chỉnh  (D-13)
  └── Mọi integration test cho API

JWT — get_current_user + get_optional_user  (D-15, cuối Phase 3)
  └── GET /api/user/history
  └── DELETE /api/cv/{id}
  └── HistoryPage FE (implement đầy đủ sau khi auth xong)
```

**Quy tắc:** Nếu dependency chưa xong, dùng stub/mock và ghi rõ `# TODO: replace stub` trong code + note trong PR.

---

## 9. Testing Decisions

| Module | Loại test | Scope & Mục tiêu |
|--------|-----------|-----------------|
| `cv_parser.py` | Unit (pytest) | `parse_cv_to_json()` với 20+ CV thực tế. Edge cases: CV scan, multi-column, không có mục Skills, file mã hóa. `tests/test_cv_parser.py` |
| `feature_builder.py` | Unit (pytest) | Output shape `(80,)`, giá trị `[0,1]`. Fuzzy match variants (ReactJS → React). Bucket `"other"` khi không nhận ra. `tests/test_feature_builder.py` |
| ML pipeline | Unit (pytest) | `PCAModel` output `(15,)`. `KMeansModel` trả `cluster_id` hợp lệ `0–5`. `RoleClassifier` trả role hợp lệ + confidence `0–1`. `tests/test_ml_pipeline.py` |
| API endpoints | Integration (pytest + httpx) | `POST /upload` → 200 + `{analysis_id, processing}` ngay. Polling flow. `POST /rewrite` lần 11 → 429. `tests/test_api.py` |
| LLM | Manual | Postman/curl iterate prompt cho đến khi `FeedbackSchema` hợp lệ. Không automated — output non-deterministic. |
| Startup | Manual | Xóa `.joblib` → server crash với `RuntimeError`. Corrupt `it_skills.json` → fail với key validation. |
| Docker Compose | Manual | `docker-compose up` từ đầu trên máy mới. 4 services up và functional sau lần đầu tiên. |

---

## 10. Danh sách Module Dự kiến Sửa đổi

### 10.1 Backend — Modules mới

| File | Trách nhiệm | Phụ thuộc vào |
|------|-------------|---------------|
| `app/ml/skill_taxonomy.py` | `SkillTaxonomy` singleton. Load + validate `it_skills.json`. Build lookup table. `normalize_skill()` với `rapidfuzz` fallback. | `it_skills.json`, `rapidfuzz` |
| `app/ml/model_registry.py` | `ModelRegistry` singleton. Load + validate tất cả `.joblib`. `RuntimeError` nếu thiếu file. | `joblib`, các `.joblib` files |
| `app/llm/prompts.py` | `compress_cv_for_prompt()`. `build_prompt()` với JD context injection. System prompt theo `FeedbackSchema` (mục 5.1). | `app/schemas/cv.py`, `app/schemas/feedback.py` |
| `app/llm/client.py` | Async Gemini client (`httpx`). `response_mime_type: "application/json"`. Exponential backoff. | `httpx`, `config.py` |
| `app/llm/parser.py` | `validate_feedback_schema()` dùng Pydantic `FeedbackSchema`. Log `token_count`. | `app/schemas/feedback.py` |
| `app/services/cv_analyzer.py` | Orchestrator pipeline. `update_progress()` sau mỗi bước. `try/except` toàn bộ. | `model_registry`, `llm/client`, `db/session` |
| `app/services/storage.py` | MinIO wrapper: `upload_file()`, `get_file_url()`, `delete_file()`. | MinIO SDK, `config.py` |
| `app/services/cleanup.py` | APScheduler job. Guest: xóa row + file. Logged-in: xóa file only. `try/except` per-record. | `storage.py`, `db/session` |
| `scripts/sync_cluster_profiles.py` | Load `KMeansBundle`, sync DB với `ON CONFLICT DO UPDATE`. Bước cuối notebook 04. | `model_registry`, `db` |

### 10.2 Backend — Modules sửa đổi

| File | Thay đổi cụ thể |
|------|----------------|
| `app/main.py` | Startup sequence D-13. APScheduler in-process D-16. |
| `app/api/routes/cv.py` | `POST /upload` async + BackgroundTask. `GET /status` trả `progress_json`. `POST /{id}/rewrite` rate limit + LLM sync. |
| `app/models/cv_upload.py` | Thêm `progress_json JSONB NULL`. Default `llm_model = "gemini-2.0-flash"`. |
| `app/models/feedback_result.py` | Thêm `token_count INT NULL`. |
| `app/schemas/cv.py` | Thêm `StatusResponse`, `AnalysisResult`, `RewriteRequest`, `RewriteResponse`, `HistoryItem`. |
| `app/schemas/feedback.py` | **Tạo mới.** Pydantic model `FeedbackSchema` theo mục 5.1. Dùng bởi `parser.py` và `prompts.py`. |
| `app/db/migrations/` | Migration: `progress_json`, `token_count`, 3 indexes. |
| `app/ml/feature_builder.py` | Import `SkillTaxonomy` singleton. Unrecognized → bucket `"other"`. |
| `app/ml/kmeans_model.py` | `KMeansBundle` dataclass. Load/save bundle. |
| `notebooks/04_kmeans_clustering.ipynb` | Cell cuối: tạo `KMeansBundle`, lưu, chạy sync script. |

### 10.3 Database Schema Changes

| Bảng | Thay đổi |
|------|---------|
| `cv_uploads` | `ADD COLUMN progress_json JSONB NULL` |
| `feedback_results` | `ADD COLUMN token_count INT NULL` |
| Indexes | `idx_cv_uploads_user_id`, `idx_cv_uploads_created_at DESC`, `idx_feedback_cv_id` |

### 10.4 Frontend — Modules liên quan

| File | Thay đổi / Ghi chú |
|------|-------------------|
| `hooks/useUpload.js` | Full async flow: upload → polling max 20 lần → fetch full result. Giữ file trong state để retry. |
| `pages/ProcessingPage.jsx` | Map `current_step` 1–4 → progress bar 25/50/75/100%. Handle `status = "error"`. |
| `pages/HistoryPage.jsx` | Empty state khi chưa login. List `HistoryItem[]` khi đã login. |
| `components/result/RewriteModal.jsx` | Gọi `POST /{id}/rewrite`. Spinner. Handle 429. |
| `hooks/useAuth.js` | Implement Phase 3 xong. JWT storage + auto-refresh. |

---

## 11. Definition of Done

Một module được xem là **Done** khi thỏa mãn **tất cả** tiêu chí áp dụng cho loại module đó:

### Tiêu chí bắt buộc (mọi module)
- [ ] Code chạy được — không import error, không crash khi startup
- [ ] Happy path đúng với input hợp lệ
- [ ] Error cases có xử lý — không để exception thành 500 mà không có message rõ
- [ ] Không hardcode secret — đọc từ `.env` qua `config.py`
- [ ] PR đã được review bởi ít nhất 1 người

### Backend service/module (`app/services/`, `app/ml/`, `app/llm/`)
- [ ] Unit test: happy path + ít nhất 2 edge cases
- [ ] Docstring: input/output type cho public functions
- [ ] Logging: `INFO` cho bước quan trọng, `ERROR` khi exception

### API endpoint (`app/api/routes/`)
- [ ] Integration test: 200, 400, 404 (nếu applicable), 429 (nếu applicable)
- [ ] Pydantic validation cho request body
- [ ] Response khớp schema đã định nghĩa trong mục 4 & 5

### Frontend component/hook
- [ ] Loading state (spinner hoặc skeleton)
- [ ] Error state (Toast hoặc inline message)
- [ ] Không có `console.error` bị bỏ qua âm thầm

### ML artifact
- [ ] Evaluate xong — F1/Silhouette score ghi vào notebook
- [ ] `.joblib` commit vào `artifacts/` hoặc có hướng dẫn generate lại
- [ ] `sync_cluster_profiles.py` đã chạy sau khi train xong

### KHÔNG bắt buộc cho MVP
- 100% test coverage
- Performance optimization
- i18n / localization

---

## 12. Câu hỏi còn mở

> Tất cả blocking decisions đã resolve. Các câu hỏi dưới đây non-blocking, quyết định sau MVP.

| # | Câu hỏi | Ghi chú |
|---|---------|---------|
| OQ-02 | `compress_cv_for_prompt()` cần unit test riêng không? | Có thể cover trong integration test LLM pipeline. |
| OQ-03 | Gemini 2.0 Flash billing | Set budget alert trên Google AI Studio trước khi demo nhiều CV. |
| OQ-04 | GitHub Integration | Feature tùy chọn. Implement nếu còn thời gian Phase 5. |

---

*Version 1.3 — Grill Me session (12 decisions) + Phase summary + API contracts + Schema definitions + Env spec.*  
*Mọi thay đổi Implementation Decisions (mục 7) cần team review trước khi code.*
