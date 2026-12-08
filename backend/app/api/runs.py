from __future__ import annotations

import csv
import io

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import require_api_key
from app.models.models import Dataset, EvaluationResult, EvaluationRun
from app.schemas.schemas import ComparisonOut, RunCreate, RunDetailOut, RunOut
from app.services.evaluation import execute_run
from app.services.metrics import compute_model_metrics

router = APIRouter(prefix="/runs", tags=["runs"], dependencies=[Depends(require_api_key)])


@router.post("", response_model=RunOut, status_code=status.HTTP_201_CREATED)
def create_run(
    payload: RunCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)
) -> EvaluationRun:
    dataset = db.get(Dataset, payload.dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if not dataset.prompts:
        raise HTTPException(status_code=400, detail="Dataset has no prompts to evaluate")

    run = EvaluationRun(
        dataset_id=payload.dataset_id,
        models=payload.models,
        metrics=payload.metrics,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    background_tasks.add_task(execute_run, run.id)
    return run


@router.get("", response_model=list[RunOut])
def list_runs(db: Session = Depends(get_db)) -> list[EvaluationRun]:
    return db.query(EvaluationRun).order_by(EvaluationRun.id.desc()).all()


@router.get("/{run_id}", response_model=RunDetailOut)
def get_run(run_id: int, db: Session = Depends(get_db)) -> RunDetailOut:
    run = db.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    results = (
        db.query(EvaluationResult)
        .filter(EvaluationResult.run_id == run.id)
        .order_by(EvaluationResult.id.asc())
        .all()
    )
    summary = [m.model_dump() for m in compute_model_metrics(results)]
    return RunDetailOut(
        id=run.id,
        dataset_id=run.dataset_id,
        models=run.models,
        metrics=run.metrics,
        status=run.status,
        created_at=run.created_at,
        started_at=run.started_at,
        completed_at=run.completed_at,
        error=run.error,
        results=results,
        summary={"models": summary},
    )


@router.get("/{run_id}/compare", response_model=ComparisonOut)
def compare_run(
    run_id: int,
    model_a: str | None = Query(default=None),
    model_b: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> ComparisonOut:
    run = db.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    results = db.query(EvaluationResult).filter(EvaluationResult.run_id == run.id).all()
    metrics = compute_model_metrics(results)

    selected = {m for m in [model_a, model_b] if m}
    if selected:
        metrics = [m for m in metrics if m.model in selected]
        missing = selected - {m.model for m in metrics}
        if missing:
            raise HTTPException(
                status_code=400, detail=f"Models not found in run: {', '.join(sorted(missing))}"
            )

    return ComparisonOut(run_id=run.id, dataset_id=run.dataset_id, models=metrics)


@router.get("/{run_id}/export")
def export_run_csv(run_id: int, db: Session = Depends(get_db)) -> StreamingResponse:
    run = db.get(EvaluationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    results = (
        db.query(EvaluationResult)
        .filter(EvaluationResult.run_id == run.id)
        .order_by(EvaluationResult.id.asc())
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "result_id",
            "run_id",
            "prompt_id",
            "model",
            "output",
            "expected",
            "input_tokens",
            "output_tokens",
            "latency_ms",
            "cost_usd",
            "is_exact_match",
            "error",
            "created_at",
        ]
    )
    for r in results:
        writer.writerow(
            [
                r.id,
                r.run_id,
                r.prompt_id,
                r.model,
                r.output,
                r.expected,
                r.input_tokens,
                r.output_tokens,
                r.latency_ms,
                r.cost_usd,
                r.is_exact_match,
                r.error,
                r.created_at.isoformat(),
            ]
        )
    output.seek(0)
    filename = f"run_{run_id}_results.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
