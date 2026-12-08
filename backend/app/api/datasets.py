from __future__ import annotations

import csv
import io
import json
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import require_api_key
from app.models.models import Dataset, Prompt
from app.schemas.schemas import (
    DatasetCreate,
    DatasetListOut,
    DatasetOut,
    DatasetUpdate,
    PromptCreate,
    PromptOut,
)

router = APIRouter(prefix="/datasets", tags=["datasets"], dependencies=[Depends(require_api_key)])


def _dataset_to_list_out(dataset: Dataset) -> DatasetListOut:
    return DatasetListOut(
        id=dataset.id,
        name=dataset.name,
        description=dataset.description,
        created_at=dataset.created_at,
        prompt_count=len(dataset.prompts),
    )


@router.post("", response_model=DatasetOut, status_code=status.HTTP_201_CREATED)
def create_dataset(payload: DatasetCreate, db: Session = Depends(get_db)) -> Dataset:
    dataset = Dataset(name=payload.name, description=payload.description)
    db.add(dataset)
    db.flush()
    for p in payload.prompts:
        db.add(Prompt(dataset_id=dataset.id, text=p.text, category=p.category, expected=p.expected))
    db.commit()
    db.refresh(dataset)
    return dataset


@router.get("", response_model=list[DatasetListOut])
def list_datasets(db: Session = Depends(get_db)) -> list[DatasetListOut]:
    datasets = db.query(Dataset).order_by(Dataset.id.desc()).all()
    return [_dataset_to_list_out(d) for d in datasets]


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(dataset_id: int, db: Session = Depends(get_db)) -> Dataset:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset


@router.patch("/{dataset_id}", response_model=DatasetOut)
def update_dataset(
    dataset_id: int, payload: DatasetUpdate, db: Session = Depends(get_db)
) -> Dataset:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if payload.name is not None:
        dataset.name = payload.name
    if payload.description is not None:
        dataset.description = payload.description
    db.commit()
    db.refresh(dataset)
    return dataset


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_dataset(dataset_id: int, db: Session = Depends(get_db)) -> Response:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    db.delete(dataset)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{dataset_id}/prompts", response_model=PromptOut, status_code=status.HTTP_201_CREATED)
def add_prompt(dataset_id: int, payload: PromptCreate, db: Session = Depends(get_db)) -> Prompt:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    prompt = Prompt(
        dataset_id=dataset.id,
        text=payload.text,
        category=payload.category,
        expected=payload.expected,
    )
    db.add(prompt)
    db.commit()
    db.refresh(prompt)
    return prompt


def _parse_prompts_from_csv(content: str) -> list[PromptCreate]:
    reader = csv.DictReader(io.StringIO(content))
    prompts: list[PromptCreate] = []
    for row in reader:
        text = (row.get("text") or row.get("prompt") or "").strip()
        if not text:
            continue
        prompts.append(
            PromptCreate(
                text=text,
                category=(row.get("category") or "").strip(),
                expected=(row.get("expected") or None),
            )
        )
    return prompts


def _parse_prompts_from_json(content: str) -> list[PromptCreate]:
    data: Any = json.loads(content)
    items: list[dict[str, Any]]
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict) and isinstance(data.get("prompts"), list):
        items = data["prompts"]
    else:
        raise ValueError("JSON must be a list of prompts or an object with a 'prompts' list")

    prompts: list[PromptCreate] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        text = str(item.get("text") or item.get("prompt") or "").strip()
        if not text:
            continue
        expected = item.get("expected")
        prompts.append(
            PromptCreate(
                text=text,
                category=str(item.get("category") or ""),
                expected=str(expected) if expected is not None else None,
            )
        )
    return prompts


@router.post("/{dataset_id}/import", response_model=DatasetOut)
async def import_prompts(
    dataset_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)
) -> Dataset:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    raw = (await file.read()).decode("utf-8-sig")
    filename = (file.filename or "").lower()
    try:
        if filename.endswith(".csv"):
            prompts = _parse_prompts_from_csv(raw)
        elif filename.endswith(".json"):
            prompts = _parse_prompts_from_json(raw)
        else:
            # Try JSON then CSV.
            try:
                prompts = _parse_prompts_from_json(raw)
            except Exception:
                prompts = _parse_prompts_from_csv(raw)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse file: {exc}") from exc

    if not prompts:
        raise HTTPException(status_code=400, detail="No valid prompts found in file")

    for p in prompts:
        db.add(Prompt(dataset_id=dataset.id, text=p.text, category=p.category, expected=p.expected))
    db.commit()
    db.refresh(dataset)
    return dataset
