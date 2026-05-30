# TICKET-02 — DB schema + migrations

**Slice:** VS-1  
**Layer:** Database  
**Blocks:** TICKET-04, TICKET-10, TICKET-14  
**Blocked by:** TICKET-01

## Mô tả

Tạo toàn bộ schema DB và migration scripts. Phải hoàn thành trước khi bất kỳ endpoint nào cần đọc/ghi DB.

## Việc cần làm

- [ ] Setup Alembic trong `backend/app/db/`
- [ ] Tạo bảng `users`: `id`, `email`, `hashed_password`, `created_at`
- [ ] Tạo bảng `cv_uploads`:
  - `id` UUID PK
  - `user_id` UUID FK nullable (NULL = guest)
  - `file_name` VARCHAR
  - `file_url` VARCHAR nullable
  - `status` VARCHAR (pending/processing/done/error)
  - `progress_json` JSONB NULL
  - `cv_json` JSONB NULL
  - `feature_vector` FLOAT[] NULL
  - `llm_model` VARCHAR DEFAULT 'gemini-2.0-flash'
  - `created_at` TIMESTAMPTZ DEFAULT NOW()
- [ ] Tạo bảng `feedback_results`:
  - `id` UUID PK
  - `cv_upload_id` UUID FK → `cv_uploads.id` CASCADE DELETE
  - `scores` JSONB
  - `ml_result` JSONB
  - `feedback` JSONB
  - `jd_match` JSONB NULL
  - `token_count` INT NULL
  - `created_at` TIMESTAMPTZ DEFAULT NOW()
- [ ] Tạo bảng `cluster_profiles`:
  - `cluster_id` INT PK
  - `cluster_name` VARCHAR
  - `cluster_description` TEXT
  - `top_skills` JSONB
- [ ] Tạo bảng `rewrites`:
  - `id` UUID PK
  - `cv_upload_id` UUID FK
  - `section` VARCHAR
  - `original_text` TEXT
  - `rewritten_text` TEXT
  - `created_at` TIMESTAMPTZ
- [ ] Indexes: `idx_cv_uploads_user_id`, `idx_cv_uploads_created_at DESC`, `idx_feedback_cv_id`
- [ ] SQLAlchemy async models cho tất cả bảng trên

## Acceptance Criteria

- [ ] `alembic upgrade head` chạy thành công từ đầu, không lỗi
- [ ] Tất cả bảng và indexes tồn tại trong DB sau migration
- [ ] `alembic downgrade -1` hoạt động (migration reversible)
