# TICKET-CLEANUP — APScheduler cleanup job

**Slice:** VS-4 (có thể làm cuối VS-3 hoặc đầu VS-4)  
**Layer:** Backend / Service  
**Blocks:** —  
**Blocked by:** TICKET-13 (APScheduler setup trong main.py), TICKET-03 (MinIO), TICKET-02 (DB)

## Mô tả

Job chạy hàng đêm lúc `CLEANUP_HOUR` để xóa file và record cũ. Tách thành ticket riêng vì không block luồng chính.

## Việc cần làm

- [ ] `backend/app/services/cleanup.py` — `cleanup_old_records()`
- [ ] Query: `cv_uploads WHERE created_at < NOW() - INTERVAL '24 hours'`
- [ ] Guest (user_id IS NULL): xóa file MinIO + xóa DB row (cascade feedback_results)
- [ ] Logged-in: chỉ xóa file MinIO, set `file_url = NULL`, giữ row cho History
- [ ] `try/except` per-record — một record fail không dừng toàn bộ job
- [ ] Log: "Cleanup: deleted X files, kept Y records"
- [ ] Register vào APScheduler trong `main.py` startup

## Acceptance Criteria

- [ ] Guest record > 24h → bị xóa hoàn toàn khỏi DB + MinIO
- [ ] Logged-in record > 24h → file_url = NULL, row còn trong DB
- [ ] Một record fail (MinIO error) → log warning, tiếp tục record tiếp theo
