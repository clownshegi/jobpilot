"""
Skill extraction from free text with a curated dictionary.

A dictionary is deliberately simple: the result is explainable ("you lack Kubernetes")
and testable, which an LLM-based extractor is not. Embeddings cover the fuzzy part of matching.
"""

import re
from dataclasses import dataclass, field
from typing import Literal

# Canonical name -> aliases (lower case). Order does not matter.
SKILLS: dict[str, tuple[str, ...]] = {
    "PHP": ("php",),
    "Laravel": ("laravel",),
    "Symfony": ("symfony",),
    "Python": ("python",),
    "FastAPI": ("fastapi",),
    "Django": ("django",),
    "Flask": ("flask",),
    "JavaScript": ("javascript", "js", "es6"),
    "TypeScript": ("typescript", "ts"),
    "Vue": ("vue", "vue.js", "vuejs", "vue 3", "nuxt"),
    "React": ("react", "react.js", "reactjs", "next.js"),
    "Angular": ("angular",),
    "Node.js": ("node.js", "nodejs", "node"),
    "Inertia": ("inertia", "inertia.js"),
    "Tailwind": ("tailwind", "tailwindcss"),
    "HTML/CSS": ("html", "css", "html5", "css3", "scss"),
    "SQL": ("sql",),
    "PostgreSQL": ("postgresql", "postgres", "pgsql"),
    "MySQL": ("mysql", "mariadb"),
    "MongoDB": ("mongodb", "mongo"),
    "Redis": ("redis",),
    "Elasticsearch": ("elasticsearch", "opensearch"),
    "RabbitMQ": ("rabbitmq",),
    "Kafka": ("kafka",),
    "Docker": ("docker", "docker compose", "docker-compose"),
    "Kubernetes": ("kubernetes", "k8s"),
    "AWS": ("aws", "amazon web services"),
    "GCP": ("gcp", "google cloud"),
    "Azure": ("azure",),
    "Terraform": ("terraform",),
    "Linux": ("linux",),
    "Nginx": ("nginx",),
    "Git": ("git",),
    "CI/CD": ("ci/cd", "github actions", "gitlab ci", "jenkins"),
    "REST API": ("rest", "restful", "rest api", "rest apis"),
    "GraphQL": ("graphql",),
    "Microservices": ("microservices", "microservice"),
    "Testing": ("phpunit", "pest", "pytest", "jest", "vitest", "unit tests", "unit testing", "tdd"),
    "Queues": ("queue", "queues", "horizon", "celery"),
    "WebSockets": ("websocket", "websockets", "reverb", "socket.io"),
    "Go": ("golang",),
    "Java": ("java", "spring", "spring boot"),
    "C#": ("c#", ".net", "dotnet", "asp.net"),
    "Rust": ("rust",),
    "Machine learning": ("machine learning", "ml", "scikit-learn", "sklearn"),
    "Deep learning": ("deep learning", "pytorch", "tensorflow"),
    "LLM": ("llm", "llms", "large language models", "openai", "ollama", "prompt engineering"),
    "RAG": ("rag", "retrieval-augmented generation", "retrieval augmented generation"),
    "Vector search": ("pgvector", "vector database", "embeddings", "faiss", "qdrant", "pinecone"),
    "Data analysis": ("pandas", "numpy", "data analysis"),
    "English": ("english",),
}

# Experience with the key implies the values: a Laravel developer writes PHP, a Postgres user writes SQL.
# Only used for the CV. A vacancy asking for Laravel does not mean any PHP framework will do.
IMPLIES: dict[str, tuple[str, ...]] = {
    "Laravel": ("PHP",),
    "Symfony": ("PHP",),
    "Django": ("Python",),
    "FastAPI": ("Python",),
    "Flask": ("Python",),
    "TypeScript": ("JavaScript",),
    "Vue": ("JavaScript",),
    "React": ("JavaScript",),
    "Angular": ("TypeScript",),
    "Node.js": ("JavaScript",),
    "PostgreSQL": ("SQL",),
    "MySQL": ("SQL",),
    "Kubernetes": ("Docker",),
    "RAG": ("LLM",),
}

