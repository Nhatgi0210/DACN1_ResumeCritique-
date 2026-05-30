# TICKET-12 — ML training notebooks (01–04) + .joblib artifacts

**Slice:** VS-3  
**Layer:** ML / Data Science  
**Blocks:** TICKET-13  
**Blocked by:** TICKET-09

## Mô tả

Toàn bộ quá trình training ML offline. Output là các file `.joblib` được commit vào repo.

## Việc cần làm

- [ ] `notebooks/01_data_collection.ipynb`: download 3 datasets từ HuggingFace, filter IT roles
- [ ] `notebooks/02_data_cleaning.ipynb`: dedup, normalize, label levels (D-02: years → Junior/Mid/Senior)
- [ ] `notebooks/03_feature_engineering.ipynb`: chạy `build_feature_vector()` cho toàn bộ dataset, lưu feature matrix
- [ ] `notebooks/04_kmeans_clustering.ipynb`:
  - Train PCA (80 → 15 dims), lưu `pca_model.joblib`
  - Train K-Means (k=6), evaluate Silhouette score, lưu `KMeansBundle.joblib`
  - Train Logistic Regression cho role classification, evaluate F1, lưu `role_classifier.joblib`
  - Tính `top_skills` per cluster (top 10 phổ biến nhất)
  - Cell cuối: chạy `sync_cluster_profiles.py`
- [ ] `scripts/sync_cluster_profiles.py`: sync `KMeansBundle` → `cluster_profiles` DB

## Acceptance Criteria

- [ ] 4 file `.joblib` tồn tại trong `backend/app/ml/artifacts/`
- [ ] Silhouette score ≥ 0.3 (ghi vào notebook)
- [ ] F1 score role classification ≥ 0.7 (ghi vào notebook)
- [ ] `cluster_profiles` table có data sau khi chạy sync script
- [ ] Target: 400–500 CV IT sạch sau cleaning

---

# TICKET-13 — model_registry.py + startup hooks

**Slice:** VS-3  
**Layer:** Backend / Infrastructure  
**Blocks:** TICKET-14  
**Blocked by:** TICKET-12

## Mô tả

Singleton load tất cả `.joblib` artifacts khi startup. Fail fast nếu thiếu file.

## Việc cần làm

- [ ] `backend/app/ml/model_registry.py` — `ModelRegistry` singleton `@lru_cache`
- [ ] Load: `pca_model.joblib`, `KMeansBundle.joblib`, `role_classifier.joblib`
- [ ] Validate file tồn tại trước khi load — `RuntimeError` với tên file nếu thiếu
- [ ] `app/main.py` startup sequence (D-13):
  1. `recover_stuck_jobs()` — set error cho processing > `STUCK_JOB_TIMEOUT_MINUTES`
  2. `get_skill_taxonomy()` — validate `it_skills.json`
  3. `get_model_registry()` — validate + load `.joblib`
  4. Start APScheduler cleanup job (D-16): chạy lúc `CLEANUP_HOUR`

## Acceptance Criteria

- [ ] Server startup logs: "✓ SkillTaxonomy loaded", "✓ ModelRegistry loaded (3 models)"
- [ ] Xóa bất kỳ `.joblib` file → server crash ngay với `RuntimeError: Missing artifact: xxx.joblib`
- [ ] `recover_stuck_jobs()` chạy khi startup, log số jobs được recover

---

# TICKET-14 — cv_analyzer.py — ML pipeline only

**Slice:** VS-3  
**Layer:** Backend / Service  
**Blocks:** TICKET-15, TICKET-17  
**Blocked by:** TICKET-13, TICKET-09

## Mô tả

Orchestrator chạy full ML pipeline (chưa có LLM). Nâng cấp BackgroundTask để chạy thực sự.

## Việc cần làm

- [ ] `backend/app/services/cv_analyzer.py` — `run_pipeline(analysis_id)`
- [ ] Bước 1: Load file từ MinIO, parse CV → `cv_json` (gọi TICKET-07)
- [ ] Bước 2: `build_feature_vector(cv_json)` → vector
- [ ] Bước 3: PCA transform → K-Means predict → Logistic Regression predict role
- [ ] Bước 4: Tính scores (overall, skills, experience, projects) từ feature vector
- [ ] Gọi `update_progress(id, step, label)` sau mỗi bước
- [ ] Lưu `feature_vector` + partial `AnalysisResult` (chưa có `feedback`) vào DB
- [ ] Wrap toàn bộ trong `try/except` → `status = "error"` nếu fail
- [ ] LLM step: stub — set `feedback = null`, `status = "done"` sau ML xong

## Acceptance Criteria

- [ ] Upload CV → `GET /api/cv/{id}` sau khi done trả `scores` + `ml_result` thực
- [ ] `benchmark_percentile`: tính bằng rank trong training data (% CV có score thấp hơn)
- [ ] `predicted_role` + `role_confidence` hợp lệ
- [ ] Pipeline fail gracefully → `status = "error"` với message, không crash server

---

# TICKET-15 — ScoreRing + ScoreBar + ClusterBadge FE components

**Slice:** VS-3  
**Layer:** Frontend UI  
**Blocks:** — (VS-3 endpoint)  
**Blocked by:** TICKET-14 (cần API trả data thực) hoặc dùng mock data để làm trước

## Mô tả

Components hiển thị ML result. Có thể làm song song với TICKET-12/13 bằng mock data, integrate với API thực khi TICKET-14 xong.

## Việc cần làm

- [ ] `ScoreRing`: circular progress, hiển thị `overall_score` (0-100), màu theo score
- [ ] `ScoreBar`: horizontal bar cho `skills`, `experience`, `projects` scores
- [ ] `ClusterBadge`: badge hiển thị `predicted_role` + `role_confidence` %
- [ ] `BenchmarkText`: "Điểm của bạn cao hơn X% trong nhóm [role]"
- [ ] Nâng cấp ResultPage: integrate 4 components trên với data từ `GET /api/cv/{id}`
- [ ] Placeholder cho FeedbackCard (VS-4): skeleton loader

## Acceptance Criteria

- [ ] Upload CV → thấy ScoreRing với điểm thực + ClusterBadge với role thực
- [ ] VS-3 smoke test: upload → processing → result page với scores + ML result
- [ ] Components render đúng với mock data (dev mode)
