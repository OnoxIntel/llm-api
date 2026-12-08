# LLM Evaluation API

A documented solution for a common LLM product problem: **how to evaluate and compare model outputs in a reproducible way** (quality, latency, and cost), instead of relying on ad-hoc scripts or manual checks.

This project implements an end-to-end platform to run prompt datasets against multiple models, collect measurable results, and support operational decisions with comparable metrics. It includes the API, async execution, an internal admin panel, a dashboard, infrastructure as code, and documented technical decisions.

**Stack:** FastAPI (data plane) + Django Admin (internal ops panel) + React/TypeScript dashboard + PostgreSQL + Docker + GitHub Actions CI + AWS CDK.

## What it does

- Create **prompt datasets** (manual JSON or CSV/JSON import).
- Launch **evaluation runs** against one or more models.
- Execute runs **asynchronously** (background worker) with retries/backoff for provider errors.
- Track **latency (avg/p50/p95), token usage, estimated cost, and exact-match accuracy**.
- Compare models side-by-side in a dashboard and export results to CSV.
- Manage users/datasets/runs from a **Django Admin** panel backed by the same PostgreSQL database.

> **Mock mode is enabled by default** (`MOCK_MODE=true`), so the whole project runs locally with no API keys.

## Architecture

```mermaid
flowchart LR
    U[User] --> FE[React + TypeScript Dashboard\nVite / Nginx]
    U --> ADM[Django Admin Panel\n/admin]

    FE -->|REST + X-API-Key| API[FastAPI\nDatasets / Runs / Compare / Export]
    ADM -->|ORM| DB[(PostgreSQL)]
    API -->|SQLAlchemy| DB

    API --> Q[Background Task Worker]
    Q --> LLM[LLM Clients]
    LLM --> MOCK[Mock Provider\nno keys needed]
    LLM --> OAI[OpenAI API]
    LLM --> ANT[Anthropic API]

    Q --> METRICS[Metrics Engine\nlatency p50/p95, tokens, cost, exact match]
    METRICS --> DB

    subgraph AWS CDK Infra
      VPC[NetworkStack\nVPC/Subnets] --> RDS[DataStack\nRDS PostgreSQL]
      VPC --> ECS[ComputeStack\nECS Fargate + ALB]
      ECS --> CF[FrontendStack\nS3 + CloudFront]
    end
```

## Tech stack

| Layer | Technology |
|---|---|
| API | Python, FastAPI, Pydantic, SQLAlchemy |
| Admin panel | Django + Django Admin |
| Frontend | React, TypeScript, Vite, Recharts |
| Database | PostgreSQL (SQLite in tests) |
| LLM integrations | OpenAI SDK, Anthropic SDK, Mock provider |
| Infra as Code | AWS CDK (TypeScript) |
| Containers | Docker, docker-compose |
| CI | GitHub Actions (ruff + mypy + pytest + docker build) |
| Quality | mypy strict, ruff, pytest |

## Repository structure

```text
.
├── backend/                  # FastAPI app (API, services, workers, tests)
│   ├── app/
│   │   ├── api/              # Routers (datasets, runs)
│   │   ├── core/             # Config, DB, auth
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # LLM clients, metrics, evaluation runner
│   │   └── workers/          # Async execution entry points
│   └── tests/
├── admin/                    # Django + Django Admin (same PostgreSQL)
│   ├── config/               # Django settings/urls
│   └── core/                 # Admin models & registrations
├── frontend/                 # React + TypeScript dashboard
├── infra/                    # AWS CDK stacks (VPC, RDS, ECS+ALB, S3+CloudFront)
├── docs/adr/                 # Architecture decisions / interview notes
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## Quick start (Docker)

### Prerequisites
- Docker + Docker Compose

### Run everything

```bash
docker compose up --build
```

Services:
- **Frontend dashboard:** http://localhost:5173
- **FastAPI (Swagger docs):** http://localhost:8000/docs
- **Django Admin:** http://localhost:8001/admin/
- **PostgreSQL:** localhost:5432 (`postgres` / `postgres`, db `llm_eval`)

Default credentials/keys (local dev only):
- API key: `dev-api-key` (send as `X-API-Key` header)
- Django superuser: `admin` / `admin123`

## Local development (without Docker)

### 1) Database
Start PostgreSQL locally and create a DB named `llm_eval` (or use the docker DB only):

```bash
docker compose up -d db
```

### 2) Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
set DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/llm_eval
set MOCK_MODE=true
set API_KEY=dev-api-key
uvicorn app.main:app --reload --port 8000
```

### 3) Admin (Django)

