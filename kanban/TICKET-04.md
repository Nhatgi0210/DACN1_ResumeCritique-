# TICKET-04 — POST /api/cv/upload + BackgroundTask stub

**Slice:** VS-1  
**Layer:** Backend API  
**Blocks:** TICKET-05  
**Blocked by:** TICKET-02, TICKET-03

## Mô tả

Endpoint upload CV trả `analysis_id` ngay lập tức và kick BackgroundTask. Ở VS-1, pipeline chưa có ML/LLM — BackgroundTask chỉ là stub cập nhật status.

## Việc cần làm

- [ ] `POST /api/cv/upload` — `multipart/form-data`: `file` + `jd_text` (optional)
- [ ] Validate: chỉ nhận PDF/DOCX, tối đa `MAX_UPLOAD_SIZE_MB` MB
- [ ] Upload file lên MinIO qua `storage.py`
- [ ] Tạo record `cv_uploads` với `status = "pending"`
- [ ] Kick `BackgroundTasks.add_task(run_pipeline_stub, analysis_id)`
- [ ] Trả `{"analysis_id": "uuid", "status": "processing"}` ngay lập tức
- [ ] `run_pipeline_stub`: set status = "processing" → sleep 5s → set status = "done" (placeholder cho VS-2+)
- [ ] `GET /api/cv/{analysis_id}/status` — trả `StatusResponse` theo PRD Section 4
- [ ] `update_progress(analysis_id, step, label)` helper function

## Acceptance Criteria

- [ ] `POST /upload` trả 200 + `{analysis_id, status}` trong < 500ms
- [ ] `GET /status` polling trả đúng `current_step` và `step_label`
- [ ] File xuất hiện trong MinIO sau upload
- [ ] 400 nếu file sai định dạng hoặc quá size limit
- [ ] Status tự chuyển sang "done" sau ~5s (stub behavior)
