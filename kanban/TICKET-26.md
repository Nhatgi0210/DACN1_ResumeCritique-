# TICKET-26 — Upload: thêm drag & drop vào UploadPage

**Slice:** VS-4 (Polish)
**Phát hiện qua:** QA manual VS-1

## Mô tả
UploadPage hiện chỉ có input[type=file] cơ bản.
Cần thêm drag & drop để UX mượt hơn.

## Việc cần làm
- [ ] Dropzone nhận file kéo thả vào
- [ ] Highlight border khi đang kéo file vào vùng drop
- [ ] Chỉ accept .pdf, .docx — reject file khác

## Acceptance Criteria
- [ ] Kéo file PDF/DOCX vào dropzone → upload bình thường
- [ ] Kéo file .exe vào → báo lỗi format
- [ ] Border đổi màu khi hover với file