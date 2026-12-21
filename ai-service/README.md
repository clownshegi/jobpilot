# JobPilot AI service

A small FastAPI service that JobPilot's Laravel app calls through its queue. It does three things:

1. **Embeds vacancies** into Postgres with pgvector, and re-embeds only when the text or model changes.
2. **Matches a CV against a vacancy.** It returns a 0–100 score, a verdict, and an explanation of
   which required and nice-to-have skills are covered or missing.
3. **Drafts a cover letter** with an LLM. The letter uses only facts from the CV.

Models run locally through Ollama by default. Embeddings and letters can each come from a hosted API instead:
any OpenAI-compatible one, or Anthropic for letters.

It stores no users and no CVs, only vacancy ids and vectors. Laravel owns the data and passes in the
vacancy ids a user is allowed to see.

## API

Interactive docs are at `http://localhost:8100/docs`. Every `/v1` route needs `Authorization: Bearer <AI_API_TOKEN>`.

| Method | Path | What it does |
| --- | --- | --- |
| `GET` | `/health` | Database and model configuration (no token needed) |
| `PUT` | `/v1/vacancies/{id}/embedding` | Create or refresh a vacancy's embedding: `created` / `updated` / `unchanged` |
| `DELETE` | `/v1/vacancies/{id}/embedding` | Forget a deleted vacancy |
| `POST` | `/v1/match` | Score a CV against a vacancy and explain the score |
| `POST` | `/v1/rank` | Order the given vacancy ids by similarity to a CV (pgvector HNSW index) |
| `POST` | `/v1/cover-letter` | Draft a cover letter; an optional `generator` (provider, model, API key) uses the user's own key |

```bash
curl -s localhost:8100/v1/match \
  -H "Authorization: Bearer jobpilot-local-token" -H "Content-Type: application/json" \
  -d '{"cv": "PHP developer, 3 years of Laravel, PostgreSQL, Redis, Docker. REST APIs, queues, Pest tests.",
       "vacancy": {"title": "Middle Laravel Developer",
                   "description": "Requirements:\n- Laravel\n- PostgreSQL or MySQL\nNice to have: Kubernetes"}}'
```

```json
{
  "score": 66,
  "verdict": "partial",
  "similarity": 0.7212,
  "semantic": 0.562,
  "skill_coverage": 0.8,
  "skills": {
    "matched_required": ["Laravel", "PostgreSQL"],
    "missing_required": [],
    "matched_optional": [],
    "missing_optional": ["Kubernetes"]
  },
  "explanation": [
    "Your CV is related to this vacancy, with a different focus in places.",
    "You cover 2 of 2 required skills."
  ],
  "model": "nomic-embed-text"
}
```

A one-line CV is only "partial": it shares little text with the vacancy, so the semantic part stays low.

## How the score works

```
score = 0.6 × semantic + 0.4 × skill coverage
```

- **Semantic.** This is the cosine similarity between the CV and vacancy embeddings
  (`nomic-embed-text`, 768 dimensions), rescaled from [0.62, 0.80] to 0..1.
- **Skill coverage.** This is the share of the vacancy's skills found in the CV, using a curated
  dictionary of about 50 skills with aliases (`k8s` → Kubernetes).
  - Skills under "Nice to have" count half.
  - "PostgreSQL or MySQL" is satisfied by either skill.
  - Perks such as "English lessons" are ignored.
  - A CV's frameworks imply their languages: Laravel covers a PHP requirement, Angular covers TypeScript
    and JavaScript. This only works one way, so a vacancy asking for Laravel is not satisfied by "PHP".

The weights and the rescaling range come from [eval/](eval/README.md), a labelled set of 72 CV/vacancy
pairs. The blend ranks better than either signal alone: NDCG@5 0.95, against 0.87 for embeddings only.

## Running

With Docker, from the repository root, the service uses Ollama on the host:

