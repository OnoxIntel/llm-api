from __future__ import annotations

import time
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.models.models import EvaluationResult, EvaluationRun, Prompt, RunStatus
from app.services.llm_client import get_client_for_model
from app.services.metrics import simple_match


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _generate_with_retry(
    prompt_text: str, model: str, max_attempts: int = 3
) -> tuple[str, int, int, float, float]:
    """Return (output, input_tokens, output_tokens, latency_ms, cost_usd) with retries."""
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            client = get_client_for_model(model)
            resp = client.generate(prompt_text, model)
            return (
                resp.output,
                resp.input_tokens,
                resp.output_tokens,
                resp.latency_ms,
                resp.cost_usd,
            )
        except Exception as exc:  # noqa: BLE001 - we want to capture provider errors
            last_error = exc
            if attempt == max_attempts:
                break
            # Exponential backoff: 0.5s, 1s, 2s...
            time.sleep(0.5 * (2 ** (attempt - 1)))
    assert last_error is not None
    raise last_error


def execute_run(run_id: int) -> None:
    """Execute an evaluation run. Intended to be called from a background task."""
    db: Session = SessionLocal()
    try:
        run = db.get(EvaluationRun, run_id)
        if run is None:
            return
        run.status = RunStatus.running
        run.started_at = _utcnow()
        run.error = None
        db.commit()

        prompts: list[Prompt] = (
            db.query(Prompt)
            .filter(Prompt.dataset_id == run.dataset_id)
            .order_by(Prompt.id.asc())
            .all()
        )
        if not prompts:
            run.status = RunStatus.failed
            run.error = "Dataset has no prompts"
            run.completed_at = _utcnow()
            db.commit()
            return

        for prompt in prompts:
            for model in run.models:
                result = EvaluationResult(
                    run_id=run.id,
                    prompt_id=prompt.id,
                    model=model,
                    expected=prompt.expected,
                )
                try:
                    output, in_tok, out_tok, latency_ms, cost = _generate_with_retry(
                        prompt.text, model
                    )
                    result.output = output
                    result.input_tokens = in_tok
                    result.output_tokens = out_tok
                    result.latency_ms = latency_ms
                    result.cost_usd = cost
                    if prompt.expected is not None and prompt.expected.strip() != "":
                        result.is_exact_match = simple_match(output, prompt.expected)
                except Exception as exc:  # noqa: BLE001
                    result.error = str(exc)
                    result.output = ""
                db.add(result)
                db.commit()

        run.status = RunStatus.completed
        run.completed_at = _utcnow()
        db.commit()
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        run = db.get(EvaluationRun, run_id)
        if run is not None:
            run.status = RunStatus.failed
            run.error = str(exc)
            run.completed_at = _utcnow()
            db.commit()
    finally:
        db.close()
