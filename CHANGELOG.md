# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- AI service (`ai-service/`, Python + FastAPI): vacancy embeddings in pgvector, CV ↔ vacancy match score
  with an explanation of covered and missing skills, ranking of vacancies for a CV, cover-letter drafts
  via Ollama. Runs in Docker Compose; tested with pytest, Ruff and mypy in CI.
- Evaluation of match quality on 72 labelled CV/vacancy pairs (`python -m eval.evaluate`).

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

[Unreleased]: https://github.com/clownshegi/jobpilot/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/clownshegi/jobpilot/releases/tag/v0.1.0
