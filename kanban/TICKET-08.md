# TICKET-08 — it_skills.json + skill_taxonomy.py

**Slice:** VS-2  
**Layer:** Backend / ML  
**Blocks:** TICKET-09  
**Blocked by:** TICKET-07

## Mô tả

`it_skills.json` là hard dependency của toàn bộ ML pipeline. Phải hoàn thành trong VS-2 trước khi VS-3 bắt đầu.

## Việc cần làm

**it_skills.json** (ML engineer viết thủ công):
- [ ] Cấu trúc: `{"languages": [...], "frameworks": [...], "databases": [...], "cloud_devops": [...], "tools": [...]}`
- [ ] Tối thiểu 50 skills per category, cover stack IT Việt Nam phổ biến
- [ ] Include common variants: `["React", "ReactJS", "React.js"]` trong cùng category
- [ ] Commit vào `backend/app/ml/artifacts/it_skills.json`

**skill_taxonomy.py:**
- [ ] `SkillTaxonomy` singleton với `@lru_cache(maxsize=1)`
- [ ] Load và validate `it_skills.json` khi startup — fail fast nếu thiếu key
- [ ] Auto-generate lookup table từ taxonomy (lowercase, strip spaces)
- [ ] `normalize_skill(raw: str) -> tuple[str, str]` — trả `(canonical_name, category)`
- [ ] Fallback: `rapidfuzz` fuzzy match nếu lookup miss (threshold 85)
- [ ] Skill không nhận ra → trả `(raw, "other")`

## Acceptance Criteria

- [ ] `it_skills.json` có đủ 5 categories, mỗi category ≥ 50 entries
- [ ] `normalize_skill("ReactJS")` → `("React", "frameworks")`
- [ ] `normalize_skill("unknown_lib_xyz")` → `("unknown_lib_xyz", "other")`
- [ ] Server crash với clear error nếu `it_skills.json` thiếu
