from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.models import RunStatus


class PromptBase(BaseModel):
    text: str = Field(min_length=1)
    category: str = ""
    expected: str | None = None


class PromptCreate(PromptBase):
    pass


class PromptOut(PromptBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_id: int


class DatasetBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""


class DatasetCreate(DatasetBase):
    prompts: list[PromptCreate] = []


class DatasetUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None


class DatasetOut(DatasetBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    prompts: list[PromptOut] = []


class DatasetListOut(DatasetBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    prompt_count: int = 0


class RunCreate(BaseModel):
    dataset_id: int
    models: list[str] = Field(min_length=1)
    metrics: list[str] = Field(default_factory=lambda: ["latency", "tokens", "cost", "exact_match"])


class ResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_id: int
    prompt_id: int
    model: str
    output: str
    expected: str | None
    input_tokens: int
    output_tokens: int
    latency_ms: float
    cost_usd: float
    is_exact_match: bool | None
    error: str | None
    created_at: datetime


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_id: int
    models: list[str]
    metrics: list[str]
    status: RunStatus
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    error: str | None


class RunDetailOut(RunOut):
    results: list[ResultOut] = []
    summary: dict[str, Any] = {}


class ModelMetrics(BaseModel):
    model: str
    total_requests: int
    successful_requests: int
    failed_requests: int
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    total_input_tokens: int
    total_output_tokens: int
    total_tokens: int
    total_cost_usd: float
    exact_match_rate: float | None


class ComparisonOut(BaseModel):
    run_id: int
    dataset_id: int
    models: list[ModelMetrics]
