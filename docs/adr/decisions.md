# Architecture & Design Decisions

Documented decision notes for the LLM Evaluation API (problem, trade-offs, and rationale).

## 1) Why FastAPI for the API and Django Admin for the admin panel?

**FastAPI** is used for the evaluation/data plane because it is lightweight, async-friendly, fast to iterate on, and generates OpenAPI docs automatically. The core workload (runs, metrics, exports, API integrations) benefits from clear request/response schemas (Pydantic) and low-overhead endpoints.

**Django Admin** is used for the internal operations panel because it provides a production-proven admin UI out of the box (auth, user management, list/filter/search, permissions) with minimal custom code. This mirrors a common real-world split: **FastAPI for high-throughput product APIs, Django Admin for internal backoffice**.

Both services point to the **same PostgreSQL database**, so operational changes and API data stay consistent.

## 2) How do you handle external LLM API errors (retries, backoff, idempotency)?

- **Retries with exponential backoff:** each model call is retried up to 3 attempts with increasing delays (`0.5s`, `1s`, `2s`).
- **Per-result error isolation:** a failure for one prompt/model is recorded on that result row (`error` field) without crashing the whole run.
- **Run state tracking:** runs move through `queued -> running -> completed|failed`, and failures are persisted.
- **Idempotency (practical approach):** runs are explicit resources (`POST /runs` creates a run ID). Retrying the same run can be modeled as a new run; for stricter idempotency in production, add an `Idempotency-Key` header and a unique constraint on (owner, key).
- **Timeouts/rate limits (next step):** add provider-specific timeouts, circuit breakers, and a queue (SQS/Celery/RQ) for controlled concurrency.

## 3) How do you calculate p95 and why not only the average?

Latency samples are sorted and p95 is computed using **linear interpolation** between ranks (`rank = 0.95 * (n - 1)`). This gives a stable percentile estimate even for small samples.

Why not only average?
- The **average hides tail latency**. A model can look fast on average but be slow for 5-10% of requests.
- **p95** reflects user-perceived worst-case behavior for most requests and is a better SLO/production signal.
- We show **avg + p50 + p95** together: p50 for typical latency, p95 for tail latency.

## 4) How do you separate token cost from latency in metrics?

They are stored and reported as independent dimensions per result:
- `latency_ms`: measured wall-clock time around the provider call.
- `input_tokens` / `output_tokens`: counted from provider usage (or estimated in mock mode).
- `cost_usd`: estimated from token counts using a per-model pricing table.

This separation matters because a model can be **cheap but slow** or **fast but expensive**. The dashboard/comparison endpoint exposes both so decisions are not based on a single metric.

## 5) What would you scale first at 10x users and why?

1. **Move run execution to a real queue + worker fleet** (SQS + ECS workers / Celery). This decouples API latency from evaluation workload and allows horizontal scaling.
2. **Add concurrency controls and rate-limit handling** per provider/model (semaphores, token buckets, retry budgets).
3. **Database/query scaling:** indexes on run/status/model, pagination, read replicas for dashboard/reporting.
4. **Observability:** structured logs, traces, metrics (queue depth, run duration, provider error rates).
5. **Caching/idempotency:** dedupe identical prompt-model evaluations when appropriate.

The API should remain thin; the evaluation workers are the primary scaling unit.
