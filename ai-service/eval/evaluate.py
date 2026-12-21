"""
Measures match quality on hand-labelled CV/vacancy pairs (eval/dataset.json).

    python -m eval.evaluate                    # nomic-embed-text via Ollama
    python -m eval.evaluate --provider fake    # offline lexical baseline, no model needed
    python -m eval.evaluate --write            # also save the report to eval/RESULTS.md

For each CV the vacancies are ranked by score and compared with the labels:

- NDCG@5: are the best-fitting vacancies at the top of the list? (1.0 = perfect order)
- Pairwise accuracy: for two vacancies with different labels, how often the better one scores higher.
- Spearman: rank correlation between scores and labels over all pairs.
- Verdict accuracy: how often strong/partial/weak equals the label 2/1/0; this checks calibration.
"""

import argparse
import asyncio
import json
import math
from dataclasses import dataclass
from datetime import date
from itertools import combinations
from pathlib import Path

import httpx
import numpy as np

from app.config import Settings
from app.matching.scorer import ScoringConfig, cosine_similarity, score_match
from app.matching.skills import VacancySkills, extract_skills, extract_vacancy_skills
from app.providers.base import Embedder
from app.providers.fake import HashingEmbedder
from app.providers.ollama import OllamaEmbedder
from app.schemas import Vacancy

HERE = Path(__file__).parent
VERDICT_LABEL = {"strong": 2, "partial": 1, "weak": 0}


@dataclass(frozen=True)
class Pair:
    cv: str
    vacancy: str
    label: int
    similarity: float
    cv_skills: set[str]
    vacancy_skills: VacancySkills


@dataclass(frozen=True)
class Scored:
    pair: Pair
    score: float
    verdict_label: int


async def build_pairs(embedder: Embedder) -> list[Pair]:
    dataset = json.loads((HERE / "dataset.json").read_text(encoding="utf-8"))
    cvs: dict[str, str] = dataset["cvs"]
    vacancies = [
        (item["id"], item["labels"], Vacancy(**{k: item[k] for k in ("title", "company", "description")}))
        for item in dataset["vacancies"]
    ]

    cv_vectors = dict(zip(cvs, await embedder.embed(list(cvs.values()), kind="query"), strict=True))
    vacancy_vectors = await embedder.embed([v.as_text() for _, _, v in vacancies], kind="document")

    return [
        Pair(
            cv=cv_id,
            vacancy=vacancy_id,
            label=labels[cv_id],
            similarity=cosine_similarity(cv_vectors[cv_id], vector),
            cv_skills=extract_skills(cv_text),
            vacancy_skills=extract_vacancy_skills(vacancy.as_text()),
        )
        for (vacancy_id, labels, vacancy), vector in zip(vacancies, vacancy_vectors, strict=True)
        for cv_id, cv_text in cvs.items()
    ]


def score_all(pairs: list[Pair], config: ScoringConfig) -> list[Scored]:
    scored = []
    for pair in pairs:
        result = score_match(pair.similarity, pair.cv_skills, pair.vacancy_skills, config)
        scored.append(Scored(pair, result.score, VERDICT_LABEL[result.verdict]))
    return scored


def raw_similarity(pairs: list[Pair]) -> list[Scored]:
    """Ranks by plain cosine similarity: no rescaling, so no verdicts."""
    return [Scored(pair, pair.similarity, -1) for pair in pairs]


def ndcg_at(k: int, items: list[Scored]) -> float:
    def dcg(labels: list[int]) -> float:
        return sum((2**label - 1) / math.log2(rank + 2) for rank, label in enumerate(labels[:k]))

    ranked = [s.pair.label for s in sorted(items, key=lambda s: (-s.score, s.pair.vacancy))]
    ideal = dcg(sorted(ranked, reverse=True))
    return dcg(ranked) / ideal if ideal else 1.0


def pairwise_accuracy(items: list[Scored]) -> float:
    hits, total = 0.0, 0
    for a, b in combinations(items, 2):
        if a.pair.label == b.pair.label:
            continue
        better, worse = (a, b) if a.pair.label > b.pair.label else (b, a)
        total += 1
        hits += 1.0 if better.score > worse.score else 0.5 if better.score == worse.score else 0.0
    return hits / total if total else 1.0


