# Stock Intelligence

Research tool that monitors a manually selected list of X/Twitter accounts, extracts
stock-related claims from their posts with an LLM, analyses the potential market impact
of each claim, and aggregates the results per ticker in a dashboard.

> This application provides automated analysis of publicly available information for
> research purposes. AI-generated analysis may be inaccurate and is not financial advice.
> It never executes trades and never tells you to buy or sell a security.

## Pipeline

```
X accounts -> X API -> raw posts (PostgreSQL)
           -> AI extraction (companies + claims)
           -> AI impact analysis (bullish / bearish / neutral + confidence)
           -> signal aggregation -> FastAPI -> React dashboard
```

## Stack

| Layer    | Technology                                                     |
| -------- | -------------------------------------------------------------- |
| Backend  | Python 3.12+, FastAPI, SQLAlchemy 2.x (async), Pydantic v2      |
| Database | PostgreSQL 16, Alembic migrations                               |
| AI       | Any OpenAI-compatible API, model chosen via `OPENAI_MODEL`      |
| Frontend | React + TypeScript + Vite + React Router + Axios              |
| Infra    | Docker Compose                                                  |

## Quick start (Docker Compose)

```bash
cp .env.example .env          # Windows: copy .env.example .env
docker compose up -d --build
```

The backend container applies migrations (`alembic upgrade head`) before starting
Uvicorn, so the schema is ready on first boot.

| URL                                | Description        |
| ---------------------------------- | ------------------ |
| http://localhost:5173              | React dashboard    |
| http://localhost:8000/health       | Liveness probe     |
| http://localhost:8000/health/ready | Database readiness |
| http://localhost:8000/docs         | Swagger UI         |

Stop with `docker compose down`, or `docker compose down -v` to also drop the database
volume.

## Running the backend without Docker

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate           # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

# Point at a reachable database (localhost instead of the compose hostname).
set DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/stock_intelligence

alembic upgrade head
uvicorn app.main:app --reload
```

## Running the frontend without Docker

```bash
cd frontend
npm install
npm run dev
```

The dashboard reads `VITE_API_BASE_URL` (default `http://localhost:8000`). Start the
backend separately so API calls succeed.

## Database migrations

The schema is owned by Alembic; `Base.metadata.create_all()` is only used inside tests.

```bash
cd backend
alembic upgrade head                                # apply migrations
alembic revision --autogenerate -m "describe change" # create a new migration
alembic downgrade -1                                 # roll one migration back
```

A test asserts that the models and the migrations do not drift apart.

## Tests

```bash
cd backend
python -m pytest
```

Tests run against in-memory SQLite and never call the X API or an LLM, so no
credentials are required.

## Configuration

All settings come from environment variables (see `.env.example`); nothing is hardcoded
and no secret is ever exposed to the frontend.

| Variable         | Default                     | Description                                       |
| ---------------- | --------------------------- | ------------------------------------------------- |
| `DATABASE_URL`   | local Postgres              | SQLAlchemy URL using the `psycopg` driver         |
| `OPENAI_API_KEY` | empty                       | Key for the OpenAI-compatible endpoint            |
| `OPENAI_MODEL`   | `gpt-4o-mini`               | Model used for extraction and impact analysis     |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Any OpenAI-compatible endpoint                  |
| `OPENAI_RESPONSE_FORMAT` | `json_schema`       | `json_object` for providers without schema mode   |
| `X_BEARER_TOKEN` | empty                       | X API bearer token (required for collection)      |
| `MOCK_X_API`     | `false`                     | Must stay false; real X client is used            |
| `X_API_BASE_URL` | `https://api.x.com/2`       | X API v2 base URL                                 |
| `X_POSTS_MAX_RESULTS` | `20`                   | Posts fetched per source (clamped 5–100)          |
| `CORS_ORIGINS`   | `http://localhost:5173`     | Comma-separated list of allowed origins           |
| `VITE_API_BASE_URL` | `http://localhost:8000`  | Backend URL used by the React dashboard           |
| `LOG_LEVEL`      | `INFO`                      | Root log level                                    |

## Data model

- `sources` — monitored X accounts (`username` unique, soft deactivation via `active`).
- `posts` — raw posts, deduplicated on `x_post_id`. The original text is never
  overwritten with AI-generated content.
