import pytest

from app.matching.scorer import ScoringConfig, score_match
from app.matching.skills import describe, extract_cv_skills, extract_skills, extract_vacancy_skills


def names(groups: set[frozenset[str]]) -> list[str]:
    return sorted(describe(group) for group in groups)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Laravel, PHP 8 and PostgreSQL", {"Laravel", "PHP", "PostgreSQL"}),
        ("JavaScript only", {"JavaScript"}),
        ("Java and Spring", {"Java"}),
        ("C# and .NET", {"C#"}),
        ("node.js, vue.js, Next.js", {"Node.js", "Vue", "React"}),
        ("We use k8s on AWS", {"Kubernetes", "AWS"}),
        ("restaurant management, nodemon", set()),
    ],
)
def test_extract_skills(text: str, expected: set[str]) -> None:
    assert extract_skills(text) == expected


def test_nice_to_have_section_is_optional() -> None:
    skills = extract_vacancy_skills("Requirements:\n- PHP, Docker\nNice to have:\n- Kubernetes\n- AWS")

    assert names(skills.required) == ["Docker", "PHP"]
    assert names(skills.optional) == ["AWS", "Kubernetes"]


def test_inline_plus_and_heading_with_skills() -> None:
    skills = extract_vacancy_skills("- Laravel\nGraphQL is a plus.\nNice to have: Terraform")

    assert names(skills.required) == ["Laravel"]
    assert names(skills.optional) == ["GraphQL", "Terraform"]


def test_perks_section_is_ignored() -> None:
    skills = extract_vacancy_skills(
        "Requirements:\n- PHP\nWhat we offer:\n- English lessons, Docker workshops"
    )

    assert names(skills.required) == ["PHP"]
    assert skills.optional == set()


def test_alternatives_form_one_group() -> None:
    skills = extract_vacancy_skills("- Laravel or Symfony\n- PostgreSQL / MySQL, Redis")

    assert names(skills.required) == ["Laravel or Symfony", "MySQL or PostgreSQL", "Redis"]


def test_a_skill_required_anywhere_is_not_optional() -> None:
    skills = extract_vacancy_skills("- Docker\n- PostgreSQL or MySQL\n- PostgreSQL\nNice to have: Docker")

    assert names(skills.required) == ["Docker", "PostgreSQL"]
    assert skills.optional == set()


def test_a_cv_implies_the_languages_behind_its_frameworks() -> None:
    skills = extract_cv_skills("4 years with Laravel and Angular, PostgreSQL in production.")

    assert {"PHP", "TypeScript", "JavaScript", "SQL"} <= skills
    # Implication is one-way: knowing PHP says nothing about Laravel.
    assert "Laravel" not in extract_cv_skills("PHP developer")


def test_a_laravel_cv_covers_a_php_requirement() -> None:
    vacancy = extract_vacancy_skills("Requirements:\n- PHP 8\n- SQL")
    config = ScoringConfig(semantic_weight=0.6, similarity_floor=0.62, similarity_ceiling=0.8)

    result = score_match(0.7, extract_cv_skills("Laravel developer, MySQL"), vacancy, config)

    assert result.missing_required == []
    assert result.matched_required == ["PHP", "SQL"]
