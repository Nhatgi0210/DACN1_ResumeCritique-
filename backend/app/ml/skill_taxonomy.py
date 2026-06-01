from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import TypeAlias

from rapidfuzz import process


SkillEntry: TypeAlias = str | list[str]
FUZZY_MATCH_THRESHOLD = 85
FUZZY_MIN_CANDIDATE_LENGTH = 4
MIN_ENTRIES_PER_CATEGORY = 50

REQUIRED_CATEGORIES = frozenset(
    {
        "languages",
        "frameworks",
        "databases",
        "cloud_devops",
        "tools",
    }
)
ARTIFACT_PATH = Path(__file__).resolve().parent / "artifacts" / "it_skills.json"


class SkillTaxonomy:
    def __init__(self, artifact_path: Path = ARTIFACT_PATH) -> None:
        self.artifact_path = artifact_path
        self.taxonomy = self._load_taxonomy(artifact_path)
        self.lookup = self._build_lookup(self.taxonomy)
        self.fuzzy_candidates = [
            key for key in self.lookup if len(key) >= FUZZY_MIN_CANDIDATE_LENGTH
        ]

    def normalize_skill(self, raw: str) -> tuple[str, str]:
        normalized = _lookup_key(raw)
        if normalized in self.lookup:
            return self.lookup[normalized]
        fuzzy_match = process.extractOne(
            normalized,
            self.fuzzy_candidates,
            score_cutoff=FUZZY_MATCH_THRESHOLD,
        )
        if fuzzy_match is not None:
            matched_key, _, _ = fuzzy_match
            return self.lookup[matched_key]
        return raw, "other"

    def canonical_skills_for_category(self, category: str) -> list[str]:
        return [
            _entry_names(entry, category)[0]
            for entry in self.taxonomy.get(category, [])
        ]

    def _load_taxonomy(self, artifact_path: Path) -> dict[str, list[SkillEntry]]:
        try:
            raw_taxonomy = json.loads(artifact_path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise RuntimeError(
                f"Skill taxonomy artifact not found: {artifact_path}"
            ) from exc
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"Skill taxonomy artifact is invalid JSON: {artifact_path}"
            ) from exc

        if not isinstance(raw_taxonomy, dict):
            raise RuntimeError("Skill taxonomy artifact must be a JSON object")

        missing = REQUIRED_CATEGORIES - set(raw_taxonomy)
        if missing:
            raise RuntimeError(
                "Skill taxonomy artifact is missing categories: "
                + ", ".join(sorted(missing))
            )

        extra = set(raw_taxonomy) - REQUIRED_CATEGORIES
        if extra:
            raise RuntimeError(
                "Skill taxonomy artifact has unknown categories: "
                + ", ".join(sorted(extra))
            )

        taxonomy: dict[str, list[SkillEntry]] = {}
        for category in REQUIRED_CATEGORIES:
            entries = raw_taxonomy[category]
            if not isinstance(entries, list):
                raise RuntimeError(
                    f"Skill taxonomy category '{category}' must be a list"
                )
            if len(entries) < MIN_ENTRIES_PER_CATEGORY:
                raise RuntimeError(
                    f"Skill taxonomy category '{category}' has {len(entries)} "
                    f"entries; minimum required is {MIN_ENTRIES_PER_CATEGORY}"
                )
            taxonomy[category] = entries
        return taxonomy

    def _build_lookup(
        self,
        taxonomy: dict[str, list[SkillEntry]],
    ) -> dict[str, tuple[str, str]]:
        lookup: dict[str, tuple[str, str]] = {}
        for category, entries in taxonomy.items():
            for entry in entries:
                canonical, aliases = _entry_names(entry, category)
                for alias in aliases:
                    lookup[_lookup_key(alias)] = (canonical, category)
        return lookup


@lru_cache(maxsize=1)
def get_skill_taxonomy() -> SkillTaxonomy:
    return SkillTaxonomy()


def normalize_skill(raw: str) -> tuple[str, str]:
    return get_skill_taxonomy().normalize_skill(raw)


def _entry_names(entry: SkillEntry, category: str) -> tuple[str, list[str]]:
    if isinstance(entry, str):
        if not entry.strip():
            raise RuntimeError(
                f"Skill taxonomy category '{category}' contains an empty skill"
            )
        return entry, [entry]

    if isinstance(entry, list) and entry:
        aliases = []
        for alias in entry:
            if not isinstance(alias, str) or not alias.strip():
                raise RuntimeError(
                    f"Skill taxonomy category '{category}' has an invalid alias group"
                )
            aliases.append(alias)
        return aliases[0], aliases

    raise RuntimeError(
        f"Skill taxonomy category '{category}' entries must be strings or alias lists"
    )


def _lookup_key(skill: str) -> str:
    return re.sub(r"\s+", "", skill.casefold())