_ALIAS_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    # Lookarounds instead of \b: "c#", ".net" and "node.js" work, and "java" does not match "javascript".
    (name, re.compile(r"(?<![\w+#.])" + re.escape(alias) + r"(?![\w+#]|\.\w)"))
    for name, aliases in SKILLS.items()
    for alias in sorted(aliases, key=len, reverse=True)
]

_OPTIONAL_HEADING = re.compile(
    r"nice to have|nice-to-have|would be a plus|is a plus|bonus|preferred|optional"
)
# Headings: "Requirements:", "## Nice to have", "**What we offer:**".
_HEADING = re.compile(r"^(?:#+\s*.{2,60}|\**[^.!?:]{2,60}:\**)$")
# Perks and company blurbs ("English lessons", "we use Jira") are not requirements.
_IGNORED_HEADING = re.compile(r"we offer|benefits|perks|about us|about the company|why join")
_OPTIONAL_INLINE = re.compile(r"\b(?:is a plus|would be a plus|nice to have|a bonus|preferred|optional)\b")


def extract_skills(text: str) -> set[str]:
    lowered = text.lower()
    return {name for name, pattern in _ALIAS_PATTERNS if pattern.search(lowered)}


def extract_cv_skills(text: str) -> set[str]:
    """Skills named in a CV plus the ones they imply (Laravel -> PHP, Angular -> TypeScript -> JavaScript)."""
    skills = extract_skills(text)
    pending = list(skills)
    while pending:
        for implied in IMPLIES.get(pending.pop(), ()):
            if implied not in skills:
                skills.add(implied)
                pending.append(implied)
    return skills


SkillGroup = frozenset[str]
"""One requirement: a single skill, or alternatives such as "PostgreSQL or MySQL"."""

# A requirement list item ends at a comma, semicolon or "and"; "or" and "/" join alternatives.
_ITEM_SEPARATOR = re.compile(r"[,;]|\band\b|\s&\s")
_ALTERNATIVE = re.compile(r"\bor\b|(?<=\w)\s*/\s*(?=\w)")


@dataclass(frozen=True)
class VacancySkills:
    required: set[SkillGroup] = field(default_factory=set)
    optional: set[SkillGroup] = field(default_factory=set)


def extract_vacancy_skills(text: str) -> VacancySkills:
    """
    Turns a vacancy into required and optional ("nice to have") skill groups.

    A line counts as optional when it sits under a "Nice to have" style heading or says
    "is a plus" itself; lines under "What we offer" or "About us" are skipped.
    "PostgreSQL or MySQL" becomes one group satisfied by either skill.
    A skill that is required anywhere is not listed as optional.
    """
    required: set[SkillGroup] = set()
    optional: set[SkillGroup] = set()
    block: Literal["required", "optional", "ignored"] = "required"

    for raw_line in text.splitlines():
        line = raw_line.strip().lower()
        if not line:
            continue

        is_heading = _HEADING.match(line) or (len(line) <= 40 and _OPTIONAL_HEADING.search(line))
        if is_heading:
            if _OPTIONAL_HEADING.search(line):
                block = "optional"
            elif _IGNORED_HEADING.search(line):
                block = "ignored"
            else:
                block = "required"
            # No `continue`: "Nice to have: Terraform" names skills on the heading line itself.

        if block == "ignored":
            continue
        target = optional if block == "optional" or _OPTIONAL_INLINE.search(line) else required
        target.update(_skill_groups(line))

    required = _drop_redundant(required)
    required_skills = set().union(*required) if required else set()
    optional = {group for group in _drop_redundant(optional) if not group & required_skills}
    return VacancySkills(required=required, optional=optional)


def _skill_groups(line: str) -> list[SkillGroup]:
    groups: list[SkillGroup] = []
    for item in _ITEM_SEPARATOR.split(line):
        skills = extract_skills(item)
        if len(skills) > 1 and _ALTERNATIVE.search(item):
            groups.append(frozenset(skills))
        else:
            groups.extend(frozenset({skill}) for skill in skills)
    return groups


def _drop_redundant(groups: set[SkillGroup]) -> set[SkillGroup]:
    """If "PostgreSQL" alone is required, "PostgreSQL or MySQL" adds nothing."""
    return {group for group in groups if not any(other < group for other in groups)}


def describe(group: SkillGroup) -> str:
    return " or ".join(sorted(group))
