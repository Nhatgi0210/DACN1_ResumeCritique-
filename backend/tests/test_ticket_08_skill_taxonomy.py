from __future__ import annotations

import json
import asyncio
from pathlib import Path

import pytest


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


def test_skill_taxonomy_is_singleton_and_normalizes_react_alias() -> None:
    from app.ml.skill_taxonomy import get_skill_taxonomy
    from app.ml.skill_taxonomy import normalize_skill

    get_skill_taxonomy.cache_clear()

    first = get_skill_taxonomy()
    second = get_skill_taxonomy()

    assert first is second
    assert normalize_skill("ReactJS") == ("React", "frameworks")


def test_normalize_skill_fuzzy_matches_typos_and_keeps_unknown_in_other() -> None:
    from app.ml.skill_taxonomy import get_skill_taxonomy
    from app.ml.skill_taxonomy import normalize_skill

    get_skill_taxonomy.cache_clear()

    assert normalize_skill("PostgresSQL") == ("PostgreSQL", "databases")
    assert normalize_skill("unknown_lib_xyz") == ("unknown_lib_xyz", "other")


def test_missing_skill_taxonomy_artifact_raises_clear_runtime_error(
    tmp_path: Path,
) -> None:
    from app.ml.skill_taxonomy import SkillTaxonomy

    missing_path = tmp_path / "missing_it_skills.json"

    with pytest.raises(RuntimeError, match="Skill taxonomy artifact not found"):
        SkillTaxonomy(missing_path)


def test_startup_validates_skill_taxonomy_and_propagates_fail_fast_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import app.main as main

    async def fake_ensure_bucket_exists() -> None:
        return None

    def fake_get_skill_taxonomy() -> None:
        raise RuntimeError("Skill taxonomy artifact not found: test-path")

    monkeypatch.setattr(main, "ensure_bucket_exists", fake_ensure_bucket_exists)
    monkeypatch.setattr(main, "get_skill_taxonomy", fake_get_skill_taxonomy)

    with pytest.raises(RuntimeError, match="Skill taxonomy artifact not found"):
        asyncio.run(main.startup())
