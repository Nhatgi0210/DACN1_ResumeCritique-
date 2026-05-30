# Kanban — Resume Critique IT
**Nguồn:** PRD v1.3  
**Cấu trúc:** Vertical Slices (không phải horizontal layers)  
**Nguyên tắc:** Mỗi slice có thể test end-to-end ngay sau khi xong

---

## Columns (Vertical Slices)

| Column | Mục tiêu kiểm thử cuối slice |
|--------|------------------------------|
| **VS-1** Setup + Upload Tracer | Upload CV → nhận `analysis_id` → thấy "Đang xử lý..." trên browser |
| **VS-2** Parse + Raw Display | Upload CV → thấy parsed CV JSON render trên Result Page |
| **VS-3** ML Score + Role UI | Upload CV → thấy ScoreRing + predicted_role + ClusterBadge trên UI |
| **VS-4** LLM Feedback + Auth | Upload CV → thấy FeedbackCard đầy đủ + login + history |
| **VS-5** Polish + Deploy | `docker-compose up` trên máy mới → toàn bộ flow hoạt động |

---

## Dependency Graph (tóm tắt)

```
TICKET-01 (docker-compose)
  └── TICKET-02 (DB migration)
        └── TICKET-03 (MinIO storage)
              └── TICKET-04 (POST /upload BE)
                    └── TICKET-05 (useUpload FE hook)
                          └── TICKET-06 (UploadPage + ProcessingPage stub)
                                          ← VS-1 DONE: có thể test upload flow

TICKET-07 (cv_parser.py)
  └── TICKET-08 (it_skills.json + skill_taxonomy.py)
        └── TICKET-09 (feature_builder.py)
        └── TICKET-10 (GET /api/cv/{id} — parse result only)
              └── TICKET-11 (ResultPage raw JSON display)
                                          ← VS-2 DONE: có thể thấy parse output

TICKET-09 (feature_builder.py)
  └── TICKET-12 (ML training notebooks 01–03)
        └── TICKET-13 (model_registry.py)
              └── TICKET-14 (cv_analyzer.py — ML-only pipeline)
                    └── TICKET-15 (ScoreRing + ScoreBar + ClusterBadge FE)
                                          ← VS-3 DONE: có thể thấy score + role

TICKET-14 (cv_analyzer.py ML)
  └── TICKET-16 (Gemini client + prompts.py)
        └── TICKET-17 (cv_analyzer.py — full pipeline ML+LLM)
              └── TICKET-18 (rewrite endpoint)
TICKET-19 (JWT auth BE)
  └── TICKET-20 (useAuth.js + HistoryPage FE)
TICKET-17 + TICKET-19
  └── TICKET-21 (FeedbackCard + RewriteModal FE)
                                          ← VS-4 DONE: full analysis + auth

TICKET-22 (unit tests)
TICKET-23 (Docker production build)
  └── TICKET-24 (deploy VPS/Railway)
TICKET-25 (báo cáo + slide)
                                          ← VS-5 DONE: production ready
```

---

## Danh sách tất cả tickets

| ID | Tên | Slice | Blocks |
|----|-----|-------|--------|
| TICKET-01 | docker-compose dev environment | VS-1 | TICKET-02, TICKET-03 |
| TICKET-02 | DB schema + migrations | VS-1 | TICKET-04, TICKET-10, TICKET-14 |
| TICKET-03 | MinIO storage service | VS-1 | TICKET-04 |
| TICKET-04 | POST /api/cv/upload + BackgroundTask stub | VS-1 | TICKET-05 |
| TICKET-05 | useUpload.js hook + polling logic | VS-1 | TICKET-06 |
| TICKET-06 | UploadPage + ProcessingPage (progress bar) | VS-1 | — |
| TICKET-07 | cv_parser.py (PDF/DOCX → cv_json) | VS-2 | TICKET-08, TICKET-10 |
| TICKET-08 | it_skills.json + skill_taxonomy.py | VS-2 | TICKET-09 |
| TICKET-09 | feature_builder.py | VS-2/3 | TICKET-12, TICKET-14 |
| TICKET-10 | GET /api/cv/{id} — trả cv_json parse result | VS-2 | TICKET-11 |
| TICKET-11 | ResultPage — raw parse display | VS-2 | — |
| TICKET-12 | ML training notebooks (01–04) + .joblib artifacts | VS-3 | TICKET-13 |
| TICKET-13 | model_registry.py + startup hooks | VS-3 | TICKET-14 |
| TICKET-14 | cv_analyzer.py — ML pipeline only | VS-3 | TICKET-15, TICKET-17 |
| TICKET-15 | ScoreRing + ScoreBar + ClusterBadge FE components | VS-3 | — |
| TICKET-16 | Gemini client + prompts.py + parser.py | VS-4 | TICKET-17 |
| TICKET-17 | cv_analyzer.py — full pipeline (ML + LLM) | VS-4 | TICKET-18, TICKET-21 |
| TICKET-18 | POST /api/cv/{id}/rewrite endpoint | VS-4 | TICKET-21 |
| TICKET-19 | JWT auth BE (register/login/refresh) | VS-4 | TICKET-20 |
| TICKET-20 | useAuth.js + HistoryPage FE | VS-4 | — |
| TICKET-21 | FeedbackCard + KeywordTags + RewriteModal FE | VS-4 | — |
| TICKET-22 | Unit tests + integration tests | VS-5 | — |
| TICKET-23 | Dockerfile + docker-compose production | VS-5 | TICKET-24 |
| TICKET-24 | Deploy lên VPS/Railway | VS-5 | — |
| TICKET-25 | Báo cáo đồ án + slide demo | VS-5 | — |

---

## Parallelization windows

Các tickets có thể làm **song song** trong cùng một slice:

**VS-1:** TICKET-02 ∥ TICKET-03 (DB và MinIO độc lập nhau)  
**VS-2:** TICKET-07 có thể bắt đầu song song với TICKET-05/06  
**VS-3:** TICKET-12 (ML training) ∥ TICKET-15 (FE components với mock data)  
**VS-4:** TICKET-16 (Gemini) ∥ TICKET-19 (JWT auth) — hoàn toàn độc lập  
**VS-5:** TICKET-22 ∥ TICKET-25 (test và báo cáo song song)
