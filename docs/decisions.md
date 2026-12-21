# Design decisions

Short records of non-obvious choices: the context, what was decided, and what else was considered.

## 1. Vacancy and application are separate models

**Context.** A vacancy is data about a job (title, company, salary, description); an application is my
progress with it (status, position on the board, notes, history).

**Decision.** `Vacancy` has one `JobApplication`. The class is not called `Application` to avoid
confusion with `Illuminate\Foundation\Application`.

**Alternatives.** A `status` column on `vacancies` — simpler, but mixes posting data that the AI service
will read with pipeline state that only the board cares about.

## 2. Board order is an integer `position` per column, renumbered on every move

**Context.** Drag and drop needs a stable order inside each status column.

**Decision.** `MoveJobApplication` inserts the card at the requested index and renumbers the source and
target columns inside one transaction, with `SELECT … FOR UPDATE` on the affected rows.

**Alternatives.** Fractional or gapped positions (no renumbering, occasional rebalancing) scale better for
thousands of cards per column; a personal job search has dozens, so plain renumbering is simpler and
always consistent.

## 3. Status history is its own table

**Decision.** Every status change writes an `application_status_changes` row (from → to, timestamp).

**Why.** It powers the history on the vacancy page now and a funnel later ("how many applications reached
an interview, and how long it took").

## 4. Import by link reads schema.org `JobPosting` (JSON-LD) first

**Context.** Every job board has different markup; scraping each one breaks with every redesign.

**Decision.** Most job boards embed schema.org `JobPosting` as JSON-LD for Google for Jobs, so the importer
reads that (title, company, location, salary, remote flag, description). Pages without it fall back to
Open Graph / meta tags. Parsing uses PHP 8.4's HTML5 parser (`Dom\HTMLDocument`).

**Alternatives.** Per-site scrapers (fragile); sending the page to an LLM to extract fields (planned as a
fallback once the AI service exists); a browser extension that sends the page from the user's own session
(the only way around sites that block bots, such as LinkedIn).

## 5. SSRF protection for imports

**Context.** The server fetches a URL that the user typed. Without checks, an import could be pointed at
`http://127.0.0.1:6379`, the Docker network or a cloud metadata endpoint (`169.254.169.254`).

**Decision.** `UrlGuard` allows only http(s) URLs whose host resolves exclusively to public addresses. It
runs at validation time, again right before the fetch, and on every redirect target (Guzzle's
`on_redirect` hook), since a public page can redirect to an internal one.

**Known limit.** DNS rebinding between the check and the request is still possible; a full fix would pin
the resolved IP for the connection. Acceptable for a personal tool.

## 6. Horizon and Reverb run in Docker

**Context.** Horizon requires the `pcntl` and `posix` extensions, which don't exist for PHP on Windows.

**Decision.** A small `php:8.4-cli` image runs `horizon` and `reverb:start` with the project mounted, so code
changes need no rebuild. `composer.json` declares `ext-pcntl`/`ext-posix` under `config.platform`
so Composer can install Horizon on a Windows host that never runs it.

## 7. Real-time events carry little or no data

**Decision.** `BoardChanged` has no payload: open boards just re-fetch their columns through Inertia's
partial reload. `VacancyImportUpdated` carries only the import's status. Both are broadcast on the user's
private channel and implement `ShouldDispatchAfterCommit`, so nobody is told about data that a rolled-back
transaction never saved.

**Why.** The server stays the single source of truth for what a board looks like, and there is no
client-side merging logic to get wrong. The cost is one extra request per change, which is fine at this scale.

## 8. PHPStan level 8 without a baseline or ignores

**Context.** Static analysis only helps if its errors are fixed, not hidden. Level 8 adds null-safety checks,
and two Laravel patterns trip it: `$request->user()` returns `?User`, and a `BelongsTo` property is typed
`?Model` even when the foreign key is `NOT NULL`.

**Decision.** Controllers and form requests receive the user through `#[CurrentUser] User $user` (the route
already requires auth, so the type is honest). Models document non-null relations with `@property-read`, which
matches the schema. Larastan reads casts from `casts()` via `parseModelCastsMethod`. `config/` is not analysed:
it is framework boilerplate built around `env()`.

**Alternatives.** A baseline file or `@phpstan-ignore` comments would make CI green on day one but let new
null bugs in silently. Level 9–max mostly adds noise about `mixed` coming from Eloquent and validated input.

## 9. The AI service owns no users and its own schema

**Context.** Matching needs Python's ML ecosystem; everything else lives in Laravel.

**Decision.** `ai-service/` is a separate FastAPI app with its tables in the Postgres schema `ai`, so
Laravel migrations (`migrate:fresh` included) never touch them. It stores only vacancy ids and vectors.
Laravel decides what a user may see and passes those vacancy ids to `/v1/rank`. Requests carry a shared
bearer token. The schema is created by idempotent SQL on startup rather than Alembic: one table does
not justify a migration tool, and a changed vector size fails loudly with instructions.

**Alternatives.** Embeddings in Laravel's own tables via a PHP pgvector package: one fewer service, but
the embedding and evaluation code would end up in Python anyway.

## 10. Match score = embeddings + a skill dictionary, explained without an LLM

**Context.** A single similarity number cannot tell a user *why* a vacancy fits or what is missing.

**Decision.** The score blends cosine similarity (rescaled to a calibrated range) with coverage of
skills found by a curated dictionary. Nice-to-have skills count half, and "X or Y" counts as one requirement.
The explanation is built from those facts, so it is deterministic and testable. Weights come from
a labelled evaluation set (`ai-service/eval`): the blend beats either signal alone.

**Alternatives.** Asking an LLM to score and explain: slower, non-deterministic, and hard to evaluate.
A cross-encoder reranker: better ranking, but still no list of missing skills.

## 11. Local models through Ollama, behind a provider interface

**Context.** A CV is personal data, and the project should run for free on a laptop.

**Decision.** `nomic-embed-text` for embeddings and `qwen2.5:14b` for cover letters, both through
Ollama. Code depends on small `Embedder` / `TextGenerator` protocols. Offline fakes (a hashing
embedder, a template generator) power the tests and serve as the lexical baseline in the evaluation.

**Alternatives.** A hosted API: better letters, but it costs money and sends CVs to a third party.
It can be added later as another provider without touching the matching code.

## 12. Laravel calls the AI service from queued jobs, triggered by a model observer

**Context.** Scoring takes about a second and a cover letter up to a minute on a laptop. Vacancies
are created in several places: the form, import by link, the seeder.

**Decision.**
- A `VacancyObserver` queues a `MatchVacancy` job whenever a vacancy is created or its title,
  company or description changes, whichever code path did it. Saving a CV re-queues every vacancy of that user.
- Jobs run on their own `ai` queue with a single Horizon worker. A local model serves one request
  at a time anyway, and a slow letter must not hold up imports.
- `MatchVacancy` is unique per vacancy, so rapid edits cost one call.
- Results are stored in Laravel tables (`vacancy_matches`, `cover_letters`), so pages can sort and
  filter by score without calling Python. Reverb pushes each result to the open page.
- The jobs retry with backoff. If they still fail, the user sees "not scored" instead of a spinner that never stops.

**Alternatives.**
- Calling the service during the web request: a page would hang for up to a minute, and an outage
  would break saving a vacancy.
- Calling it from the browser: this would expose the service token.
- Reading scores from the Python side on every page view: the service would become a hard
  dependency of every list.

## 13. Hosted AI APIs as optional providers, chosen separately for embeddings and text

**Context.** A 14B local model needs a decent GPU. Some users would rather use an API key they already have.

**Decision.**
- Two settings: `AI_EMBEDDING_PROVIDER` and `AI_GENERATION_PROVIDER`. Local embeddings with a hosted
  LLM for letters is a sensible mix: embeddings are cheap, letter quality is what a hosted model improves.
- One "OpenAI-compatible" provider covers OpenAI, OpenRouter, Groq, API gateways and local servers
  (LM Studio, vLLM, Ollama's own `/v1`), because they all speak the same protocol.
  Anthropic gets its own provider for letters; it has no embeddings API.
- Plain `httpx` instead of vendor SDKs: each provider is about 40 lines, shares error handling with
  Ollama and is tested with `httpx.MockTransport`.
- The score is calibrated per embedding model (`eval --calibrate`), since similarity ranges differ a lot
  between models.
- Local stays the default. The CV page says plainly that a hosted provider receives the CV.

**Alternatives.** LiteLLM: one more dependency and abstraction for three providers. Official SDKs: three
client styles and harder to fake in tests.

## 14. Users bring their own API key for cover letters

**Context.** The server-wide provider (decision 13) suits whoever runs JobPilot. On a shared
instance, each user may want their own model and to pay for it themselves.

**Decision.**
- Letters only. Embeddings stay server-wide: vectors from different models can't be compared,
  and scores are calibrated per model.
- Laravel stores the key in its own `ai_settings` table, encrypted with `APP_KEY`. The `users` row
  is shared with every page, so the key does not live there.
- The browser only ever sees the key's last four characters.
- The key travels with each `/v1/cover-letter` request. The Python service keeps no keys, and its
  validation errors don't echo request bodies.
- The user-supplied API address goes through the same SSRF guard as vacancy import (public https
  hosts only), because the AI service makes the call from inside our network.
- Switching back to JobPilot's model deletes the key.

**Alternatives.**
- Keys stored in the Python service: a second place holding secrets, and it doesn't know users.
- Keys kept only in the browser: letters are written by a queued job, not by the browser.

## 15. Production on one server with FrankenPHP; demo visitors get their own accounts

**Context.** A public demo should be one link a recruiter can open. The app needs a web server,
Horizon, Reverb, the scheduler, the AI service, Postgres and Redis.

**Decision.**
- One Docker image for all PHP processes, built on FrankenPHP: it is Caddy with PHP inside, so it
  serves the app, gets a Let's Encrypt certificate and proxies Reverb's WebSockets on the same origin.
  Horizon, Reverb and the scheduler run the same image with a different command.
- Everything runs on one VPS with Docker Compose (`docker-compose.prod.yml`). The production image is
  separate from the development setup, which still mounts the code.
- Demo mode gives each visitor a fresh account with sample data instead of one shared login: visitors
  can't see or break each other's data, and nobody needs an email address. An hourly job deletes
  accounts after 24 hours, through Eloquent so the AI service forgets their embeddings too.

**Alternatives.**
- Nginx with PHP-FPM, plus a separate proxy for TLS: more containers and config for the same result.
- A PaaS (Render, Railway, Fly): seven services, pgvector and WebSockets add up to several paid
  services, and the setup would be specific to that provider.
- One shared demo login reset every night: the first visitor to move cards around breaks the demo for
  the rest of the day.

