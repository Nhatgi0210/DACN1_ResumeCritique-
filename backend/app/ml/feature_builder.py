from __future__ import annotations

import numpy as np


FEATURE_VECTOR_SIZE = 80
EXPERIENCE_MONTHS_CAP = 120
JOB_COUNT_CAP = 10
PROJECT_COUNT_CAP = 10
PROJECT_TECH_DIVERSITY_CAP = 30


def build_feature_vector(cv_json: dict[str, object]) -> np.ndarray:
    """Build an 80-dimensional normalized feature vector from parsed cv_json."""
    vector = np.zeros(FEATURE_VECTOR_SIZE, dtype=float)
    experience = _list_field(cv_json.get("experience"))
    projects = _list_field(cv_json.get("projects"))

    total_months = sum(_duration_months(item) for item in experience)
    vector[76] = _normalize(total_months, EXPERIENCE_MONTHS_CAP)
    vector[77] = _normalize(len(experience), JOB_COUNT_CAP)
    vector[79] = _project_strength(projects)

    return np.clip(vector, 0.0, 1.0)


def _list_field(value: object) -> list[object]:
    return value if isinstance(value, list) else []


def _duration_months(value: object) -> int:
    if not isinstance(value, dict):
        return 0

    duration = value.get("duration_months")
    if isinstance(duration, (int, float)) and duration > 0:
        return int(duration)
    return 0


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
