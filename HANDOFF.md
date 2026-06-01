# HANDOFF.md - Resume Critique IT

Tài liệu này là snapshot để mở conversation mới và tiếp tục dự án đúng quy trình đã chốt. Đã đối chiếu với PRD, kanban, code hiện tại, tests và commit history trên branch hiện tại.

## 1. Trạng thái hiện tại

- Branch hiện tại: `feature/vs2-ml-pipeline`.
- HEAD hiện tại: `1c5fd3b TICKET-09 AC4 handle missing skills section`.
- Working tree trước khi tạo file này đã có thay đổi ngoài HANDOFF:
  - `kanban/TICKET-22-25.md` modified: ghi chú defer integration test thật của TICKET-01 sang TICKET-22 và ticket JD file upload sau VS-3.
  - `kanban/TICKET-26.md` untracked: polish drag & drop cho UploadPage.
- Ticket đang chạy: `TICKET-09 - feature_builder.py`.
  - Đã có commit AC1: stable vector shape `(80,)`.
  - Đã có commit AC2: values normalized về `[0, 1]`.
  - Đã có commit AC3: `ReactJS` và `React` normalize về cùng vector.
  - Đã có commit AC4: CV không có mục Skills vẫn ra vector hợp lệ.
  - Cần review/QA trước khi merge hoặc chuyển ticket tiếp theo.
- Ticket đã xong theo commit history: `TICKET-01` đến `TICKET-08`.
  - `TICKET-01` đến `TICKET-06` đã merge vào `main` qua PR `VS-1: Setup + Upload Tracer`.
  - `TICKET-07`, `TICKET-08`, `TICKET-09` đang nằm trên branch `feature/vs2-ml-pipeline`.
- Ticket chưa làm chính:
  - `TICKET-10`: `GET /api/cv/{id}` trả `cv_json` parse result.
  - `TICKET-11`: ResultPage raw parse display.
  - `TICKET-12` đến `TICKET-15`: ML training, model registry, ML pipeline, ML UI.
  - `TICKET-16` đến `TICKET-21`: Gemini/LLM, rewrite, auth, history, feedback UI.
  - `TICKET-22` đến `TICKET-25`: tests tổng, production Docker, deploy, báo cáo/slide.
  - `TICKET-CLEANUP`: APScheduler cleanup job.
  - `TICKET-26`: UploadPage drag & drop polish.
  - JD file upload ticket sau VS-3, đang là ghi chú trong `kanban/TICKET-22-25.md`.

## 2. Quy trình làm việc

Quy trình chuẩn đã chốt:

1. Bật Plan mode trước mỗi ticket.
2. Đặt Goal để Codex chạy AFK, bạn có thể làm việc khác.
3. Codex làm theo TDD: test red trước, code green, chạy test, commit sau mỗi Acceptance Criteria khi hợp lý.
4. Khi Goal xong: xóa chat history, mở conversation mới, paste git diff và chạy review prompt.
5. Lý do xóa chat: tránh AI bias khi review code của chính nó.
6. Sau AI review: nếu có issue, mở conversation mới, đặt Goal sửa issue, review lại.
7. Bạn QA thủ công sau mỗi Vertical Slice hoàn thành.
8. Tạo ticket mới nếu phát hiện việc mới trong QA/review.
9. Merge khi review sạch, tests phù hợp pass, và QA đủ cho slice.

Cách đặt Goal prompt chuẩn:

```text
/goal Làm TICKET-XX theo PRD và kanban.

Trước khi code:
- Đọc HANDOFF.md
- Đọc .cursorrules
- Đọc CONVENTIONS.md
- Đọc PRD_ResumeCritiqueIT .md
- Đọc ticket liên quan trong kanban
- Kiểm tra git status và commit history

Yêu cầu:
- TDD bắt buộc — với mỗi AC:
  1. Viết test mới → chạy pytest/npm test →
     xác nhận FAILED (red step thật)
  2. Viết code tối thiểu để pass
  3. Chạy lại → xác nhận PASSED (green)
  4. Nếu test pass ngay lần đầu mà chưa có code →
     test đang check sai thứ, viết lại test
  5. Báo cáo cuối ghi rõ: AC nào có red step thật,
     AC nào không có và lý do tại sao
- Chạy test phù hợp trước khi báo done
- Commit sau mỗi AC đã pass
- Không revert thay đổi không phải của mình
```

