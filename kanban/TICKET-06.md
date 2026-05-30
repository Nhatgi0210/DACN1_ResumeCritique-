# TICKET-06 — UploadPage + ProcessingPage

**Slice:** VS-1  
**Layer:** Frontend UI  
**Blocks:** — (VS-1 endpoint)  
**Blocked by:** TICKET-05

## Mô tả

Hai trang UI đầu tiên. Sau ticket này, VS-1 hoàn thành — user có thể upload CV và thấy progress bar thực trên browser.

## Việc cần làm

**UploadPage:**
- [ ] File dropzone: chấp nhận PDF/DOCX, hiển thị tên file + size sau khi chọn
- [ ] Textarea optional: "Paste Job Description (tùy chọn)"
- [ ] Button "Phân tích CV" → gọi `useUpload.upload()`
- [ ] Disable button + show spinner trong lúc uploading

**ProcessingPage:**
- [ ] Progress bar 4 bước: Parse → Score → Cluster → Feedback
- [ ] Map `current_step` (1–4) → 25/50/75/100%
- [ ] Hiển thị `step_label` từ server
- [ ] Khi `status = "error"`: Toast error + retry button
- [ ] Khi `status = "done"`: navigate sang ResultPage (stub ở VS-1)

**ResultPage stub (VS-1 only):**
- [ ] Chỉ hiển thị `{"status": "done", "analysis_id": "..."}` dạng raw JSON
- [ ] Sẽ được thay thế hoàn toàn ở TICKET-11

## Acceptance Criteria

- [ ] Upload CV → tự động chuyển sang ProcessingPage
- [ ] Progress bar animate theo `current_step` thực từ server
- [ ] Khi done → chuyển sang ResultPage stub, thấy JSON
- [ ] VS-1 smoke test: toàn bộ flow upload → processing → result stub chạy trên browser
