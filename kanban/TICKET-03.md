# TICKET-03 — MinIO storage service

**Slice:** VS-1  
**Layer:** Infrastructure / Service  
**Blocks:** TICKET-04  
**Blocked by:** TICKET-01

## Mô tả

Wrapper service để upload/download/delete file CV trên MinIO. Có thể làm song song với TICKET-02.

## Việc cần làm

- [ ] Tạo `backend/app/services/storage.py`
- [ ] `upload_file(file_bytes, filename, content_type) -> str` — trả về `file_url`
- [ ] `get_file_url(object_name) -> str` — presigned URL (expire 1 giờ)
- [ ] `delete_file(object_name) -> None`
- [ ] Auto-create bucket nếu chưa tồn tại khi startup
- [ ] Đọc config từ: `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET_NAME`, `MINIO_USE_SSL`

## Acceptance Criteria

- [ ] Upload file test → object xuất hiện trong MinIO console
- [ ] `get_file_url()` trả URL có thể download được
- [ ] `delete_file()` xóa object khỏi MinIO
- [ ] Không crash khi bucket đã tồn tại
