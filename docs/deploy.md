# Deploying a public demo

One server with Docker runs everything: the app, queue workers, WebSockets, the AI service,
Postgres and Redis. FrankenPHP gets a Let's Encrypt certificate by itself.

## What you need

- A VPS with 2 vCPU and 4 GB RAM (Ubuntu or Debian), Docker and the Compose plugin installed.
- A domain or subdomain with an `A` record pointing to the server. Ports 80 and 443 open.
- For cover letters, an API key of a hosted model (see below). Embeddings run on the server itself.

## Steps

```bash
git clone https://github.com/clownshegi/jobpilot.git && cd jobpilot
cp .env.production.example .env.production
```

Fill in `.env.production`:

| Setting | Value |
| --- | --- |
| `APP_DOMAIN` | your domain, e.g. `jobpilot.example.com` |
| `APP_KEY` | `echo "base64:$(openssl rand -base64 32)"` |
| `DB_PASSWORD`, `REVERB_APP_KEY`, `REVERB_APP_SECRET`, `AI_SERVICE_TOKEN` | `openssl rand -hex 16`, a different one for each |

Choose the model for cover letters in `ai-service/.env`. A 14B model on a small VPS takes minutes per
letter, so use a hosted API, for example:

```bash
cat > ai-service/.env <<'ENV'
AI_GENERATION_PROVIDER=openai
AI_OPENAI_BASE_URL=https://openrouter.ai/api/v1
AI_OPENAI_API_KEY=sk-or-...
AI_GENERATION_MODEL=openai/gpt-4o-mini
ENV
```

`DEMO_LETTERS_PER_ACCOUNT` (5 by default) caps how many letters each demo visitor can request on your key.
Visitors can also paste their own key in Settings → AI.

Start it:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build
```

The first start builds the images, downloads the embedding model and runs the migrations.
Open `https://<your domain>`. "Try the demo" creates a temporary account with sample data.

## Day to day

```bash
# Logs
docker compose -f docker-compose.prod.yml --env-file .env.production logs -f web horizon

# Deploy a new version
git pull
docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build

# Delete expired demo accounts now (the scheduler does it every hour)
docker compose -f docker-compose.prod.yml --env-file .env.production exec web php artisan demo:prune
```

## How the demo works

- `DEMO_MODE=true` replaces sign-up with "Try the demo". There is no mail server, so accounts that
  need email verification can't be created.
- Each visitor gets their own account: the sample CV and ten vacancies at different stages. Match
  scores arrive live over WebSockets while the AI service works through them.
- Accounts are deleted `DEMO_TTL_HOURS` (24) after creation, with their vacancies and embeddings.
- One IP address can start 5 demo accounts an hour.

## Running a real instance instead

Set `DEMO_MODE=false` and configure SMTP (`MAIL_MAILER=smtp`, `MAIL_HOST`, ...) in `.env.production`,
so sign-up and password reset emails are sent.
