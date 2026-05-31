from __future__ import annotations

import json
from pathlib import Path


EXPECTED_CATEGORIES = {
    "languages",
    "frameworks",
    "databases",
    "cloud_devops",
    "tools",
}

ARTIFACT_PATH = (
    Path(__file__).resolve().parents[1]
    / "app"
    / "ml"
    / "artifacts"
    / "it_skills.json"
)


def test_it_skills_artifact_has_required_categories_and_minimum_entries() -> None:
    taxonomy = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))

    assert set(taxonomy) == EXPECTED_CATEGORIES
    for category in EXPECTED_CATEGORIES:
        assert isinstance(taxonomy[category], list)
        assert len(taxonomy[category]) >= 50