def spearman(x: list[float], y: list[float]) -> float:
    def ranks(values: list[float]) -> np.ndarray:
        order = np.argsort(values, kind="stable")
        result = np.empty(len(values))
        result[order] = np.arange(len(values), dtype=float)
        for value in set(values):  # average rank for ties
            mask = np.asarray(values) == value
            result[mask] = result[mask].mean()
        return result

    rx, ry = ranks(x), ranks(y)
    if rx.std() == 0 or ry.std() == 0:
        return math.nan  # all scores equal, e.g. everything clamped to 0
    return float(np.corrcoef(rx, ry)[0, 1])


def evaluate(scored: list[Scored]) -> dict[str, float]:
    by_cv: dict[str, list[Scored]] = {}
    for item in scored:
        by_cv.setdefault(item.pair.cv, []).append(item)

    return {
        "ndcg@5": float(np.mean([ndcg_at(5, items) for items in by_cv.values()])),
        "pairwise": float(np.mean([pairwise_accuracy(items) for items in by_cv.values()])),
        "spearman": spearman([s.score for s in scored], [s.pair.label for s in scored]),
        "verdict": float(np.mean([s.verdict_label == s.pair.label for s in scored])),
    }


def similarity_by_label(pairs: list[Pair]) -> dict[int, tuple[float, float, float]]:
    stats = {}
    for label in (0, 1, 2):
        values = [p.similarity for p in pairs if p.label == label]
        stats[label] = (min(values), float(np.mean(values)), max(values))
    return stats


def report(model: str, pairs: list[Pair], settings: Settings) -> str:
    floor, ceiling = settings.similarity_floor, settings.similarity_ceiling
    configs: list[tuple[str, float | None]] = [
        ("Raw cosine similarity", None),
        ("Embeddings only", 1.0),
        ("Skills only", 0.0),
    ] + [(f"Combined, semantic weight {w}", w) for w in (0.3, 0.4, 0.5, 0.6, 0.7)]

    lines = [
        f"# Match quality: {model}",
        "",
        f"{date.today().isoformat()}, {len(pairs)} labelled pairs "
        f"({len({p.cv for p in pairs})} CVs x {len({p.vacancy for p in pairs})} vacancies), "
        f"similarity rescaled from [{floor}, {ceiling}]. Generated by `python -m eval.evaluate`.",
        "",
        "| Scoring | NDCG@5 | Pairwise acc. | Spearman | Verdict acc. |",
        "| --- | --- | --- | --- | --- |",
    ]
    for name, weight in configs:
        if weight is None:
            metrics = evaluate(raw_similarity(pairs))
            metrics["verdict"] = math.nan
        else:
            metrics = evaluate(score_all(pairs, ScoringConfig(weight, floor, ceiling)))
        current = " **(current)**" if weight == settings.semantic_weight else ""
        cells = " | ".join("n/a" if math.isnan(v) else f"{v:.3f}" for v in metrics.values())
        lines.append(f"| {name}{current} | {cells} |")

    lines += ["", "Cosine similarity of CV and vacancy by label (min / mean / max):", ""]
    for label, (low, mean, high) in similarity_by_label(pairs).items():
        lines.append(f"- label {label}: {low:.3f} / {mean:.3f} / {high:.3f}")
    return "\n".join(lines) + "\n"


async def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m eval.evaluate")
    parser.add_argument("--provider", choices=["ollama", "fake"], default="ollama")
    parser.add_argument("--write", action="store_true", help="save the report to eval/RESULTS.md")
    args = parser.parse_args()

    settings = Settings()
    async with httpx.AsyncClient(base_url=settings.ollama_url, timeout=settings.request_timeout) as http:
        embedder: Embedder = (
            HashingEmbedder(settings.embedding_dimensions)
            if args.provider == "fake"
            else OllamaEmbedder(http, settings.embedding_model, settings.embedding_dimensions)
        )
        pairs = await build_pairs(embedder)

    text = report(embedder.model, pairs, settings)
    print(text)
    if args.write:
        (HERE / "RESULTS.md").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    asyncio.run(main())
