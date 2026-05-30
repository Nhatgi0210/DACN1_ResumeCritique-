# TICKET-16 — Gemini client + prompts.py + parser.py

**Slice:** VS-4  
**Layer:** Backend / LLM  
**Blocks:** TICKET-17  
**Blocked by:** TICKET-09 (cần cv_json schema), TICKET-01 (môi trường)

## Mô tả

Tất cả LLM infrastructure. Có thể làm song song hoàn toàn với TICKET-19 (JWT).

## Việc cần làm

**llm/client.py:**
- [ ] Async Gemini client dùng `httpx`
- [ ] `generate_feedback(prompt: str) -> dict` — gọi Gemini API với `response_mime_type: "application/json"`
- [ ] Exponential backoff: retry 3 lần khi 429/500
- [ ] Log `token_count` từ response metadata
- [ ] Đọc `GEMINI_API_KEY`, `GEMINI_MODEL` từ config

**llm/prompts.py:**
- [ ] `compress_cv_for_prompt(cv_json) -> dict` — giữ: summary, skills, experience[].title+bullet_points, projects[].name+tech_stack+description. Bỏ: contact, github_url, live_url, education.gpa
- [ ] `build_prompt(compressed_cv, jd_text=None) -> str` — system + user prompt
- [ ] System prompt phải include `FeedbackSchema` (Section 5.1 PRD) và yêu cầu JSON output
- [ ] JD context injection nếu `jd_text` không None

**llm/parser.py:**
- [ ] `validate_feedback_schema(raw_dict) -> FeedbackSchema` — Pydantic validation
- [ ] Log warning nếu optional fields thiếu
- [ ] Raise `FeedbackParseError` nếu required fields thiếu

**schemas/feedback.py:**
- [ ] Pydantic model `FeedbackSchema` theo đúng Section 5.1 PRD

## Acceptance Criteria

- [ ] Manual test với Postman: gọi Gemini với CV mẫu → trả valid `FeedbackSchema` JSON
- [ ] `validate_feedback_schema()` raise nếu thiếu `overall_comment`
- [ ] Retry hoạt động khi simulate 429

---

# TICKET-17 — cv_analyzer.py — full pipeline (ML + LLM)

**Slice:** VS-4  
**Layer:** Backend / Service  
**Blocks:** TICKET-18, TICKET-21  
**Blocked by:** TICKET-14, TICKET-16

## Mô tả

Nâng cấp cv_analyzer để chạy full 4-step pipeline thực sự.

## Việc cần làm

- [ ] Thay LLM stub bằng call thực: `generate_feedback(build_prompt(compress_cv_for_prompt(cv_json), jd_text))`
- [ ] Validate output với `validate_feedback_schema()`
- [ ] Lưu `FeedbackSchema` + `token_count` vào `feedback_results`
- [ ] Tính `JDMatchSchema` nếu có `jd_text` (cosine similarity giữa feature vectors của CV và JD)
- [ ] `GET /api/cv/{id}` trả full `AnalysisResult` bao gồm `feedback` và `jd_match`
- [ ] Progress step 4: "Đang sinh nhận xét từ AI..."

## Acceptance Criteria

- [ ] Upload CV → full `AnalysisResult` với `feedback` thực từ Gemini
- [ ] `token_count` được lưu vào DB
- [ ] Upload CV + JD → `jd_match` có `match_score` + `missing_keywords`
- [ ] VS-4 partial test: full analysis JSON hiển thị được (chưa cần UI đẹp)

---

# TICKET-18 — POST /api/cv/{id}/rewrite endpoint

**Slice:** VS-4  
**Layer:** Backend API  
**Blocks:** TICKET-21  
**Blocked by:** TICKET-17

## Mô tả

Endpoint viết lại bullet point theo chuẩn STAR/action-verb/concise.

## Việc cần làm

- [ ] `POST /api/cv/{analysis_id}/rewrite` — synchronous
- [ ] Validate `RewriteRequest`: section Literal, original_text 10–500 chars
- [ ] Rate limit: count rewrites trong bảng `rewrites` cho `analysis_id` → 429 nếu ≥ 10
- [ ] Gọi Gemini với prompt rewrite theo `format` (STAR/action-verb/concise)
- [ ] Lưu vào bảng `rewrites`, trả `{rewrite_id, rewritten_text}`
- [ ] Response < 5s

