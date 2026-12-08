<div align="center">
  <img width="900" src="https://art.maximjsx.com/api/banner?title=LLM%20Evaluation%20API&subtitle=Evaluate%20and%20compare%20model%20runs&font=mono&theme=ocean&style=flat&width=1200" alt="LLM Evaluation API">
</div>

<p align="center">
  A documented solution for running LLM evaluations in a reproducible way: same dataset, multiple models, comparable results.
</p>

<p align="center">
  <a href="https://github.com/OnoxIntel/llm-api/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/OnoxIntel/llm-api/ci.yml?branch=main&style=flat&label=CI&logo=github&labelColor=1a2b3d&color=2e86ab" alt="CI"></a>
  <img src="https://img.shields.io/badge/Python-3.11-2e86ab?style=flat&logo=python&logoColor=white&labelColor=1a2b3d" alt="Python 3.11">
  <img src="https://img.shields.io/badge/FastAPI-API-2e86ab?style=flat&logo=fastapi&logoColor=white&labelColor=1a2b3d" alt="FastAPI">
  <img src="https://img.shields.io/badge/Django-Admin-2e86ab?style=flat&logo=django&logoColor=white&labelColor=1a2b3d" alt="Django Admin">
  <img src="https://img.shields.io/badge/PostgreSQL-16-2e86ab?style=flat&logo=postgresql&logoColor=white&labelColor=1a2b3d" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Docker-Compose-2e86ab?style=flat&logo=docker&logoColor=white&labelColor=1a2b3d" alt="Docker Compose">
</p>

<p align="center">
  <a href="#quick-start-docker">Quick start</a> |
  <a href="#api-overview">API</a> |
  <a href="#architecture">Architecture</a> |
  <a href="#design-decisions">Decisions</a>
</p>

## The problem

Comparing LLM outputs across models often ends up in ad-hoc scripts: prompts are hard to reuse, runs are not tracked, and latency/cost/quality numbers are not comparable. This project documents a practical solution: a small platform that stores datasets, runs evaluations asynchronously, and reports per-model metrics in one place.

## What it includes

- Prompt datasets (create manually or import CSV/JSON)
- Evaluation runs against one or more models (`queued -> running -> completed|failed`)
- Async execution with retries and exponential backoff on provider errors
- Metrics per model: avg/p50/p95 latency, input/output/total tokens, estimated USD cost, exact-match rate
- Model comparison view and CSV export
- Django Admin panel for users, datasets, and runs (read-oriented for runs), backed by the same PostgreSQL database
- Mock mode enabled by default (`MOCK_MODE=true`) so the full stack runs without API keys

## Contents

- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Quick start (Docker)](#quick-start-docker)
- [Local development](#local-development)
- [API overview](#api-overview)
- [Metrics](#metrics)
- [Mock mode and real providers](#mock-mode-and-real-providers)
- [Tests and quality checks](#tests-and-quality-checks)
- [CI](#ci)
- [AWS CDK](#aws-cdk)
- [Design decisions](#design-decisions)
- [Repository layout](#repository-layout)

## Architecture

### Runtime flow

```mermaid
flowchart LR
    U[User] --> FE[React dashboard]
    U --> ADM[Django Admin]

    FE -->|REST + X-API-Key| API[FastAPI]
    ADM -->|ORM| DB[(PostgreSQL)]
    API -->|SQLAlchemy| DB

    API -->|create run| W[Background worker]
    W --> C[LLM client]
    C --> M[Mock provider]
    C --> O[OpenAI API]
    C --> A[Anthropic API]
    W -->|results + metrics| DB
```

### AWS infrastructure (CDK)

```mermaid
flowchart TB
    subgraph NetworkStack
      VPC[VPC<br/>public / private / isolated subnets]
    end

    subgraph DataStack
      RDS[(RDS PostgreSQL<br/>private isolated subnets)]
    end

    subgraph ComputeStack
      ALB[Application Load Balancer] --> ECS[ECS Fargate<br/>FastAPI service]
    end

    subgraph FrontendStack
      CF[CloudFront] --> S3[(S3 bucket<br/>static frontend)]
    end

    VPC --> RDS
    VPC --> ECS
    ECS -->|DB connection + secrets| RDS
```

## Tech stack

| Layer | Technology |
|---|---|
| API | Python, FastAPI, Pydantic, SQLAlchemy |
| Admin panel | Django + Django Admin |
| Frontend | React, TypeScript, Vite, Recharts |
| Database | PostgreSQL (SQLite in tests) |
| LLM integrations | OpenAI SDK, Anthropic SDK, mock provider |
| Infrastructure | AWS CDK (TypeScript) |
| Containers | Docker, docker-compose |
| CI | GitHub Actions (ruff, mypy, pytest, Docker build) |
| Quality | mypy strict, ruff, pytest |

## Quick start (Docker)

Prerequisite: Docker + Docker Compose.

```bash
docker compose up --build
```

Services:

| Service | URL | Notes |
|---|---|---|
| Frontend dashboard | http://localhost:5173 | React UI |
| FastAPI + Swagger | http://localhost:8000/docs | API docs and endpoints |
| Django Admin | http://localhost:8001/admin/ | `admin` / `admin123` |
| PostgreSQL | localhost:5432 | `postgres` / `postgres`, db `llm_eval` |

Default local API key: `dev-api-key` (send as `X-API-Key`).

## Local development

<details>
<summary>Run services without Docker</summary>

### 1. Database

```bash
docker compose up -d db
```

### 2. Backend (FastAPI)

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

### 3. Admin (Django)

```bash
cd admin
python -m venv .venv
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

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

Windows `.bat` and Linux/macOS `.sh` helpers are available in [`scripts/`](scripts/).

</details>

## API overview

Base URL: `http://localhost:8000`  
Auth: `X-API-Key: dev-api-key`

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

### Example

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

- Latency: avg, p50, p95 (ms)
- Tokens: input, output, total
- Estimated cost (USD): based on a per-model pricing table (estimate)
- Exact-match rate: normalized comparison against `expected` when provided

Percentiles use linear interpolation over sorted latency samples.

## Mock mode and real providers

- `MOCK_MODE=true` (default): no external calls, deterministic mock responses.
- `MOCK_MODE=false`: set `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` and pass real model names (for example `gpt-4o-mini`, `claude-3-5-haiku-latest`).

## Tests and quality checks

```bash
cd backend
pip install -r requirements.txt
ruff check .
mypy app tests
pytest -v
```

The test suite covers API endpoints and metrics logic (percentiles, exact match), running in mock mode with an in-memory SQLite database.

## CI

Workflow: [`.github/workflows/ci.yml`](.github/workflows/ci.yml)

On every push/PR:
1. Backend: ruff lint, mypy (strict), pytest
2. Frontend: npm install, build
3. Docker: build backend/admin/frontend images

## AWS CDK

The CDK app in [`infra/`](infra/) (TypeScript) defines:

- `NetworkStack`: VPC + public/private/isolated subnets
- `DataStack`: RDS PostgreSQL (private isolated subnets, Secrets Manager credentials)
- `ComputeStack`: ECS Fargate service behind an ALB (health check on `/health`)
- `FrontendStack`: S3 + CloudFront distribution

```bash
cd infra
npm install
npx cdk synth
# Real deploy (requires AWS credentials):
# npx cdk bootstrap
# npx cdk deploy --all
```

> [!NOTE]
> The compute stack uses a container image built from `../backend` and injects DB settings as environment variables/secrets. In production, compose the full `DATABASE_URL` from Secrets Manager and restrict CORS/origins.

## Design decisions

See [`docs/adr/decisions.md`](docs/adr/decisions.md) for documented rationale and trade-offs:

- Why FastAPI for the API and Django Admin for the panel
- How retries, backoff, and idempotency are handled for external LLM calls
- Why p95 is reported alongside average latency
- How token cost is separated from latency
- What to scale first at 10x traffic

## Repository layout

```text
.
├── backend/                  # FastAPI app (API, services, workers, tests)
├── admin/                    # Django + Django Admin (same PostgreSQL)
├── frontend/                 # React + TypeScript dashboard
├── infra/                    # AWS CDK stacks
├── scripts/                  # .bat/.sh helpers
├── docs/adr/                 # Design decisions
├── docker-compose.yml
└── .github/workflows/ci.yml
```

<div align="center">
  <sub><a href="https://github.com/OnoxIntel/llm-api">Repository</a> | <a href="https://github.com/OnoxIntel/llm-api/actions">CI</a> | <a href="https://github.com/OnoxIntel/llm-api/blob/main/docs/adr/decisions.md">Design decisions</a></sub>
</div>
