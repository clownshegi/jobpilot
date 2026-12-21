# JobPilot

[![CI](https://github.com/clownshegi/jobpilot/actions/workflows/ci.yml/badge.svg)](https://github.com/clownshegi/jobpilot/actions/workflows/ci.yml)
![PHP 8.4](https://img.shields.io/badge/PHP-8.4-777BB4?logo=php&logoColor=white)
![Laravel 12](https://img.shields.io/badge/Laravel-12-FF2D20?logo=laravel&logoColor=white)
![Vue 3](https://img.shields.io/badge/Vue-3-4FC08D?logo=vuedotjs&logoColor=white)
![PHPStan level 8](https://img.shields.io/badge/PHPStan-level%208-2a5ea7)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A job-search tracker with AI matching. I built it to automate my own job search:
vacancies, companies, applications and their statuses on a kanban board, plus a Python service
that compares my CV with a vacancy and explains what matches and what is missing.

![Add a vacancy, get a match score and a cover letter](docs/screenshots/demo.gif)

## Features

- [x] Vacancies, companies, applications with status history
- [x] Kanban board with drag and drop
- [x] Dashboard: how far applications get (screening, interview, offer rates from the status history) and the best-matching open vacancies
- [x] Import a vacancy by link: a queued job (Horizon + Redis) reads the page's schema.org `JobPosting` data, with SSRF protection
- [x] Real-time updates over WebSockets (Reverb): import progress, boards in other tabs refresh themselves
- [x] AI service: CV ↔ vacancy score with explanation, ranking, cover letters (Python, FastAPI, pgvector), [measured on labelled data](ai-service/eval/README.md)
- [x] Paste your CV once: every vacancy gets a match score with covered and missing skills, the list sorts by best fit
- [x] "Write a draft": a cover letter from the facts in your CV, in one of five languages
- [x] Local models (Ollama) by default, or your own API key: any OpenAI-compatible API (OpenAI, OpenRouter, Groq, gateways) or Anthropic Claude
- [x] Public demo mode: one click gives a visitor their own temporary account with sample data, deleted after a day
- [x] Bring your own key: each user can have letters written by their own OpenAI-compatible or Anthropic key (Settings → AI), stored encrypted

| Match explained on the vacancy page | Vacancies sorted by best match |
| --- | --- |
| ![Match with covered and missing skills](docs/screenshots/match.jpg) | ![Vacancies sorted by match](docs/screenshots/matches.jpg) |

| Kanban board | Import by link |
| --- | --- |
| ![Application board](docs/screenshots/board.jpg) | ![Import by link](docs/screenshots/import.jpg) |

## Tech stack

| Part | Technologies |
| --- | --- |
| Backend | Laravel 12, PHP 8.4, Horizon, Reverb |
| Frontend | Vue 3, TypeScript, Inertia, Tailwind |
| Data | PostgreSQL 17 + pgvector, Redis |
| AI service | Python, FastAPI, pgvector; Ollama or OpenAI-compatible / Anthropic APIs |
| Quality | Pest, PHPStan (Larastan), Pint, ESLint, Prettier, vue-tsc, pytest, GitHub Actions |

## Architecture

```mermaid
flowchart LR
    browser([Browser<br/>Vue 3 + Inertia])

    subgraph laravel [Laravel 12]
        web[Controllers<br/>Form Requests, Policies]
        actions[Actions]
        horizon[Horizon workers<br/>queues: default, ai]
    end

    subgraph ai ["ai-service (FastAPI)"]
        api[/v1 API/]
        scorer[Skill dictionary<br/>+ scorer]
    end

    redis[(Redis<br/>queues, cache)]
    pg[(PostgreSQL 17<br/>app tables + ai.vacancy_embeddings<br/>pgvector)]
    reverb[Reverb<br/>WebSockets]
    ollama[[Models: Ollama by default<br/>or an OpenAI-compatible / Anthropic API]]
    jobsite[(Job sites)]

    browser -- HTTP --> web --> actions
    actions -- dispatch --> redis --> horizon
    actions --> pg
    horizon -- import by link --> jobsite
    horizon -- bearer token --> api
    api --> scorer
    api -- embeddings, letters --> ollama
    api -- vectors --> pg
    horizon -- results --> pg
    horizon -- events --> reverb -- live updates --> browser
```

- **Laravel owns users and data.** It decides what a user may see and passes only those vacancy ids to the AI service.
- **The AI service is stateless apart from a vector cache** in its own Postgres schema. It can be restarted,
  swapped or scaled on its own.
- **Everything slow runs in the queue**: importing a page, scoring, writing a letter. Results reach open tabs over Reverb.

Scoring a vacancy (a cover letter goes the same way, on the same `ai` queue):

```mermaid
sequenceDiagram
    actor U as User
    participant L as Laravel
    participant Q as Horizon (ai queue)
    participant A as ai-service
    participant O as Ollama
    U->>L: save vacancy or CV
    L->>Q: VacancyObserver queues MatchVacancy
    L-->>U: page shows "Scoring…"
    Q->>A: POST /v1/match (CV, vacancy, id)
    A->>O: embed CV (vacancy vector cached in pgvector)
    A-->>Q: score, verdict, skills, explanation
    Q->>L: save to vacancy_matches
    L-->>U: VacancyMatchUpdated over Reverb, badge updates
```

Design decisions and their trade-offs: [docs/decisions.md](docs/decisions.md).

Where things live:

| Path | What |
| --- | --- |
| `app/Actions` | Business logic, one class per use case (`CreateVacancy`, `MoveJobApplication`, `ImportVacancy`) |
| `app/Services/JobPosting` | Parsing a job page into a `JobPosting` DTO |
| `app/Services/Ai`, `app/Jobs` | Client for the AI service and the queued jobs that call it (`MatchVacancy`, `GenerateCoverLetter`) |
| `app/Observers` | `VacancyObserver`: re-scores a vacancy whenever its text changes |
| `app/Http` | Thin controllers, Form Requests, API Resources |
| `resources/js/pages` | Inertia pages (Vue 3 + TypeScript) |
| `tests/Feature`, `tests/Unit` | Pest tests, run against Postgres |
| `ai-service/` | Python AI service: matching, embeddings, cover letters ([README](ai-service/README.md)) |

## Getting started

Requirements: PHP 8.4, Composer, Node 22+, Docker, and for the AI features either [Ollama](https://ollama.com)
with `nomic-embed-text` and `qwen2.5:14b`, or an API key (OpenAI-compatible or Anthropic),
see [ai-service/README.md](ai-service/README.md#using-a-hosted-api).
Postgres, Redis, the Horizon queue worker and the Reverb WebSocket server all run in Docker,
so the queue works on Windows too (Horizon needs the `pcntl` extension, which Windows PHP lacks).

```bash
git clone https://github.com/clownshegi/jobpilot.git
cd jobpilot
cp .env.example .env
composer install
npm install
php artisan key:generate
ollama pull nomic-embed-text && ollama pull qwen2.5:14b
docker compose up -d        # Postgres (pgvector), Redis, Horizon, Reverb, AI service, Mailpit
php artisan migrate --seed  # demo data with a CV: demo@jobpilot.test / password
composer run dev            # app + Vite at http://localhost:8000, queue dashboard at /horizon
                            # emails (sign-up verification) land in Mailpit: http://localhost:8025
```

### Deploying

`docker-compose.prod.yml` runs the whole stack on one server with HTTPS (FrankenPHP and Let's Encrypt).
In demo mode every visitor gets a temporary account with sample data. See [docs/deploy.md](docs/deploy.md).

## Code quality

Every push runs the same checks in [GitHub Actions](.github/workflows/ci.yml):

```bash
vendor/bin/pest             # feature and unit tests (Postgres database jobpilot_testing)
composer analyse            # PHPStan level 8, no baseline
vendor/bin/pint --test      # PHP code style
npm run lint                # ESLint
npm run format:check        # Prettier
npm run types               # vue-tsc

cd ai-service
pytest                      # AI service tests (Postgres)
ruff check . && mypy app eval tests
```

## Roadmap

- **v0.1** ✅ tracker: CRUD, kanban, import by URL, realtime, PHPStan ([changelog](CHANGELOG.md))
- **v0.2** ✅ AI: Python service (embeddings, matching, cover letters, evaluation), match scores and cover letters in the app
- **v0.3** ✅ hosted AI APIs (OpenAI-compatible, Anthropic), your own API key for letters, application funnel on the dashboard
- **Next:** a held-out evaluation set from real imported vacancies, skill synonyms learned from them

## License

[MIT](LICENSE)
