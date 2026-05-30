# TICKET-09 — feature_builder.py

**Slice:** VS-2/VS-3  
**Layer:** Backend / ML  
**Blocks:** TICKET-12, TICKET-14  
**Blocked by:** TICKET-08

## Mô tả

Chuyển `cv_json` thành feature vector (80,) để feed vào ML models.

## Việc cần làm

- [ ] `backend/app/ml/feature_builder.py` — `build_feature_vector(cv_json) -> np.ndarray shape (80,)`
- [ ] Import `SkillTaxonomy` singleton — không tự load `it_skills.json`
- [ ] Encode skills: one-hot hoặc count per category (5 categories × N features)
- [ ] Encode experience: `years_experience`, số jobs, có internship không
- [ ] Encode projects: số projects, tech stack diversity
- [ ] Tất cả values normalized về `[0, 1]`
- [ ] Unrecognized skills → bucket `"other"`, không raise exception
- [ ] Unit test: `tests/test_feature_builder.py`

## Acceptance Criteria

- [ ] Output shape luôn là `(80,)` bất kể input
- [ ] Tất cả values trong `[0, 1]`
- [ ] `build_feature_vector(cv_json_with_reactjs)` và `build_feature_vector(cv_json_with_react)` trả vector giống nhau
- [ ] CV không có mục Skills → vector hợp lệ (không crash)

---

# TICKET-10 — GET /api/cv/{id} — parse result only

**Slice:** VS-2  
**Layer:** Backend API  
**Blocks:** TICKET-11  
**Blocked by:** TICKET-02, TICKET-07

## Mô tả

Nâng cấp endpoint GET để trả `cv_json` parse result thực. Cũng nâng cấp BackgroundTask stub từ TICKET-04 để thực sự chạy parser.

## Việc cần làm

- [ ] Nâng cấp `run_pipeline_stub` → `run_pipeline_v2` gọi `cv_parser.parse_cv_to_json()`
- [ ] Lưu kết quả vào `cv_uploads.cv_json`
- [ ] `GET /api/cv/{id}` trả partial `AnalysisResult` với `cv_json` (chưa có `ml_result`, `feedback`)
- [ ] Progress: step 1 "Đang trích xuất text từ CV..." khi parsing
- [ ] Xử lý `ParseError` → set `status = "error"`, `error_message` rõ ràng

## Acceptance Criteria

- [ ] Upload CV → polling → khi done, `GET /api/cv/{id}` trả `cv_json` đầy đủ
- [ ] Upload CV scan → status = "error" với message rõ ràng
- [ ] `cv_uploads.cv_json` được lưu vào DB

---

# TICKET-11 — ResultPage — raw parse display

**Slice:** VS-2  
**Layer:** Frontend UI  
**Blocks:** — (VS-2 endpoint)  
**Blocked by:** TICKET-10, TICKET-05

## Mô tả

Nâng cấp ResultPage stub từ TICKET-06 để hiển thị cv_json parse result một cách có ý nghĩa. Sau ticket này, VS-2 hoàn thành — user thấy CV của mình được parse ra màn hình.

## Việc cần làm

- [ ] Hiển thị: tên, email, skills list (grouped by category), experience list, projects list
- [ ] Layout đơn giản — chưa cần đẹp, chỉ cần readable
- [ ] Placeholder sections cho Score và Feedback (hiển thị "Coming soon..." hoặc skeleton)
- [ ] Nếu `status = "error"` → hiển thị error message + retry button

## Acceptance Criteria

- [ ] Upload CV → thấy skills, experience, projects đã parse trên màn hình
- [ ] VS-2 smoke test: upload → processing → result page với real data
