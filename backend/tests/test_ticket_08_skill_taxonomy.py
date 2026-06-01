from __future__ import annotations

import ast
import asyncio
import json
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
MAIN_PATH = Path(__file__).resolve().parents[1] / "app" / "main.py"


def _skill_entries(prefix: str, count: int = 50) -> list[str]:
    return [f"{prefix}{index:03d}" for index in range(count)]


def _valid_taxonomy() -> dict[str, list[str]]:
    return {
        "languages": _skill_entries("LangSkill"),
        "frameworks": _skill_entries("FrameSkill"),
        "databases": _skill_entries("DataSkill"),
        "cloud_devops": _skill_entries("CloudSkill"),
        "tools": _skill_entries("ToolSkill"),
    }


def _write_taxonomy(path: Path, taxonomy: dict[str, list[str]]) -> None:
    path.write_text(json.dumps(taxonomy), encoding="utf-8")


def _startup_call_names() -> set[str]:
    module = ast.parse(MAIN_PATH.read_text(encoding="utf-8"))
    startup = next(
        node
        for node in module.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "startup"
    )

    names: set[str] = set()
    for node in ast.walk(startup):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            names.add(node.func.id)
    return names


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


@pytest.mark.parametrize(
    ("raw_skill", "expected"),
    [
        ("Postgres", ("PostgreSQL", "databases")),
        ("Oracle", ("Oracle Database", "databases")),
        ("Firebase", ("Firebase", "cloud_devops")),
        ("Kafka", ("Apache Kafka", "cloud_devops")),
        ("Android", ("Android", "frameworks")),
        ("iOS", ("iOS", "frameworks")),
        ("Nest.js", ("NestJS", "frameworks")),
        ("Xamarin", ("Xamarin", "frameworks")),
    ],
)
def test_normalize_skill_uses_explicit_aliases_for_ambiguous_terms(
    raw_skill: str,
    expected: tuple[str, str],
) -> None:
    from app.ml.skill_taxonomy import get_skill_taxonomy
    from app.ml.skill_taxonomy import normalize_skill

    get_skill_taxonomy.cache_clear()

    assert normalize_skill(raw_skill) == expected


def test_fuzzy_matching_does_not_use_short_aliases_as_candidates(
    tmp_path: Path,
) -> None:
    from app.ml.skill_taxonomy import SkillTaxonomy

    taxonomy = _valid_taxonomy()
    taxonomy["languages"] = ["R", *_skill_entries("LangSkill", 49)]
    artifact_path = tmp_path / "it_skills.json"
    _write_taxonomy(artifact_path, taxonomy)

    skill_taxonomy = SkillTaxonomy(artifact_path)

    assert skill_taxonomy.normalize_skill("R") == ("R", "languages")
    assert skill_taxonomy.normalize_skill("Ro") == ("Ro", "other")


def test_missing_skill_taxonomy_artifact_raises_clear_runtime_error(
    tmp_path: Path,
) -> None:
    from app.ml.skill_taxonomy import SkillTaxonomy

    missing_path = tmp_path / "missing_it_skills.json"

    with pytest.raises(RuntimeError, match="Skill taxonomy artifact not found"):
        SkillTaxonomy(missing_path)


def test_skill_taxonomy_rejects_categories_with_too_few_entries(
    tmp_path: Path,
) -> None:
    from app.ml.skill_taxonomy import SkillTaxonomy

    taxonomy = _valid_taxonomy()
    taxonomy["databases"] = _skill_entries("DataSkill", 49)
    artifact_path = tmp_path / "it_skills.json"
    _write_taxonomy(artifact_path, taxonomy)

    with pytest.raises(
        RuntimeError,
        match="databases.*49.*minimum.*50",
    ):
        SkillTaxonomy(artifact_path)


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


def test_ticket_08_startup_scope_only_adds_skill_taxonomy_and_documents_later_hooks() -> None:
    source = MAIN_PATH.read_text(encoding="utf-8")

    assert "# TODO TICKET-11: thêm get_model_registry() sau đây" in source
    assert "# TODO TICKET-xx: thêm recover_stuck_jobs() sau đây" in source

    startup_call_names = _startup_call_names()
    assert "get_skill_taxonomy" in startup_call_names
    assert "get_model_registry" not in startup_call_names
    assert "recover_stuck_jobs" not in startup_call_names
