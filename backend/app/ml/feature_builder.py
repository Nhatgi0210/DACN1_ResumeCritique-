from __future__ import annotations

import numpy as np

from app.ml.skill_taxonomy import get_skill_taxonomy


FEATURE_VECTOR_SIZE = 80
CATEGORY_SLOT_COUNT = 15
SKILL_COUNT_CAP = 5
SKILL_CATEGORIES = (
    "languages",
    "frameworks",
    "databases",
    "cloud_devops",
    "tools",
)
SKILL_DIVERSITY_CAP = 30
EXPERIENCE_MONTHS_CAP = 120
JOB_COUNT_CAP = 10
PROJECT_COUNT_CAP = 10
PROJECT_TECH_DIVERSITY_CAP = 30
INTERNSHIP_MARKERS = ("intern", "internship", "thực tập")


def build_feature_vector(cv_json: dict[str, object]) -> np.ndarray:
    """Build an 80-dimensional normalized feature vector from parsed cv_json."""
    vector = np.zeros(FEATURE_VECTOR_SIZE, dtype=float)
    experience = _list_field(cv_json.get("experience"))
    projects = _list_field(cv_json.get("projects"))
    skill_counts = _normalized_skill_counts(cv_json, experience, projects)

    for category_index, category in enumerate(SKILL_CATEGORIES):
        category_offset = category_index * CATEGORY_SLOT_COUNT
        slots = _category_slots(category)
        for slot_index, canonical_skill in enumerate(slots):
            count = skill_counts.get(category, {}).get(canonical_skill, 0)
            vector[category_offset + slot_index] = _normalize(count, SKILL_COUNT_CAP)

    recognized_skills = {
        skill
        for category, counts in skill_counts.items()
        if category in SKILL_CATEGORIES
        for skill, count in counts.items()
        if count > 0
    }
    vector[75] = _normalize(len(recognized_skills), SKILL_DIVERSITY_CAP)

    total_months = sum(_duration_months(item) for item in experience)
    vector[76] = _normalize(total_months, EXPERIENCE_MONTHS_CAP)
    vector[77] = _normalize(len(experience), JOB_COUNT_CAP)
    vector[78] = 1.0 if _has_internship(experience) else 0.0
    vector[79] = _project_strength(projects)

    return np.clip(vector, 0.0, 1.0)


def _list_field(value: object) -> list[object]:
    return value if isinstance(value, list) else []


def _normalized_skill_counts(
    cv_json: dict[str, object],
    experience: list[object],
    projects: list[object],
) -> dict[str, dict[str, int]]:
    taxonomy = get_skill_taxonomy()
    skill_counts: dict[str, dict[str, int]] = {
        category: {} for category in (*SKILL_CATEGORIES, "other")
    }

    for skill in _skill_candidates(cv_json, experience, projects):
        canonical, category = taxonomy.normalize_skill(skill)
        target_category = category if category in skill_counts else "other"
        skill_counts[target_category][canonical] = (
            skill_counts[target_category].get(canonical, 0) + 1
        )

    return skill_counts


def _skill_candidates(
    cv_json: dict[str, object],
    experience: list[object],
    projects: list[object],
) -> list[str]:
    candidates: list[str] = []
    skills = cv_json.get("skills")
    if isinstance(skills, dict):
        for values in skills.values():
            candidates.extend(_string_items(values))

    for item in (*experience, *projects):
        if isinstance(item, dict):
            candidates.extend(_string_items(item.get("tech_stack")))

    return candidates


def _string_items(value: object) -> list[str]:
    return [
        item.strip()
        for item in _list_field(value)
        if isinstance(item, str) and item.strip()
    ]


def _category_slots(category: str) -> list[str]:
    taxonomy = get_skill_taxonomy()
    entries = taxonomy.taxonomy.get(category, [])
    return [_canonical_skill(entry) for entry in entries[:CATEGORY_SLOT_COUNT]]


def _canonical_skill(entry: object) -> str:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, list) and entry and isinstance(entry[0], str):
        return entry[0]
    return ""


def _duration_months(value: object) -> int:
    if not isinstance(value, dict):
        return 0

    duration = value.get("duration_months")
    if isinstance(duration, (int, float)) and duration > 0:
        return int(duration)
    return 0


def _has_internship(experience: list[object]) -> bool:
    for item in experience:
        if not isinstance(item, dict):
            continue
        text_parts = [
            item.get("title"),
            item.get("company"),
            *_string_items(item.get("bullet_points")),
        ]
        searchable_text = " ".join(
            part for part in text_parts if isinstance(part, str)
        ).casefold()
        if any(marker in searchable_text for marker in INTERNSHIP_MARKERS):
            return True
    return False


def _project_strength(projects: list[object]) -> float:
    project_count_score = _normalize(len(projects), PROJECT_COUNT_CAP)
    tech_diversity = {
        tech
        for project in projects
        if isinstance(project, dict)
        for tech in _list_field(project.get("tech_stack"))
        if isinstance(tech, str) and tech.strip()
    }
    tech_diversity_score = _normalize(
        len(tech_diversity),
        PROJECT_TECH_DIVERSITY_CAP,
    )
    return max(project_count_score, tech_diversity_score)


def _normalize(value: float, cap: float) -> float:
    if cap <= 0:
        return 0.0
    return max(0.0, min(float(value) / cap, 1.0))