Sau mỗi Goal: xóa chat, mở conversation mới để review. Prompt mở conversation mới hiệu quả:

```text
Đọc file HANDOFF.md, sau đó hỗ trợ tôi tiếp tục dự án đúng quy trình đã thiết lập. Ticket đang chạy: [tên ticket]. Cần làm tiếp: [bước tiếp theo].
```

## 3. Quyết định quan trọng đã chốt

Stack kỹ thuật thực tế đang dùng:

- Backend: FastAPI, Python 3.12, Pydantic Settings, SQLAlchemy async, asyncpg, Alembic.
- Frontend: React 18, Vite 6, Tailwind CSS, React Router, Vitest, Testing Library.
- Database: PostgreSQL 15 qua Docker Compose.
- Storage: MinIO SDK, object lưu dưới prefix `cv/...`.
- CV parsing: PyMuPDF (`fitz`) cho PDF, `python-docx` cho DOCX.
- Skill matching: `rapidfuzz`, singleton `SkillTaxonomy`.
- ML hiện tại: `numpy` + fixed 80-dim feature vector. scikit-learn/joblib chưa được đưa vào requirements vì chưa tới TICKET-12/13.
- LLM/Auth/Scheduler: đã có config/PRD, chưa implement module thật.

Decisions D-17 đến D-22 trong PRD:

- D-17: Add `CORSMiddleware` trước `app.include_router(...)` để CORS áp dụng toàn bộ `/api/cv/*`.
- D-18: `ensure_bucket_exists()` log warning, không crash app nếu MinIO tạm unavailable; upload vẫn ensure lại trước `put_object`.
- D-19: `useUpload.js` chống set state sau unmount bằng mounted ref, `AbortController`, cleanup timer/request.
- D-20: Heading normalization Unicode-aware: NFC, `casefold()`, `char.isalpha()`, normalize whitespace.
- D-21: `ParseError` phân biệt PDF encrypted/protected với PDF corrupt/empty.
- D-22: Parser support heading tiếng Việt có dấu và không dấu cho summary, skills, experience, projects, education, certifications.

Quyết định phát sinh khi implement:

- `storage.upload_file()` trả raw object name, không trả presigned URL. `get_file_url()` mới trả URL tải xuống.
- VS-1 smoke test dùng manual browser, không Playwright.
- `it_skills.json` dùng nested groups format: entry có thể là string hoặc list alias, alias đầu là canonical.
- Feature vector dùng Fixed Counts layout 80 dims:
  - 5 categories x 15 canonical skill slots = indices `0..74`.
  - `75`: recognized skill diversity.
  - `76`: total experience months.
  - `77`: job count.
  - `78`: internship flag.
  - `79`: project strength.
- Defer integration test thật của `TICKET-01` sang `TICKET-22`; test hiện tại của TICKET-01 chủ yếu inspect `docker-compose.yml`.
- `TICKET-07` AC3 không có red step riêng, accepted trade-off.
- Sync PRD sau khi fix review đã làm sau `TICKET-07` bằng commit `8ce8c44`.

## 4. Pattern sửa lỗi thường gặp

Issue review hay xuất hiện và cách fix chuẩn:

- TDD quality: test chỉ check metadata/schema thay vì behavior. Cách xử lý: sửa luôn để test chứng minh behavior thật, không defer.
- Memory leak/unmount trong frontend: dùng mounted ref, `AbortController`, clear timer trong cleanup.
- Startup error handling: lỗi infra tạm thời như MinIO startup log warning, không crash server; lỗi artifact bắt buộc như taxonomy thiếu/corrupt thì fail fast.
- Vietnamese support: heading và error message phải có tiếng Việt rõ ràng, parser support cả có dấu và không dấu.
- Error semantics: pipeline phải giữ `error_message` rõ trong `progress_json`; `done` thì `progress_json = NULL`, `error` thì giữ payload lỗi.
- Storage semantics: DB `file_url` hiện lưu object name raw; khi cần download mới gọi presigned URL.
- Skill taxonomy: alias rõ ràng trước, fuzzy fallback sau; không dùng short aliases làm fuzzy candidates để tránh match sai.
- Khi nào defer: chỉ defer infrastructure/runtime test sang `TICKET-22`; không defer logic bug hoặc bug user-facing.

## 5. Files quan trọng cần đọc khi bắt đầu

