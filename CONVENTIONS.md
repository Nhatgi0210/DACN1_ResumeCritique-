# CONVENTIONS.md

## Git

**Branch naming:**
```
feature/ticket-01-docker-compose
feature/ticket-07-cv-parser
fix/ticket-26-progress-bar-animation
```

**Commit message:**
```
TICKET-01: add docker-compose with 4 services
TICKET-01: add health check for db and minio
TICKET-02: create cv_uploads table with progress_json column
```
Một commit = một Acceptance Criteria. Không gộp nhiều AC vào một commit.

**Pull Request:**
- Mỗi Vertical Slice = 1 PR (VS-1 = TICKET-01 đến TICKET-06)
- PR title: `VS-1: Setup + Upload Tracer`
- PR phải pass toàn bộ `pytest tests/` trước khi request review

---

## Python (Backend)

**Formatter:** `black` — chạy trước khi commit  
**Linter:** `ruff`  
**Type hints:** bắt buộc cho tất cả public functions

```python
# Đúng
async def parse_cv_to_json(file_bytes: bytes, content_type: str) -> dict:
    ...

# Sai — thiếu type hint
async def parse_cv_to_json(file_bytes, content_type):
    ...
```

**Async:** Tất cả DB call và external API call phải async
```python
# Đúng — dùng asyncpg driver
async with AsyncSession(engine) as session:
    result = await session.execute(...)

# Sai — blocking trong async context
session.execute(...)
```

**Error handling:** Không để exception thành HTTP 500 im lặng
```python
# Đúng
try:
    result = await cv_parser.parse(file_bytes)
except ParseError as e:
    await update_status(analysis_id, "error", str(e))
    return

# Sai
result = await cv_parser.parse(file_bytes)  # crash → 500 không có message
```

**Config:** Không hardcode — luôn qua `config.py`
```python
# Đúng
from app.config import settings
model = settings.GEMINI_MODEL

# Sai
model = "gemini-2.0-flash"  # hardcode
```

---

## React (Frontend)

**Naming:**
- Component file: `PascalCase.jsx` — ví dụ `ScoreRing.jsx`, `FeedbackCard.jsx`
- Hook file: `camelCase.js` bắt đầu bằng `use` — ví dụ `useUpload.js`, `useAuth.js`
- Page file: `PascalCase.jsx` — ví dụ `UploadPage.jsx`, `ResultPage.jsx`

**Folder structure:** theo feature, không theo layer
```
components/result/   # ScoreRing, ScoreBar, ClusterBadge, FeedbackCard, RewriteModal
components/common/   # Button, Toast, Spinner, ProgressBar
pages/               # UploadPage, ProcessingPage, ResultPage, HistoryPage
hooks/               # useUpload, useAuth
```

**State trong useUpload.js — bắt buộc giữ `file` trong state:**
```javascript
// Đúng — để retry được không cần user chọn lại
const [file, setFile] = useState(null);
const retry = () => upload(file, jdText);

// Sai — mất file sau khi upload
```

**Polling:** max 20 lần × 3 giây = 60 giây timeout
```javascript
// Đúng
const MAX_POLLS = 20;
const POLL_INTERVAL = 3000;

// Sai — poll vô hạn
while (status !== 'done') { ... }
```

**Loading/Error state:** mọi component phải có đủ 3 state
```jsx
if (loading) return <Spinner />;
if (error) return <ErrorMessage message={error} onRetry={retry} />;
return <ResultView data={data} />;
```

---

## Test

**Backend — pytest:**
```
tests/
  test_cv_parser.py      # Unit — 20+ CV mẫu thực tế
  test_feature_builder.py # Unit — shape (80,), values [0,1]
  test_ml_pipeline.py     # Unit — PCA, KMeans, RoleClassifier
  test_api.py             # Integration — httpx AsyncClient
```

**Chạy test:**
```bash
cd backend
pytest tests/ -v
pytest tests/test_api.py -v  # chỉ integration test
```

**AC cho test chất lượng:**
- Happy path phải có
- Ít nhất 2 edge case (file scan, file mã hóa, input rỗng...)
- Integration test phải test cả status code lẫn response body

---

## Environment

**Không bao giờ commit `.env`** — chỉ commit `.env.example`  
**Trước khi chạy lần đầu** (checklist từ PRD Section 6):
- [ ] `GEMINI_API_KEY` đã điền
- [ ] `JWT_SECRET_KEY` đã generate (`python -c "import secrets; print(secrets.token_hex(32))"`)
- [ ] `MINIO_BUCKET_NAME` khớp với bucket trong MinIO
- [ ] `BACKEND_CORS_ORIGINS` bao gồm URL frontend
