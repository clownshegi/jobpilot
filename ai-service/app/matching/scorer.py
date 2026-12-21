from dataclasses import dataclass
from typing import Literal

import numpy as np

from app.matching.skills import SkillGroup, VacancySkills, describe

Verdict = Literal["strong", "partial", "weak"]

# Optional ("nice to have") skills count half as much as required ones.
_OPTIONAL_WEIGHT = 0.5


@dataclass(frozen=True)
class ScoringConfig:
    semantic_weight: float
    similarity_floor: float
    similarity_ceiling: float


@dataclass(frozen=True)
class MatchResult:
    score: int
    verdict: Verdict
    similarity: float
    semantic: float
    skill_coverage: float | None
    matched_required: list[str]
    missing_required: list[str]
    matched_optional: list[str]
    missing_optional: list[str]
    explanation: list[str]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    va, vb = np.asarray(a), np.asarray(b)
    denominator = float(np.linalg.norm(va) * np.linalg.norm(vb))
    return float(va @ vb) / denominator if denominator else 0.0


def score_match(
    similarity: float, cv_skills: set[str], vacancy: VacancySkills, config: ScoringConfig
) -> MatchResult:
    """
    Blends two signals into a 0-100 score:

    - semantic: how close the CV and vacancy texts are as embeddings, rescaled to 0..1;
    - skill coverage: the share of the vacancy's skills found in the CV.

    When the vacancy names no known skills, the score is semantic only.
    """
    span = config.similarity_ceiling - config.similarity_floor
    semantic = min(1.0, max(0.0, (similarity - config.similarity_floor) / span))

    matched_required, missing_required = _split(vacancy.required, cv_skills)
    matched_optional, missing_optional = _split(vacancy.optional, cv_skills)

    total = len(vacancy.required) + _OPTIONAL_WEIGHT * len(vacancy.optional)
    coverage = (len(matched_required) + _OPTIONAL_WEIGHT * len(matched_optional)) / total if total else None

    blended = (
        semantic
        if coverage is None
        else config.semantic_weight * semantic + (1 - config.semantic_weight) * coverage
    )
    score = round(blended * 100)
    verdict: Verdict = "strong" if score >= 70 else "partial" if score >= 45 else "weak"

    return MatchResult(
        score=score,
        verdict=verdict,
        similarity=round(similarity, 4),
        semantic=round(semantic, 4),
        skill_coverage=None if coverage is None else round(coverage, 4),
        matched_required=matched_required,
        missing_required=missing_required,
        matched_optional=matched_optional,
        missing_optional=missing_optional,
        explanation=_explain(semantic, vacancy, matched_required, missing_required, matched_optional),
    )


def _split(groups: set[SkillGroup], cv_skills: set[str]) -> tuple[list[str], list[str]]:
    """Matched groups are named by the CV's skill ("PostgreSQL"), missing ones by all options."""
    matched = sorted(describe(group & cv_skills) for group in groups if group & cv_skills)
    missing = sorted(describe(group) for group in groups if not group & cv_skills)
    return matched, missing


def _explain(
    semantic: float,
    vacancy: VacancySkills,
    matched_required: list[str],
    missing_required: list[str],
    matched_optional: list[str],
) -> list[str]:
    lines = []

    if semantic >= 0.7:
        lines.append("Your CV reads very close to this vacancy overall.")
    elif semantic >= 0.4:
        lines.append("Your CV is related to this vacancy, with a different focus in places.")
    else:
        lines.append("Your CV and this vacancy describe quite different work.")

    if vacancy.required:
        lines.append(f"You cover {len(matched_required)} of {len(vacancy.required)} required skills.")
    if missing_required:
        lines.append("Missing or not mentioned in your CV: " + ", ".join(missing_required) + ".")
    if matched_optional:
        lines.append("Nice-to-have skills you already have: " + ", ".join(matched_optional) + ".")
    if not vacancy.required and not vacancy.optional:
        lines.append("The vacancy names no skills we recognise, so the score is based on the text alone.")

    return lines