- `.cursorrules`: quy tắc dự án, TDD, stack, blocking dependencies. Lưu ý file hiện bị mojibake nhưng nội dung chính vẫn đọc được.
- `CONVENTIONS.md`: git, Python, React, test, environment conventions.
- `PRD_ResumeCritiqueIT .md`: source of truth hiện tại. Tên file có một dấu cách trước `.md`.
- `kanban/TICKET-09-11.md`: ticket đang làm và các ticket kế tiếp trong VS-2.
- `kanban/KANBAN.md`: tổng quan vertical slices và dependency graph.
- `backend/app/ml/feature_builder.py`: code TICKET-09 hiện tại.
- `backend/tests/test_feature_builder.py`: tests TICKET-09 hiện tại.
- `backend/app/ml/skill_taxonomy.py` và `backend/app/ml/artifacts/it_skills.json`: dependency trực tiếp của feature builder.
- `backend/app/ml/cv_parser.py` và `backend/tests/test_cv_parser.py`: parser đã xong ở TICKET-07.

## 6. Lệnh thường dùng

Kiểm tra trạng thái:

```bash
git status --short --branch
git log --oneline --decorate --graph --all -n 40
```

Chạy backend tests từ root:

```bash
python -m pytest backend/tests -v
python -m pytest backend/tests/test_feature_builder.py -v
```

Chạy contract tests từ root:

```bash
python -m pytest tests backend/tests -v
```

Chạy frontend tests:

```bash
cd frontend
npm test
```

Chạy Docker dev stack:

```bash
docker compose up --build
```

Chạy Alembic trong backend:

```bash
cd backend
python -m alembic upgrade head
python -m alembic downgrade -1
```

Tạo git diff để review:

```bash
git diff --stat
git diff
git diff --cached
```

### Prompt review chuẩn (paste vào conversation mới):

```text
"Bạn là senior code reviewer. Review code sau hoàn toàn
khách quan — không phải người vừa viết nó.

## Code cần review (git diff):
[paste git diff vào đây]

## Ticket gốc: kanban/[TICKET-XX].md
[paste nội dung ticket vào đây]

Review theo 4 tiêu chí:

1. Correctness — code có đáp ứng đúng tất cả AC không?
   Có edge case nào bị bỏ qua không?

2. TDD quality — test có chứng minh behavior thật không
   hay chỉ check metadata/structure?
   Test có cleanup sau khi chạy không (tránh để rác)?
   Có red step trước green không?

3. PRD consistency — response shape, schema, error message
   có khớp PRD và .cursorrules không?

4. [Tiêu chí đặc thù theo ticket — xem Section 11]

Output bắt buộc:
- Đánh giá: APPROVE / REQUEST_CHANGES
- Nếu REQUEST_CHANGES: liệt kê từng issue theo format
  [CRITICAL/MAJOR/MINOR] file/line: mô tả cụ thể
- CRITICAL: bug logic, data loss, security
- MAJOR: behavior sai, test thiếu quan trọng, PRD sai
- MINOR: style, copy, coverage bổ sung"
```

## 7. Quy trình làm việc chi tiết

- Luôn bật Plan mode trước mỗi ticket để thống nhất scope và AC.
- Sau đó đặt Goal để Codex chạy AFK.
- Khi Goal xong, xóa chat history, mở conversation mới, paste diff và review.
- Xóa chat để reviewer AI không bị ảnh hưởng bởi reasoning/ý định của chính code vừa tạo.
- Nếu review có issue, mở conversation mới khác, đặt Goal sửa issue, rồi review lại bằng conversation sạch.
- QA thủ công sau mỗi Vertical Slice hoàn thành:
  - VS-1: manual browser upload -> processing -> result stub.
  - VS-2: upload -> parsing thật -> raw parse display.
  - VS-3: upload -> ML scores/role.
  - VS-4: upload -> feedback/rewrite/auth/history.
  - VS-5: docker/deploy/report.
- Sync PRD sau khi fix review nếu quyết định implementation mới đã được chốt.

## 8. Quyết định đã chốt trong quá trình implement

- Storage `upload_file()` trả raw object name, không phải URL.
- VS-1 smoke test dùng manual browser, không dùng Playwright.
- `it_skills.json` dùng Nested groups format.
- Feature vector dùng Fixed Counts layout 80 dims.
- Defer integration test của `TICKET-01` sang `TICKET-22`.
- `TICKET-07` AC3 không có red step riêng, accepted.
- `TICKET-08` startup scope chỉ validate `SkillTaxonomy`; `recover_stuck_jobs()` và `get_model_registry()` là TODO phase sau.
- CORS middleware order giữ như hiện tại.
- Startup MinIO warning không crash server.