```bash
ollama pull nomic-embed-text && ollama pull qwen2.5:14b
docker compose up -d ai
```

No local Ollama? Run it in Docker instead and pull the models into it:

```bash
docker compose --profile ollama up -d ollama
docker compose exec ollama ollama pull nomic-embed-text
docker compose exec ollama ollama pull qwen2.5:14b
AI_OLLAMA_URL=http://ollama:11434 docker compose up -d ai
```

Locally, with Python 3.12 or newer:

```bash
cd ai-service
python -m venv .venv && .venv/bin/pip install -e ".[dev]"   # Windows: .venv\Scripts\pip
cp .env.example .env
python -m app                  # http://localhost:8100/docs
```

`python -m app` rather than `uvicorn` keeps psycopg's async driver working on Windows, which needs a selector event loop.

## Configuration

All settings are `AI_*` environment variables. See [app/config.py](app/config.py).

| Variable | Default | |
| --- | --- | --- |
| `AI_DATABASE_URL` | `postgresql://jobpilot:secret@127.0.0.1:5432/jobpilot` | Tables live in the `ai` schema |
| `AI_API_TOKEN` | none | Shared secret with Laravel; no auth when unset |
| `AI_EMBEDDING_PROVIDER` | `ollama` | `ollama`, `openai` (any OpenAI-compatible API) or `fake` (offline hashing embedder) |
| `AI_EMBEDDING_MODEL` | `nomic-embed-text` | Change `AI_EMBEDDING_DIMENSIONS` with it |
| `AI_GENERATION_PROVIDER` | `ollama` | `ollama`, `openai`, `anthropic` or `fake` (template letters) |
| `AI_GENERATION_MODEL` | `qwen2.5:14b` | A model of the chosen provider |
| `AI_OPENAI_BASE_URL`, `AI_OPENAI_API_KEY` | OpenAI, none | Any OpenAI-compatible API; local servers need no key |
| `AI_ANTHROPIC_API_KEY` | none | Required for `anthropic` |
| `AI_SEMANTIC_WEIGHT`, `AI_SIMILARITY_FLOOR`, `AI_SIMILARITY_CEILING` | 0.6, 0.62, 0.80 | Tuned for `nomic-embed-text` |

## Using a hosted API

Copy [.env.example](.env.example) to `ai-service/.env` and fill in a provider. Docker Compose reads that file
too, and git ignores it, so keys stay on your machine.

```bash
# Letters by Claude, embeddings still local
AI_GENERATION_PROVIDER=anthropic
AI_GENERATION_MODEL=claude-sonnet-5-5
AI_ANTHROPIC_API_KEY=sk-ant-...

# Or letters by any OpenAI-compatible API (OpenRouter shown)
AI_GENERATION_PROVIDER=openai
AI_OPENAI_BASE_URL=https://openrouter.ai/api/v1
AI_OPENAI_API_KEY=sk-or-...
AI_GENERATION_MODEL=openai/gpt-4o-mini
```

Then `docker compose up -d ai` and check `http://localhost:8100/health`.

**Changing the embedding model needs two more steps.**
1. Every model has its own vector size and similarity range. `text-embedding-3-small` can return 768
   dimensions on request, so it fits the existing table. For another size, set `AI_EMBEDDING_DIMENSIONS`;
   the service refuses to start until you drop the old table (it tells you how).
2. Recalibrate the score: `python -m eval.evaluate --calibrate` prints the `AI_SIMILARITY_*` and
   `AI_SEMANTIC_WEIGHT` values that fit the new model best on the labelled set.

Vacancies are re-embedded automatically the next time they are scored, because each vector records its model.

A hosted API receives the CV and vacancy text. With Ollama nothing leaves the machine.

## Quality

```bash
pytest                    # 36 tests; API tests run against Postgres (AI_TEST_DATABASE_URL)
ruff check . && ruff format --check .
mypy app eval tests       # strict
python -m eval.evaluate   # match quality on the labelled set
```