```bash
cd admin
python -m venv .venv
# activate venv...
pip install -r requirements.txt
set DB_ENGINE=django.db.backends.postgresql
set DB_NAME=llm_eval
set DB_USER=postgres
set DB_PASSWORD=postgres
set DB_HOST=localhost
set DB_PORT=5432
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 8001
```

### 4) Frontend (React)

```bash
cd frontend
npm install
npm run dev
```

## API overview

Base URL: `http://localhost:8000`  
Auth: `X-API-Key: dev-api-key` (default)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/datasets` | Create dataset (optionally with prompts) |
| GET | `/datasets` | List datasets |
| GET | `/datasets/{id}` | Get dataset + prompts |
| PATCH | `/datasets/{id}` | Update dataset |
| DELETE | `/datasets/{id}` | Delete dataset |
| POST | `/datasets/{id}/prompts` | Add a prompt |
| POST | `/datasets/{id}/import` | Import prompts from CSV/JSON |
| POST | `/runs` | Create evaluation run (async) |
| GET | `/runs` | List runs |
| GET | `/runs/{id}` | Run detail + results + summary metrics |
| GET | `/runs/{id}/compare?model_a=...&model_b=...` | Per-model comparison |
| GET | `/runs/{id}/export` | Export results as CSV |

Interactive docs: `http://localhost:8000/docs`

### Example: create a dataset and run an evaluation

```bash
curl -X POST http://localhost:8000/datasets \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-api-key" \
  -d '{
    "name": "Math sanity check",
    "description": "Tiny demo dataset",
    "prompts": [
      {"text": "What is 2+2?", "category": "math", "expected": "4"},
      {"text": "Capital of France?", "category": "geo", "expected": "Paris"}
    ]
  }'
```

```bash
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-api-key" \
  -d '{"dataset_id": 1, "models": ["mock-small", "mock-large"], "metrics": ["latency","tokens","cost","exact_match"]}'
```

```bash
curl http://localhost:8000/runs/1/compare -H "X-API-Key: dev-api-key"
```

## Metrics

Per model, the API computes:
- **Latency:** avg, p50, p95 (ms)
- **Tokens:** input/output/total
- **Estimated cost (USD):** based on a per-model pricing table (estimates)
- **Exact match rate:** simple normalized match against `expected` (when provided)

Percentiles use linear interpolation over sorted latencies.

## Mock mode vs real LLM APIs

- `MOCK_MODE=true` (default): no external calls, deterministic mock responses.
- `MOCK_MODE=false`: set `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` and pass real model names (e.g. `gpt-4o-mini`, `claude-3-5-haiku-latest`).

## Tests, lint, type checking

```bash
cd backend
pip install -r requirements.txt
ruff check .
mypy app tests
pytest -v
```

The test suite covers API endpoints and metrics logic (percentiles, exact match), running in mock mode with an in-memory SQLite DB.

## CI (GitHub Actions)

Workflow: `.github/workflows/ci.yml`

On every push/PR:
1. **Backend:** ruff lint → mypy (strict) → pytest
2. **Frontend:** npm install → build
3. **Docker:** build backend/admin/frontend images

## AWS CDK (Infrastructure as Code)

CDK app lives in `infra/` (TypeScript) and defines:
- **NetworkStack:** VPC + public/private/isolated subnets
- **DataStack:** RDS PostgreSQL (private isolated subnets, Secrets Manager credentials)
- **ComputeStack:** ECS Fargate service behind an ALB (health check on `/health`)
- **FrontendStack:** S3 + CloudFront distribution

### Synth / deploy

```bash
cd infra
npm install
npx cdk synth
# Deploy (requires AWS credentials configured)
npx cdk bootstrap   # once per account/region
npx cdk deploy --all
```

> Notes: the compute stack uses a container image built from `../backend` and injects DB settings as env/secrets. In production, compose the full `DATABASE_URL` from Secrets Manager and restrict CORS/origins.

## Design decisions (documented)

See [`docs/adr/decisions.md`](docs/adr/decisions.md) for documented rationale and trade-offs:
- Why FastAPI for the API and Django Admin for the panel?
- How retries/backoff/idempotency are handled for external LLM calls?
- Why p95 (and not only average)?
- How token cost is separated from latency?
- What would scale first at 10x traffic?

## Screenshots / demo

_Add screenshots/GIF here after running locally:_
- `docs/screenshots/dashboard-runs.png` (runs list)
- `docs/screenshots/run-comparison.png` (charts + model comparison)
- `docs/screenshots/django-admin.png` (admin panel)
- `docs/demo.gif` (end-to-end flow)

## License

MIT (or your preferred license).