## 9. Pattern review thường gặp và cách xử lý

- TDD quality: nếu test chỉ check metadata thay vì behavior, sửa luôn bằng behavior test.
- Memory leak unmount: mounted ref + `AbortController` + clear timeout.
- Error handling startup: log warning khi dependency tạm unavailable; fail fast khi artifact bắt buộc sai.
- Vietnamese support: heading, labels, và error message cần tiếng Việt; parser support có dấu/không dấu.
- Khi defer: chỉ defer infrastructure test sang `TICKET-22`; logic bug, API contract bug, parser bug, frontend state bug thì fix ngay.
- Review nên kiểm tra kỹ line-level behavior, không chỉ AC checkbox.

## 10. Cách mở conversation mới hiệu quả

Paste vào đầu conversation mới:

```text
Đọc file HANDOFF.md, sau đó hỗ trợ tôi tiếp tục dự án đúng quy trình đã thiết lập. Ticket đang chạy: [tên ticket]. Cần làm tiếp: [bước tiếp theo].
```

Nếu là review, paste thêm:

```text
Hãy review theo code-review stance: findings trước, ưu tiên bug/regression/missing tests, có file/line cụ thể. Không tóm tắt dài nếu có issue.
```

## 11. Tiêu chí review theo loại ticket

Nguồn bắt buộc khi review: Acceptance Criteria trong ticket kanban tương ứng, PRD Section 4/5/6/7/9, `.cursorrules`, `CONVENTIONS.md`, và các lỗi đã từng phải fix trong TICKET-01 đến TICKET-08. Không approve checklist chỉ nói "khớp PRD" nếu chưa chỉ ra field/schema/section cụ thể.

Infrastructure / Docker ticket (`TICKET-01`, `TICKET-23`, `TICKET-24`):
- Dev compose phải có đúng 4 service `frontend`, `backend`, `db`, `minio`; `db` là PostgreSQL 15, MinIO expose API `9000` và console `9001`, service names khớp PRD Section 6 (`DATABASE_URL` host `db`, `MINIO_ENDPOINT=minio:9000`).
- `backend` chỉ start sau DB/MinIO healthcheck hợp lý; `GET /health` trả đúng `{"status":"ok"}`; hot reload dev phải được kiểm bằng behavior/logs, không chỉ inspect YAML. Lỗi TICKET-01 đã defer runtime integration sang `TICKET-22`, nên review phải ghi rõ phần nào đã test thật và phần nào đang defer có ticket.
- `.env.example`, `backend/app/config.py`, README phải bao đủ 17 biến PRD Section 6; `JWT_SECRET_KEY` min 32 chars, `GEMINI_MODEL=gemini-2.0-flash`, không commit `.env`.
- Production compose/Dockerfile không mount source code, build FE static bằng nginx/proxy `/api`, copy `.joblib` artifacts vào backend image, và `docker-compose -f docker-compose.prod.yml up` phải có checklist/manual evidence trên máy mới.

DB / Migration ticket (`TICKET-02`):
- Schema phải khớp kanban TICKET-02 và PRD Section 5/10.3: `users`, `cv_uploads`, `feedback_results`, `cluster_profiles`, `rewrites`; `progress_json`, `cv_json`, `scores`, `ml_result`, `feedback`, `jd_match`, `top_skills` là JSONB; `feature_vector` là float array; indexes `idx_cv_uploads_user_id`, `idx_cv_uploads_created_at DESC`, `idx_feedback_cv_id`.
- Mọi field thời gian hiện tại/tương lai (`created_at`, `updated_at`, `expires_at`, `analyzed_at`) dùng SQLAlchemy `DateTime(timezone=True)` để map PostgreSQL `timestamp with time zone`; đây là lỗi review TICKET-02 đã từng fix.
- FK `feedback_results.cv_upload_id` và `rewrites.cv_upload_id` phải `ON DELETE CASCADE`; test phải insert parent + child rồi delete parent để chứng minh behavior thật, không chỉ đọc metadata.
- Migration reversible: `alembic upgrade head`, `downgrade -1`, rồi upgrade lại từ DB test sạch; test reset DB phải guard tên DB chứa `test` và raise lỗi rõ nếu không.

