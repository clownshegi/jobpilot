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

![Application board](docs/screenshots/board.jpg)

> 🚧 v0.1 covers the tracker. The AI service is ready; wiring it into the app is next, see [Roadmap](#roadmap).

## Features

- [x] Vacancies, companies, applications with status history
- [x] Kanban board with drag and drop
- [x] Import a vacancy by link: a queued job (Horizon + Redis) reads the page's schema.org `JobPosting` data, with SSRF protection
- [x] Real-time updates over WebSockets (Reverb): import progress, boards in other tabs refresh themselves
- [x] AI service: CV ↔ vacancy score with explanation, ranking, cover letters (Python, FastAPI, pgvector, Ollama), [measured on labelled data](ai-service/eval/README.md)
- [ ] AI features in the app: match score on vacancies, "draft a cover letter" button (Laravel ↔ Python via the queue)

| Import by link | Vacancy with status history |
| --- | --- |
| ![Import by link](docs/screenshots/import.jpg) | ![Vacancy page](docs/screenshots/vacancy.jpg) |

## Tech stack

| Part | Technologies |
| --- | --- |
| Backend | Laravel 12, PHP 8.4, Horizon, Reverb |
| Frontend | Vue 3, TypeScript, Inertia, Tailwind |
| Data | PostgreSQL 17 + pgvector, Redis |
| AI service | Python, FastAPI, pgvector, Ollama |
| Quality | Pest, PHPStan (Larastan), Pint, ESLint, Prettier, vue-tsc, pytest, GitHub Actions |

## Architecture

_Full diagram coming with the AI service._ Design decisions and their trade-offs are in [docs/decisions.md](docs/decisions.md).

Importing a vacancy by link:

```
browser ──POST /vacancy-imports──▶ Laravel ──job──▶ Redis queue ──▶ Horizon worker
   ▲                                                                   │ fetch page, parse JSON-LD,
   │                                                                   │ create vacancy
   └──────────── WebSocket (Reverb): import status, board changed ◀────┘
```

Where things live:

| Path | What |
| --- | --- |
| `app/Actions` | Business logic, one class per use case (`CreateVacancy`, `MoveJobApplication`, `ImportVacancy`) |
| `app/Services/JobPosting` | Parsing a job page into a `JobPosting` DTO |
| `app/Http` | Thin controllers, Form Requests, API Resources |
| `resources/js/pages` | Inertia pages (Vue 3 + TypeScript) |
| `tests/Feature`, `tests/Unit` | Pest tests, run against Postgres |
| `ai-service/` | Python AI service: matching, embeddings, cover letters ([README](ai-service/README.md)) |

## Getting started

Requirements: PHP 8.4, Composer, Node 22+, Docker, and [Ollama](https://ollama.com) with
`nomic-embed-text` and `qwen2.5:14b` for the AI features.
Postgres, Redis, the Horizon queue worker and the Reverb WebSocket server all run in Docker,
so the queue works on Windows too (Horizon needs the `pcntl` extension, which Windows PHP lacks).

```bash
git clone https://github.com/clownshegi/jobpilot.git
cd jobpilot
cp .env.example .env
composer install
npm install
php artisan key:generate
docker compose up -d        # Postgres (pgvector), Redis, Horizon, Reverb, AI service
php artisan migrate --seed  # demo data: demo@jobpilot.test / password
composer run dev            # app + Vite at http://localhost:8000, queue dashboard at /horizon
```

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
- **v0.2** AI: ✅ Python service (embeddings, matching, cover letters, evaluation); Laravel ↔ Python integration, one-command `docker compose up`

## License

[MIT](LICENSE)