- `stock_analyses` — one row per company mentioned in a post, holding the claim,
  sentiment, confidence (0–100), evidence quality, time horizon, reasoning and caveat.

`confidence` expresses how confident the AI is in its own classification of the
information. It is **not** a probability that the share price will move.

## Project layout

```
backend/
  app/
    api/          HTTP routers (thin, no business logic)
    models/       SQLAlchemy models
    schemas/      Pydantic request/response schemas
    services/     Business logic (X, AI, extraction, collection, signals)
    prompts/      LLM prompts, kept out of the services
    config.py     Environment-driven settings
    database.py   Async engine and session factory
    enums.py      Shared domain enums
    main.py       FastAPI application factory
  alembic/        Migrations
  tests/          Pytest suite
frontend/
  src/
    api/          Axios client and endpoint wrappers
    components/   Shared UI pieces
    pages/        Dashboard, stock detail, sources, posts
docker-compose.yml
```

## Dashboard

The React app (`frontend/`) exposes:

| Route | Page |
| ----- | ---- |
| `/` | Market Intelligence dashboard with aggregated signals and **Run Analysis** |
| `/stocks/{ticker}` | Stock detail with signal summary and analysis cards |
| `/sources` | Manage monitored X accounts |
| `/posts` | Browse collected posts with filters |
| `/posts/{id}` | Post detail with linked analyses |

The UI displays the research disclaimer and never receives `OPENAI_API_KEY` or
`X_BEARER_TOKEN`.

## AI stages

Analysis is split into two independent LLM calls so that no single prompt is asked
whether a stock is worth buying.

1. **Extraction** (`extraction_service.py`) — reads a post and returns the companies
   discussed, the claim, and how the information is presented (fact, news, opinion,
   prediction, rumor, speculation, analysis). It never judges market impact. Tickers that
   are placeholders (`UNKNOWN`, `N/A`, …) or malformed are dropped rather than stored, so
   an invented symbol never reaches the database.
2. **Impact analysis** (`analysis_service.py`) — runs once per extracted company and
   returns the potential direction (bullish, bearish, neutral, unclear), a confidence
   score, evidence quality, time horizon, reasoning and a caveat. It is told explicitly
   that it is an analyst rather than an advisor and must never return a buy/sell
   instruction. Stage 2 only runs when stage 1 found a relevant company, so irrelevant
   posts cost one LLM call instead of two.

Malformed LLM output is retried once. If it fails again the item is reported in the
`failed` counter and the rest of the run continues.

## Signal aggregation

Recent analyses are rolled up per ticker in `signal_service.py` using a deterministic,
transparent formula — not another LLM call.

For each analysis:

```
weighted_score = sentiment_direction × (confidence / 100) × evidence_weight
```

Where `sentiment_direction` is +1 bullish, −1 bearish, 0 neutral/unclear, and
`evidence_weight` is 1.0 high, 0.75 medium, 0.5 low, 0.25 unknown.

The average weighted score across recent mentions is mapped to:

- **sentiment** — bullish if positive, bearish if negative, otherwise neutral
- **signal_strength** — absolute average × 100, clamped to 0–100

This is labelled "signal strength", not a probability that the share price will move.

| Endpoint | Description |
| -------- | ----------- |
| `GET /api/signals?hours=24&limit=50` | Aggregated signals for recently mentioned tickers |
| `GET /api/stocks/{ticker}?hours=24` | One ticker's signal plus recent analyses and posts |

## Status

Phases 1–8 are complete.

- Sources and posts CRUD APIs
- Real X API client (`RealXService`) via Bearer token
- AI provider abstraction (`ai_service.py`) for any OpenAI-compatible endpoint
- Both AI stages wired into `POST /api/collection/run`, which stores one
  `stock_analyses` row per company mentioned in a post
- Deterministic signal aggregation via `GET /api/signals` and `GET /api/stocks/{ticker}`
- React dashboard with dashboard, stock detail, sources, and posts pages

Docker Compose now runs Postgres, backend, and frontend together. Set `X_BEARER_TOKEN`
and `OPENAI_API_KEY` before running collection from the dashboard.