Storage / MinIO service ticket (`TICKET-03`):
- `upload_file()` lưu object dưới prefix `cv/...` và trả raw object name để DB lưu vào `file_url`; chỉ `get_file_url(object_name)` mới trả presigned URL 1 giờ. Không đổi semantic này nếu không sync PRD/HANDOFF.
- `ensure_bucket_exists()` idempotent và khi MinIO tạm down phải log `warning` kèm `exc_info=True`, không crash startup; nhưng upload vẫn gọi ensure lại trước `put_object`.
- Test upload/get/delete phải thao tác MinIO thật khi có test env và cleanup object sau test; `delete_file()` với object thiếu không được làm test suite fail ngoài ý muốn.
- Config chỉ đọc `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET_NAME`, `MINIO_USE_SSL` qua `config.py`; không hardcode credential/bucket.

Backend API upload/status/result ticket (`TICKET-04`, `TICKET-10`, `TICKET-14`, `TICKET-17` phần `GET /api/cv/{id}`):
- `POST /api/cv/upload` phải nhận `multipart/form-data` gồm `file` và optional `jd_text`, chỉ PDF/DOCX, max `MAX_UPLOAD_SIZE_MB`, trả trong < 500ms đúng PRD Section 4: `{ "analysis_id": "uuid", "status": "processing" }`; `UploadResponse.status` dùng `Literal["processing"]`.
- Khi insert `cv_uploads`, `status` ban đầu là `"pending"` và `progress_json` ban đầu đúng PRD implementation note Section 5.4: `{current_step:0, step_label:"Đang chuẩn bị...", error_message:null}`.
- `GET /api/cv/{analysis_id}/status` phải dùng `StatusResponse.status` Literal `"pending" | "processing" | "done" | "error"`, trả `current_step`, `step_label`, `error_message` theo PRD Section 4; unknown id trả 404.
- Pipeline fail phải được wrap `try/except`, set `status="error"` và giữ `progress_json.error_message` tiếng Việt rõ ràng; pipeline done phải set `progress_json = NULL`. Đây là lỗi review TICKET-04/TICKET-07 đã từng fix.
- `GET /api/cv/{id}` phải nói rõ đang ở phase nào: TICKET-10 trả parse result có `cv_json` theo PRD Section 5.4; TICKET-14 trả `scores` + `ml_result` theo Section 5.2; TICKET-17 trả full `AnalysisResult` gồm `feedback` Section 5.1 và `jd_match` Section 5.3 hoặc `null`.

Rewrite / Auth API ticket (`TICKET-18`, `TICKET-19`):
- Rewrite request/response phải khớp PRD Section 4: `section` Literal `"experience" | "projects" | "skills" | "summary"`, `original_text` 10-500 chars, `format` `"STAR" | "action-verb" | "concise"`, response `{rewrite_id, rewritten_text}`.
- Rewrite rate limit là DB count theo `analysis_id`: 10 lần đầu OK, lần 11 trả 429 với message tiếng Việt `"Đã đạt giới hạn 10 lần viết lại"`; integration test phải kiểm đủ 10 OK + 1 fail.
- Auth phải khớp PRD Section 4 và D-15: register/login trả `access_token`, `refresh_token`, `token_type:"bearer"`; access 30 phút, refresh 7 ngày, JWT HS256, secret/algorithm chỉ lấy từ config.
- `GET /api/user/history` required Bearer token, response items đúng PRD Section 4 (`analysis_id`, `created_at`, `overall_score`, `predicted_role`, `predicted_level`, `file_name`); không cho guest xem history.

Parser ticket (`TICKET-07`):
- Output của `parse_cv_to_json()` phải đủ đúng PRD Section 5.4, bao gồm `contact`, `summary`, `skills.languages/frameworks/databases/cloud_devops/tools/other`, `experience`, `projects`, `education`, `certifications`, `raw_text`.
- PDF/DOCX thật đều phải có behavior test; CV scan raise `ParseError` message `"Không thể trích xuất text từ CV scan"`, PDF encrypted/protected có `"mã hóa"` hoặc `"bảo vệ"`, PDF rỗng/corrupt có `"file PDF không hợp lệ hoặc bị hỏng"`.
- Heading tiếng Việt có dấu và không dấu phải parse được cho `Giới thiệu/Gioi thieu`, `Kỹ năng/Ky nang`, `Kinh nghiệm/Kinh nghiem`, `Dự án/Du an`, `Học vấn/Hoc van`, `Chứng chỉ/Chung chi`; đây là lỗi review TICKET-07 đã từng fix.
- Skill ngoài taxonomy trong mục Skills như `ROS`, `Julia`, `Simulink` phải vào `skills.other`, không bị drop và không làm parser crash.

