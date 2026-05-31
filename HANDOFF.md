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
- Làm TDD theo từng Acceptance Criteria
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

Backend API ticket:
- Correctness: request validation, response shape khớp PRD
- Error handling: pipeline fail → status="error",
  error_message rõ ràng
- Security: không hardcode secret, input sanitized
- DB: transaction đúng chỗ, không N+1 query

Backend ML ticket:
- Output shape và value range đúng spec
- Không duplicate logic từ parser/taxonomy
- Singleton pattern đúng (@lru_cache)
- Test dùng fixture thật, không mock toàn bộ

Backend Storage ticket:
- Cleanup test object sau khi chạy
- Idempotency: gọi 2 lần không crash
- Error khi service down: log warning, không crash

Frontend hook ticket:
- Cleanup khi unmount: mounted ref, AbortController,
  clear timer
- Retry giữ lại file trong state
- Polling: max polls, timeout, stop khi done/error

Frontend UI ticket:
- Vietnamese copy đúng
- Loading/error/empty state đủ 3 trạng thái
- Button disable khi đang xử lý
- Test mock useUpload, không gọi API thật

DB/Migration ticket:
- Behavior test thật (không chỉ check metadata)
- Cascade test: delete parent → child bị xóa
- Migration reversible: upgrade → downgrade → upgrade
- Guard test DB: từ chối nếu tên không chứa "test"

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
Bạn là senior code reviewer. Đọc kanban/TICKET-09-11.md (phần TICKET-09) và review 4 commit gần nhất trên branch này theo tiêu chí Backend ML ticket trong HANDOFF.md:
- Output shape và value range đúng spec (80,) và [0,1]
- Không duplicate logic từ parser/taxonomy
- Singleton pattern đúng
- Test dùng fixture thật, không mock toàn bộ

Tự chạy:
git diff HEAD~4 HEAD

Output: APPROVE/REQUEST_CHANGES + [CRITICAL/MAJOR/MINOR] file:line mô tả
```
