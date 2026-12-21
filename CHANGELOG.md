# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Production setup: one Docker image (FrankenPHP) for the web server, Horizon, Reverb and the scheduler,
  `docker-compose.prod.yml` with automatic HTTPS, a server setup script and a deployment guide
  (`docs/deploy.md`). Runs on x86 and ARM.
- Public demo mode (`DEMO_MODE`): "Try the demo" creates a temporary account with sample data instead of
  sign-up. Accounts are deleted after a day, and each gets a few cover letters.

### Changed

- Match scoring infers languages from a CV's frameworks: a CV that says "Laravel" now covers a PHP
  requirement instead of being told PHP is missing.

## [0.3.0] - 2026-12-21

Hosted AI APIs, your own API key for cover letters, and a dashboard that shows how the search is going.

### Added

- Hosted AI APIs as an alternative to local models: any OpenAI-compatible API (OpenAI, OpenRouter, Groq,
  gateways, LM Studio) for embeddings and letters, Anthropic Claude for letters. Chosen separately with
  `AI_EMBEDDING_PROVIDER` / `AI_GENERATION_PROVIDER`; keys live in `ai-service/.env`.
- Settings → AI: users can have cover letters written with their own OpenAI-compatible or Anthropic API key.
  The key is encrypted at rest, never sent back to the browser, and the API address must be a public https URL.
- A failed letter shows the provider's reason (invalid key, unknown model) instead of a generic error.
- `python -m eval.evaluate --calibrate` suggests score settings for a new embedding model.
- Dashboard: how far applications get (sent → screening → interview → offer, from the status history,
  rejections included) and the best-matching open vacancies.
- Mailpit catches local email (sign-up verification) at http://localhost:8025.

## [0.2.0] - 2026-12-21

AI matching: a Python service scores vacancies against your CV and drafts cover letters.

### Added

- AI service (`ai-service/`, Python + FastAPI): vacancy embeddings in pgvector, CV ↔ vacancy match score
  with an explanation of covered and missing skills, ranking of vacancies for a CV, cover-letter drafts
  via Ollama. Runs in Docker Compose; tested with pytest, Ruff and mypy in CI.
- Evaluation of match quality on 72 labelled CV/vacancy pairs (`python -m eval.evaluate`).
- CV page in Settings. Saving it scores every vacancy against the CV in the background.
- Match score on the vacancy list, board and vacancy page, with covered and missing skills; sort by best match.
- Cover-letter drafts on the vacancy page in English, Czech, German, Polish or Ukrainian.
- Scores and letters are computed by queued jobs on a separate `ai` queue and arrive over WebSockets.
- Demo data now includes a CV and realistic vacancy descriptions.
- README: architecture diagrams and a demo GIF.

## [0.1.0] - 2026-12-21

First release: the tracker part of JobPilot.

### Added

- Vacancies, companies and applications, scoped to the signed-in user, with search and status filter.
- Kanban board with drag and drop; every status change is stored in the application history.
- Dashboard with counts per status and recently added vacancies.
- Import a vacancy by link: a queued job (Horizon + Redis) reads the page's schema.org `JobPosting`
  data, falls back to Open Graph tags, and blocks private and local addresses (SSRF protection).
- Real-time updates over WebSockets (Reverb): import progress and board changes from other tabs.
- Landing page and JobPilot branding.
- Docker Compose for Postgres (pgvector), Redis, Horizon and Reverb; demo seed data.
- CI on GitHub Actions: Pint, PHPStan (level 8), ESLint, Prettier, vue-tsc and Pest on Postgres.

[Unreleased]: https://github.com/clownshegi/jobpilot/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/clownshegi/jobpilot/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/clownshegi/jobpilot/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/clownshegi/jobpilot/releases/tag/v0.1.0
