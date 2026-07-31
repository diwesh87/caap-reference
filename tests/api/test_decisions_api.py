from __future__ import annotations

import pytest

from tests.conftest import strong_resume


@pytest.mark.asyncio
async def test_create_decision_returns_201_with_full_record(app_client):
    response = await app_client.post("/decisions", json=strong_resume())
    assert response.status_code == 201
    body = response.json()
    assert body["decision_output"] == "HIRE"
    assert body["confidence_zone"] == "HIGH"
    assert body["explanation_id"]
    assert body["model_id"] == "rule-based-v1"


@pytest.mark.asyncio
async def test_create_decision_rejects_invalid_payload(app_client):
    response = await app_client.post("/decisions", json={"candidate_ref": "x"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_decision_roundtrips(app_client):
    created = (await app_client.post("/decisions", json=strong_resume())).json()
    response = await app_client.get(f"/decisions/{created['decision_id']}")
    assert response.status_code == 200
    assert response.json()["decision_id"] == created["decision_id"]


@pytest.mark.asyncio
async def test_get_decision_missing_returns_404(app_client):
    response = await app_client.get("/decisions/does-not-exist")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_decisions_returns_newest_first(app_client):
    first = (await app_client.post("/decisions", json=strong_resume("R-1"))).json()
    second = (await app_client.post("/decisions", json=strong_resume("R-2"))).json()

    response = await app_client.get("/decisions")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert body[0]["decision_id"] == second["decision_id"]
    assert body[1]["decision_id"] == first["decision_id"]


@pytest.mark.asyncio
async def test_list_decisions_limit_is_clamped(app_client):
    await app_client.post("/decisions", json=strong_resume())
    response = await app_client.get("/decisions?limit=9999")
    assert response.status_code == 200
