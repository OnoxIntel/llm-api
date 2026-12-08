from __future__ import annotations

import io
import json

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_auth_required(client: TestClient) -> None:
    resp = client.get("/datasets")
    assert resp.status_code == 401


def test_create_and_get_dataset(client: TestClient, auth_headers: dict[str, str]) -> None:
    payload = {
        "name": "Math prompts",
        "description": "Simple math",
        "prompts": [{"text": "2+2", "category": "math", "expected": "4"}],
    }
    resp = client.post("/datasets", json=payload, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Math prompts"
    assert len(data["prompts"]) == 1

    get_resp = client.get(f"/datasets/{data['id']}", headers=auth_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == data["id"]


def test_list_update_delete_dataset(client: TestClient, auth_headers: dict[str, str]) -> None:
    create = client.post(
        "/datasets",
        json={"name": "Temp", "description": "", "prompts": []},
        headers=auth_headers,
    )
    dataset_id = create.json()["id"]

    listing = client.get("/datasets", headers=auth_headers)
    assert listing.status_code == 200
    assert any(d["id"] == dataset_id for d in listing.json())

    updated = client.patch(
        f"/datasets/{dataset_id}",
        json={"name": "Updated name"},
        headers=auth_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Updated name"

    deleted = client.delete(f"/datasets/{dataset_id}", headers=auth_headers)
    assert deleted.status_code == 204

    missing = client.get(f"/datasets/{dataset_id}", headers=auth_headers)
    assert missing.status_code == 404


def test_import_prompts_csv(client: TestClient, auth_headers: dict[str, str]) -> None:
    create = client.post(
        "/datasets",
        json={"name": "CSV import", "description": "", "prompts": []},
        headers=auth_headers,
    )
    dataset_id = create.json()["id"]

    csv_content = "text,category,expected\nHello, greeting,Hi\nWhat is 2+2?,math,4\n"
    files = {"file": ("prompts.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    resp = client.post(f"/datasets/{dataset_id}/import", files=files, headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["prompts"]) == 2


def test_import_prompts_json(client: TestClient, auth_headers: dict[str, str]) -> None:
    create = client.post(
        "/datasets",
        json={"name": "JSON import", "description": "", "prompts": []},
        headers=auth_headers,
    )
    dataset_id = create.json()["id"]

    payload = [{"text": "Ping", "category": "test", "expected": "Pong"}]
    files = {
        "file": (
            "prompts.json",
            io.BytesIO(json.dumps(payload).encode("utf-8")),
            "application/json",
        )
    }
    resp = client.post(f"/datasets/{dataset_id}/import", files=files, headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["prompts"]) == 1
    assert body["prompts"][0]["text"] == "Ping"


def _create_dataset_with_prompts(client: TestClient, auth_headers: dict[str, str]) -> int:
    payload = {
        "name": "Eval dataset",
        "description": "For runs",
        "prompts": [
            {"text": "Say hello", "category": "greeting", "expected": "hello"},
            {"text": "What is 2+2?", "category": "math", "expected": "4"},
        ],
    }
    resp = client.post("/datasets", json=payload, headers=auth_headers)
    assert resp.status_code == 201
    return int(resp.json()["id"])


def test_create_run_mock_mode_completes(client: TestClient, auth_headers: dict[str, str]) -> None:
    dataset_id = _create_dataset_with_prompts(client, auth_headers)
    resp = client.post(
        "/runs",
        json={
            "dataset_id": dataset_id,
            "models": ["mock-small", "mock-large"],
            "metrics": ["latency", "tokens", "cost", "exact_match"],
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    run = resp.json()
    assert run["status"] in {"queued", "running", "completed"}
    run_id = run["id"]

    detail = client.get(f"/runs/{run_id}", headers=auth_headers)
    assert detail.status_code == 200
    body = detail.json()
    assert body["status"] == "completed"
    # 2 prompts * 2 models = 4 results
    assert len(body["results"]) == 4
    assert "models" in body["summary"]
    assert len(body["summary"]["models"]) == 2


def test_run_compare_and_export(client: TestClient, auth_headers: dict[str, str]) -> None:
    dataset_id = _create_dataset_with_prompts(client, auth_headers)
    run = client.post(
        "/runs",
        json={
            "dataset_id": dataset_id,
            "models": ["mock-small", "mock-large"],
            "metrics": ["latency"],
        },
        headers=auth_headers,
    ).json()
    run_id = run["id"]

    compare = client.get(f"/runs/{run_id}/compare", headers=auth_headers)
    assert compare.status_code == 200
    cmp_body = compare.json()
    assert cmp_body["run_id"] == run_id
    assert len(cmp_body["models"]) == 2
    model_names = {m["model"] for m in cmp_body["models"]}
    assert model_names == {"mock-small", "mock-large"}
    for m in cmp_body["models"]:
        assert m["p50_latency_ms"] >= 0
        assert m["p95_latency_ms"] >= 0
        assert m["total_tokens"] >= 0

    filtered = client.get(
        f"/runs/{run_id}/compare",
        params={"model_a": "mock-small", "model_b": "mock-large"},
        headers=auth_headers,
    )
    assert filtered.status_code == 200
    assert len(filtered.json()["models"]) == 2

    export = client.get(f"/runs/{run_id}/export", headers=auth_headers)
    assert export.status_code == 200
    assert "text/csv" in export.headers["content-type"]
    assert "result_id" in export.text
    assert "mock-small" in export.text
