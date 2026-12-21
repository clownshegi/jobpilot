import pytest

from app.matching.scorer import ScoringConfig, cosine_similarity, score_match
from app.matching.skills import VacancySkills

CONFIG = ScoringConfig(semantic_weight=0.5, similarity_floor=0.4, similarity_ceiling=0.8)


def groups(*names: str) -> set[frozenset[str]]:
    return {frozenset(name.split("|")) for name in names}


def test_blends_semantic_similarity_and_skill_coverage() -> None:
    vacancy = VacancySkills(required=groups("PHP", "Laravel", "Docker", "PostgreSQL|MySQL"))

    result = score_match(0.6, {"PHP", "Laravel", "MySQL"}, vacancy, CONFIG)

    assert result.semantic == pytest.approx(0.5)
    assert result.skill_coverage == pytest.approx(0.75)
    assert result.score == 62
    assert result.verdict == "partial"
    assert result.matched_required == ["Laravel", "MySQL", "PHP"]
    assert result.missing_required == ["Docker"]
    assert "You cover 3 of 4 required skills." in result.explanation


def test_optional_skills_count_half() -> None:
    vacancy = VacancySkills(required=groups("PHP"), optional=groups("AWS", "Kubernetes"))

    result = score_match(0.8, {"PHP", "AWS"}, vacancy, CONFIG)

    assert result.skill_coverage == pytest.approx(1.5 / 2)
    assert result.matched_optional == ["AWS"]
    assert result.missing_optional == ["Kubernetes"]


@pytest.mark.parametrize(("similarity", "semantic"), [(0.1, 0.0), (0.4, 0.0), (0.8, 1.0), (0.95, 1.0)])
def test_similarity_is_clamped_to_the_calibrated_range(similarity: float, semantic: float) -> None:
    assert score_match(similarity, set(), VacancySkills(), CONFIG).semantic == semantic


def test_without_known_skills_the_score_is_semantic_only() -> None:
    result = score_match(0.7, {"PHP"}, VacancySkills(), CONFIG)

    assert result.skill_coverage is None
    assert result.score == 75
    assert result.verdict == "strong"


def test_cosine_similarity() -> None:
    assert cosine_similarity([1, 0], [1, 0]) == pytest.approx(1.0)
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0.0)
    assert cosine_similarity([0, 0], [1, 0]) == 0.0
