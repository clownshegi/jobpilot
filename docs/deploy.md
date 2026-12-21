# Deploying a public demo

One server with Docker runs everything: the app, queue workers, WebSockets, the AI service,
Postgres and Redis. FrankenPHP gets a Let's Encrypt certificate by itself.

## What you need

- An Ubuntu server with 4 GB RAM or more, x86 or ARM. CI builds the images for both.
- A domain or subdomain with an `A` record pointing to the server. Ports 80 and 443 open.
  Without a domain, `<server IP with dashes>.sslip.io` works too, e.g. `203-0-113-7.sslip.io`.
- For cover letters, an API key of a hosted model (see below). Embeddings run on the server itself.

## Steps

```bash
git clone https://github.com/clownshegi/jobpilot.git && cd jobpilot
sudo sh docker/production/setup-server.sh   # Docker, swap for the build, web ports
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

## Free hosting on Oracle Cloud

Oracle's [Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm) tier includes
an ARM server (as of December 2026: 2 OCPUs and 12 GB RAM in total). When creating the instance:

- Image: Ubuntu 24.04. Shape: `VM.Standard.A1.Flex` with 1 OCPU and 6 GB RAM. Oracle may reclaim
  instances that use under 20% of their CPU, network and memory for a week, so a smaller one is safer.
- Assign a public IPv4 address and add your SSH public key.
- In the subnet's security list, allow ingress from `0.0.0.0/0` to TCP 80, TCP 443 and UDP 443.
  The setup script opens the same ports in the server's own firewall, which Oracle's images close.
- "Out of host capacity" means no free ARM servers right now: try another availability domain or later.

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