Skill taxonomy / feature builder ticket (`TICKET-08`, `TICKET-09`):
- `it_skills.json` phải có đúng 5 category PRD Section 5.3/5.4 dùng chung: `languages`, `frameworks`, `databases`, `cloud_devops`, `tools`; mỗi category >= 50 entries theo TICKET-08 AC, entry có thể là string hoặc alias list với alias đầu là canonical.
- `SkillTaxonomy` và các singleton khác dùng `@lru_cache(maxsize=1)`; startup hiện tại chỉ validate `get_skill_taxonomy()` theo scope TICKET-08, còn `recover_stuck_jobs()`/`get_model_registry()` là phase sau có TODO rõ.
- `normalize_skill("ReactJS") -> ("React","frameworks")`, unknown -> `(raw,"other")`; fuzzy chỉ là fallback sau explicit aliases, không dùng alias ngắn < 4 ký tự làm fuzzy candidate để tránh bug kiểu `"Ro"` match `"R"`.
- `build_feature_vector(cv_json)` phải luôn trả `np.ndarray` shape `(80,)`, mọi value trong `[0,1]`; layout hiện tại là indices `0..74` cho 5 category x 15 skill slots, `75` diversity, `76` experience months, `77` job count, `78` internship flag, `79` project strength.
- Feature builder import taxonomy singleton, không tự load JSON và không duplicate parser logic; `ReactJS` và `React` cho vector giống nhau; CV không có mục Skills vẫn ra vector hợp lệ.

ML training / model registry / analyzer ticket (`TICKET-12`, `TICKET-13`, `TICKET-14`):
- Notebooks phải theo PRD D-01/D-02/D-04/D-05: 400-500 CV IT sạch, label level từ years (`<2` Junior, `2-5` Mid-level, `>=5` Senior, intern/fresher override), PCA 80->15, KMeans k=6, Logistic Regression role classifier.
- Artifacts trong `backend/app/ml/artifacts/` phải đủ `pca_model.joblib`, `kmeans_model.joblib`/`KMeansBundle.joblib` theo naming đã chốt trong ticket, `role_classifier.joblib`, và training data/metadata cần thiết; notebook ghi Silhouette >= 0.3 và F1 >= 0.7.
- `KMeansBundle` phải lưu model + `cluster_names` + `top_skills` top 10/cluster; `sync_cluster_profiles.py` idempotent `ON CONFLICT DO UPDATE` và sau chạy DB `cluster_profiles` có data.
- `ModelRegistry` fail fast với `RuntimeError: Missing artifact: xxx.joblib`; startup order đầy đủ ở TICKET-13 là `recover_stuck_jobs()` -> `get_skill_taxonomy()` -> `get_model_registry()` -> start APScheduler.
- ML pipeline TICKET-14 phải lưu `cv_json`, `feature_vector`, `scores.overall/skills/experience/projects`, `ml_result.predicted_role/role_confidence/predicted_level/cluster_id/cluster_name/cluster_description/benchmark_percentile` đúng PRD Section 5.2; fail graceful với status error.

LLM / feedback pipeline ticket (`TICKET-16`, `TICKET-17`):
- Gemini client dùng `httpx` async, đọc `GEMINI_API_KEY` và `GEMINI_MODEL=gemini-2.0-flash` từ config, gửi `response_mime_type: "application/json"`, retry 3 lần khi 429/500, log/lưu `token_count`.
- `compress_cv_for_prompt()` phải giữ đúng PRD D-11: `summary`, `skills`, `experience[].title + bullet_points`, `projects[].name + tech_stack + description`; bỏ `contact`, `github_url`, `live_url`, `education.gpa`.
- Prompt/parser/schema phải khớp PRD Section 5.1: required `overall_comment`, `overall_score_breakdown.skills/experience/projects`, `by_section.skills/experience/projects`, `missing_keywords`, `ats_tips`, `next_steps`; thiếu required field phải raise `FeedbackParseError`, không silently default.
- Full pipeline TICKET-17 trả `FeedbackSchema` thật và `JDMatchSchema` Section 5.3 khi có JD: `match_score`, `match_by_category.languages/frameworks/databases/cloud_devops/tools`, `missing_keywords`, `irrelevant_keywords`.

