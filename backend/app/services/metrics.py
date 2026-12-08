from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from app.models.models import EvaluationResult
from app.schemas.schemas import ModelMetrics


def percentile(values: Sequence[float], p: float) -> float:
    """Return the p-th percentile (0-100) using linear interpolation."""
    if not values:
        return 0.0
    if len(values) == 1:
        return float(values[0])
    ordered = sorted(float(v) for v in values)
    rank = (p / 100.0) * (len(ordered) - 1)
    lower = int(rank)
    upper = min(lower + 1, len(ordered) - 1)
    weight = rank - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def simple_match(output: str, expected: str) -> bool:
    """Case/whitespace-insensitive exact match."""
    return " ".join(output.strip().lower().split()) == " ".join(expected.strip().lower().split())


def compute_model_metrics(results: Sequence[EvaluationResult]) -> list[ModelMetrics]:
    grouped: dict[str, list[EvaluationResult]] = defaultdict(list)
    for r in results:
        grouped[r.model].append(r)

    metrics: list[ModelMetrics] = []
    for model, items in sorted(grouped.items()):
        latencies = [r.latency_ms for r in items if r.error is None]
        successes = [r for r in items if r.error is None]
        failures = [r for r in items if r.error is not None]
        total_input = sum(r.input_tokens for r in items)
        total_output = sum(r.output_tokens for r in items)
        total_cost = sum(r.cost_usd for r in items)

        match_candidates = [r for r in items if r.is_exact_match is not None]
        exact_match_rate: float | None = None
        if match_candidates:
            exact_match_rate = sum(1 for r in match_candidates if r.is_exact_match) / len(
                match_candidates
            )

        metrics.append(
            ModelMetrics(
                model=model,
                total_requests=len(items),
                successful_requests=len(successes),
                failed_requests=len(failures),
                avg_latency_ms=(sum(latencies) / len(latencies)) if latencies else 0.0,
                p50_latency_ms=percentile(latencies, 50),
                p95_latency_ms=percentile(latencies, 95),
                total_input_tokens=total_input,
                total_output_tokens=total_output,
                total_tokens=total_input + total_output,
                total_cost_usd=round(total_cost, 8),
                exact_match_rate=exact_match_rate,
            )
        )
    return metrics
