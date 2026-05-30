# TICKET-05 — useUpload.js hook + polling logic

**Slice:** VS-1  
**Layer:** Frontend  
**Blocks:** TICKET-06  
**Blocked by:** TICKET-04

## Mô tả

Hook React quản lý toàn bộ async upload flow: POST → nhận analysis_id → polling status → fetch full result khi done.

## Việc cần làm

- [ ] `hooks/useUpload.js` export `{ upload, status, analysisId, result, error, retry }`
- [ ] `upload(file, jdText)`: POST multipart → lưu `analysisId` trong state + giữ `file` trong state (để retry)
- [ ] Polling `GET /api/cv/{id}/status` mỗi 3s, max 20 lần (60s timeout)
- [ ] Khi `status = "done"` → gọi `GET /api/cv/{id}` lấy full result
- [ ] Khi timeout (20 lần) → set error state + expose `retry()`
- [ ] Khi `status = "error"` từ server → set error state + expose `retry()`
- [ ] `retry()` dùng lại `file` trong state để upload lại từ đầu

## Acceptance Criteria

- [ ] Upload file → polling bắt đầu tự động
- [ ] `status` phản ánh đúng `step_label` từ server
- [ ] Sau 60s không xong → hiển thị error + retry button
- [ ] Retry gửi lại file không cần user chọn lại