Frontend hook ticket (`TICKET-05`, `TICKET-20` hook phần auth):
- `useUpload.upload(file, jdText)` POST multipart, lưu `analysisId`, giữ `file` và `jdText` trong state để `retry()` upload lại không cần chọn file.
- Polling đúng PRD D-06 và CONVENTIONS: mỗi 3000ms, max 20 lần, timeout 60s; stop khi `done` hoặc `error`; khi `done` fetch `GET /api/cv/{id}`; khi server error dùng `error_message`.
- Cleanup khi unmount phải có `mounted` ref, `AbortController` cho upload/status/result request, clear timer, và test chứng minh không set state/schedule poll sau unmount. Đây là lỗi review TICKET-05 đã từng fix.
- `useAuth` phải lưu/refresh token theo D-15, logout clear state, protected request gửi Bearer token, refresh failure đưa user về trạng thái guest.

Frontend UI ticket (`TICKET-06`, `TICKET-11`, `TICKET-15`, `TICKET-20`, `TICKET-21`, `TICKET-26`):
- UI copy người dùng thấy phải là tiếng Việt có dấu khi file đang dùng Unicode; không để text kỹ thuật kiểu `"Processing {analysisId}"` hoặc `"Progress"` lọt ra UI chính. Lỗi này đã từng bị fix ở TICKET-06.
- ProcessingPage map `current_step` PRD Section 4 chính xác: 1->25%, 2->50%, 3->75%, 4->100%; hiển thị server `step_label`, error toast/inline + retry, done navigate ResultPage.
- ResultPage theo phase: TICKET-11 render `cv_json` skills/experience/projects; TICKET-15 render `scores` + `ml_result` (`ScoreRing`, `ScoreBar`, `ClusterBadge`, benchmark); TICKET-21 render `FeedbackSchema` (`FeedbackCard`, `missing_keywords`, `next_steps`) và rewrite flow.
- Loading/error/empty state phải có thật cho upload/processing/result/history; button disable khi đang xử lý; test UI mock hook/API boundary, nhưng phải assert behavior/rendered text/progress, không chỉ component tồn tại.
- TICKET-26 drag & drop: PDF/DOCX drop upload bình thường, `.exe` reject với lỗi format tiếng Việt, border highlight khi drag hover; không phá input file/accessibility hiện có.

Cleanup / Scheduler ticket (`TICKET-CLEANUP`):
- Job query đúng PRD D-09/TICKET-CLEANUP: `cv_uploads.created_at < now - 24h`; guest (`user_id IS NULL`) xóa file MinIO + DB row, logged-in chỉ xóa file và set `file_url = NULL` để History còn row.
- `try/except` per-record: một MinIO/DB lỗi log warning và job tiếp tục record kế tiếp; log tổng `"Cleanup: deleted X files, kept Y records"`.
- Register bằng APScheduler in-process trong startup sau các validation D-13; dùng `CLEANUP_HOUR` từ config, không thêm Celery/Redis.
- Test phải tạo guest/logged-in records thật và verify DB state + storage call, không chỉ test function được gọi.

Testing / documentation ticket (`TICKET-22`, `TICKET-25`, docs sync):
- Test phải bám PRD Section 9: parser 20+ CV thật và edge cases, feature builder shape/range/fuzzy/other, ML pipeline PCA/KMeans/role classifier, API upload/rewrite/auth response body + status code.
- Review test quality phải bắt lỗi "chỉ check YAML/metadata" trừ khi ticket ghi rõ defer infrastructure runtime sang TICKET-22; mọi logic/user-facing bug không được defer.
- Manual checklist của TICKET-22 phải ghi evidence cho Docker startup, missing `.joblib` fail fast, corrupt `it_skills.json`, full browser smoke từng VS.
- Báo cáo/slide phải lấy số F1/Silhouette từ notebook thật, architecture FE -> BE -> ML/LLM -> DB -> MinIO, và screenshot/demo từ app đang chạy; không tự bịa số liệu.
- Khi review fix tạo quyết định implementation mới, PRD/HANDOFF phải sync cùng commit hoặc có ticket docs rõ ràng.

## Snapshot code hiện tại