## Acceptance Criteria

- [ ] 200 với `rewritten_text` cải thiện rõ rệt
- [ ] Lần thứ 11 → 429 "Đã đạt giới hạn 10 lần viết lại"
- [ ] 400 nếu `original_text` rỗng hoặc > 500 chars
- [ ] Integration test: test rate limit (10 lần OK, lần 11 → 429)

---

# TICKET-19 — JWT auth BE (register/login/refresh)

**Slice:** VS-4  
**Layer:** Backend API  
**Blocks:** TICKET-20  
**Blocked by:** TICKET-02 (cần bảng users)

## Mô tả

Full JWT auth flow. Hoàn toàn độc lập với TICKET-16/17 — có thể làm song song.

## Việc cần làm

- [ ] `POST /api/auth/register`: hash password với `bcrypt`, tạo user, trả tokens
- [ ] `POST /api/auth/login`: verify password, trả `{access_token, refresh_token, token_type}`
- [ ] `POST /api/auth/refresh`: verify refresh token, trả access token mới
- [ ] `get_current_user` dependency: validate Bearer token
- [ ] `get_optional_user` dependency: trả user nếu có token, None nếu không
- [ ] Access token: 30 phút (`ACCESS_TOKEN_EXPIRE_MINUTES`)
- [ ] Refresh token: 7 ngày (`REFRESH_TOKEN_EXPIRE_DAYS`)
- [ ] Dùng `JWT_SECRET_KEY`, `JWT_ALGORITHM` từ config

## Acceptance Criteria

- [ ] Register → login → nhận tokens → gọi protected endpoint thành công
- [ ] Access token hết hạn → 401
- [ ] Refresh token → access token mới
- [ ] `GET /api/user/history` với Bearer token → trả history list

---

# TICKET-20 — useAuth.js + HistoryPage FE

**Slice:** VS-4  
**Layer:** Frontend  
**Blocks:** —  
**Blocked by:** TICKET-19

## Mô tả

Auth flow FE và trang lịch sử phân tích.

## Việc cần làm

- [ ] `hooks/useAuth.js`: store tokens, auto-refresh trước khi expired, logout
- [ ] `LoginPage.jsx` + `RegisterPage.jsx`: form email/password
- [ ] `HistoryPage.jsx`:
  - Chưa login → empty state "Đăng nhập để xem lịch sử"
  - Đã login → list `HistoryItem[]`: date, overall_score, predicted_role, file_name
  - Click item → navigate sang ResultPage với analysis đó

## Acceptance Criteria

- [ ] Register → login → xem history (ban đầu empty)
- [ ] Sau vài lần upload → history hiển thị đúng entries
- [ ] Logout → history trở về empty state

---

# TICKET-21 — FeedbackCard + KeywordTags + RewriteModal FE

**Slice:** VS-4  
**Layer:** Frontend UI  
**Blocks:** — (VS-4 endpoint)  
**Blocked by:** TICKET-17, TICKET-18

## Mô tả

Components hiển thị LLM feedback. Sau ticket này, VS-4 hoàn thành — user thấy full analysis.

## Việc cần làm

- [ ] `FeedbackCard`: collapse/expand per section (Skills/Experience/Projects), hiển thị comment + strengths + improvements
- [ ] `KeywordTags`: render `missing_keywords` màu đỏ, keywords có màu xanh, yếu màu vàng
- [ ] `RewriteModal`: input original text + chọn format (STAR/action-verb/concise) + gọi `/rewrite` → hiển thị original vs improved side-by-side
- [ ] Handle 429: toast "Đã đạt giới hạn 10 lần viết lại"
- [ ] `NextSteps` section: render `next_steps[]` từ FeedbackSchema
- [ ] Nâng cấp ResultPage: integrate FeedbackCard + KeywordTags + RewriteModal

## Acceptance Criteria

- [ ] Upload CV → thấy FeedbackCard với nhận xét thực từ Gemini
- [ ] Click "Viết lại" trên một bullet point → RewriteModal mở, nhận kết quả < 5s
- [ ] VS-4 smoke test: toàn bộ user flow từ upload đến xem feedback + thử rewrite
