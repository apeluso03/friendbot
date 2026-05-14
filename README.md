# FriendBot

A multi-tenant SaaS platform that lets anyone create a Discord bot that impersonates a friend's texting style — powered by the Anthropic Claude API.

## Architecture

```
friendbot/
├── frontend/         React SPA (Vite + TailwindCSS)
├── backend/          FastAPI REST API + Stripe billing
├── bot_engine/       discord.py bot runner (multi-tenant, per-process)
├── docker-compose.yml  Local dev: PostgreSQL + Redis
└── .env.example
```

```
User → Browser → React SPA → FastAPI Backend → PostgreSQL (encrypted)
                                             → Redis (rate limiting)
                                             → Stripe (billing)
                             FastAPI Backend → bot_engine/runner.py
                             bot_engine      → Discord Gateway
                             bot_engine      → Anthropic Claude API
```

## Local Development Setup

### 1. Clone and configure

```bash
git clone <repo-url>
cd friendbot
cp .env.example .env
# Fill in all required values in .env
```

### 2. Start infrastructure

```bash
docker-compose up -d   # PostgreSQL on :5432, Redis on :6379
```

### 3. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/Mac
pip install -r requirements.txt
alembic upgrade head
uvicorn main:app --reload --port 8000
```

### 4. Frontend

```bash
cd frontend
npm install
npm run dev    # http://localhost:5173
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes | Platform owner's Claude API key (used for all bots) |
| `JWT_SECRET_KEY` | Yes | JWT signing secret — `openssl rand -hex 32` |
| `ENCRYPTION_MASTER_KEY` | Yes | AES master key — `openssl rand -hex 32` |
| `STRIPE_SECRET_KEY` | Yes | Stripe secret key from dashboard |
| `STRIPE_WEBHOOK_SECRET` | Yes | From Stripe webhook endpoint config |
| `STRIPE_PRICE_ID` | Yes | Price ID of the monthly subscription product |
| `DATABASE_URL` | Yes | asyncpg connection string |
| `REDIS_URL` | No | Defaults to `redis://localhost:6379/0` |
| `FRONTEND_URL` | No | Used for CORS + Stripe redirects. Default: `http://localhost:5173` |
| `JWT_EXPIRY_HOURS` | No | Default: 24 |
| `MAX_EXAMPLE_MESSAGES` | No | Default: 100 |
| `CLAUDE_MODEL` | No | Default: `claude-sonnet-4-6` |
| `CLAUDE_MAX_TOKENS` | No | Default: 300 |
| `LOG_LEVEL` | No | `INFO` or `DEBUG`. DEBUG shows Claude prompts. |

## How Encryption Works

User data is encrypted before it ever touches the database:

```
ENCRYPTION_MASTER_KEY (env var, 32 bytes)
    └── HKDF(master_key, info=user_id) → per-user key (32 bytes)
            └── AES-256-GCM(per_user_key, nonce=random 12 bytes) → ciphertext
```

**What is encrypted:** Discord bot tokens, example messages.

**What is NOT stored:** Conversation history (in-memory only), Claude prompts/responses.

The platform operator cannot read user content without the master key. Even with full database access, data cannot be decrypted without `ENCRYPTION_MASTER_KEY`.

## Privacy Model

- Conversation history exists **only in RAM** in the bot subprocess for its lifetime
- When a bot is stopped, all history is gone — by design
- Claude prompts and responses are never persisted anywhere
- Only counts are returned from the API — never the actual example text
- Discord tokens are write-only — never returned by the API after submission

## Database Migrations

```bash
cd backend

# Apply all migrations
alembic upgrade head

# Generate a new migration after model changes
alembic revision --autogenerate -m "describe your change"

# Downgrade one step
alembic downgrade -1
```

## Stripe Webhook Setup (Local Testing)

1. Install the [Stripe CLI](https://stripe.com/docs/stripe-cli)
2. Login: `stripe login`
3. Forward webhooks to your local backend:
   ```bash
   stripe listen --forward-to localhost:8000/billing/webhook
   ```
4. Copy the webhook signing secret printed by the CLI into `STRIPE_WEBHOOK_SECRET` in your `.env`

Events handled: `checkout.session.completed`, `invoice.paid`, `invoice.payment_failed`, `customer.subscription.deleted`

## Discord Bot Setup

1. Go to [discord.com/developers/applications](https://discord.com/developers/applications)
2. Click **New Application** → give it a name
3. Go to the **Bot** tab → click **Add Bot**
4. Under **Privileged Gateway Intents**, enable **Message Content Intent**
5. Click **Reset Token** and copy the token (paste it in Configure on the web app)
6. Under **OAuth2 → URL Generator**:
   - Scopes: `bot`
   - Bot permissions: `Send Messages`, `Read Message History`
7. Copy the generated URL, open it in a browser, and invite the bot to your server

## Deployment (Railway / Fly.io)

### Railway

1. Create a new project, add PostgreSQL and Redis plugins
2. Set all environment variables from `.env.example`
3. Deploy backend: `cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Deploy frontend separately as a static site with `npm run build`
5. Set `FRONTEND_URL` to your frontend domain and update Stripe webhook URL

### Fly.io

```bash
fly launch   # follow prompts
fly postgres create && fly redis create
fly secrets set ANTHROPIC_API_KEY=... JWT_SECRET_KEY=... # etc
fly deploy
```

## API Reference

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/auth/register` | None | Register, returns JWT |
| POST | `/auth/login` | None | Login, returns JWT |
| GET | `/auth/me` | JWT | Current user profile |
| GET | `/bot` | JWT | Bot config (tokens/examples redacted) |
| POST | `/bot` | JWT | Create bot config |
| PATCH | `/bot` | JWT | Update bot config |
| POST | `/bot/start` | JWT + subscription | Start bot (requires active subscription) |
| POST | `/bot/stop` | JWT | Stop bot |
| DELETE | `/bot` | JWT | Delete bot config |
| POST | `/examples/upload` | JWT | Upload .txt or .json file |
| POST | `/examples/phrases` | JWT | Add manual phrases |
| GET | `/examples/count` | JWT | Returns example count |
| DELETE | `/examples` | JWT | Clear all examples |
| POST | `/billing/checkout` | JWT | Create Stripe Checkout session |
| POST | `/billing/portal` | JWT | Create Stripe Billing Portal session |
| GET | `/billing/status` | JWT | Current subscription status |
| POST | `/billing/webhook` | Stripe sig | Handle Stripe events |