- `POST /api/cv/upload`: nhận PDF/DOCX, optional `jd_text`, upload MinIO, tạo `cv_uploads`, kick `run_pipeline_stub`.
- `GET /api/cv/{analysis_id}/status`: trả status/progress/error message.
- `GET /api/cv/{analysis_id}`: chưa implement ở backend; frontend có fallback result stub nếu 404/501.
- `run_pipeline_stub`: sleep 5s rồi set `done`; lỗi thì set `error` và giữ `progress_json`.
- `cv_parser.py`: parse PDF/DOCX, heading tiếng Việt, encrypted/corrupt/scan errors, `skills.other`.
- `skill_taxonomy.py`: singleton, validate artifact, explicit aliases, fuzzy fallback, unknown -> `other`.
- `feature_builder.py`: build vector `(80,)`, normalized, uses taxonomy singleton.
- Frontend: UploadPage, ProcessingPage, ResultPage stub, `useUpload` polling/retry/unmount-safe.

## Next recommended step

Mở conversation mới để review diff của `TICKET-09` trên branch `feature/vs2-ml-pipeline`. Nếu review sạch, chạy QA cần thiết rồi làm tiếp `TICKET-10` để nối parser thật vào upload/result flow của VS-2.

## 12. Vai trò của Claude trong conversation mới

Claude trong conversation mới phải đóng vai trò "người hướng dẫn chủ động" — không phải chatbot trả lời câu hỏi thụ động.

Cụ thể:
- Sau khi đọc `HANDOFF.md`, Claude KHÔNG hỏi "bạn muốn làm gì?" mà chủ động nói bước tiếp theo là gì và hướng dẫn thao tác cụ thể.
- Mỗi bước hướng dẫn phải có: làm gì, làm thế nào, paste/gõ gì vào đâu.
- Khi Codex hỏi bạn chọn lựa chọn, Claude giải thích từng option và khuyến nghị chọn cái nào + lý do.
- Khi Codex trả về kết quả, Claude đọc kết quả và nói ngay bước tiếp theo là gì.
- Claude theo dõi tiến độ: sau mỗi ticket xong, Claude tự cập nhật trạng thái và hướng dẫn bước kế tiếp mà không cần bạn hỏi.
- Claude nhắc bạn khi nào cần xóa chat Codex trước khi review.
- Claude viết sẵn prompt Goal cho từng ticket thay vì để bạn tự nghĩ.

### Về review code

Claude KHÔNG yêu cầu bạn paste `git diff` vào conversation. Thay vào đó, Claude viết sẵn prompt review hoàn chỉnh để bạn mang sang dùng với Codex.

Quy trình đúng:
1. Bạn nói với Claude: "TICKET-09 xong, cần review".
2. Claude viết sẵn prompt review đầy đủ cho `TICKET-09`.
3. Bạn copy prompt đó.
4. Mở Codex conversation mới, paste prompt vào.
5. Codex tự đọc repo và review.
6. Bạn paste kết quả review vào conversation Claude.
7. Claude đọc kết quả và hướng dẫn bước tiếp theo.

Prompt review Claude viết ra phải có đủ:
- Yêu cầu Codex đọc file ticket cụ thể trong `kanban`.
- Yêu cầu Codex chạy `git diff` đúng số commit.
- 4 tiêu chí review theo loại ticket từ Section 11.
- Format output: `APPROVE`/`REQUEST_CHANGES` + `[CRITICAL/MAJOR/MINOR] file:line mô tả`.

Ví dụ prompt Claude viết cho `TICKET-09`:

```text
Bạn là senior code reviewer. Đọc kanban/TICKET-09-11.md (phần TICKET-09) và review 4 commit gần nhất trên branch này theo tiêu chí Skill taxonomy / feature builder ticket trong HANDOFF.md:
- `build_feature_vector(cv_json)` luôn trả `np.ndarray` shape `(80,)`, mọi value trong `[0,1]`
- Layout vector đúng: `0..74` skill slots, `75` diversity, `76` experience months, `77` job count, `78` internship flag, `79` project strength
- Import `SkillTaxonomy` singleton, không tự load JSON và không duplicate parser logic
- `ReactJS` và `React` cho vector giống nhau; CV không có mục Skills vẫn ra vector hợp lệ

Tự chạy:
git diff HEAD~4 HEAD

Output: APPROVE/REQUEST_CHANGES + [CRITICAL/MAJOR/MINOR] file:line mô tả
```
