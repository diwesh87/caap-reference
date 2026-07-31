from __future__ import annotations

import pytest

from tests.conftest import strong_resume


async def _create_decision(app_client) -> str:
    created = (await app_client.post("/decisions", json=strong_resume())).json()
    return created["decision_id"]


@pytest.mark.asyncio
async def test_create_appeal_returns_201(app_client):
    decision_id = await _create_decision(app_client)
    response = await app_client.post(
        "/appeal",
        json={"decision_id": decision_id, "appellant_reason": "I disagree", "contact_reference": "ref-1"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "OPEN"
    assert body["decision_id"] == decision_id


@pytest.mark.asyncio
async def test_create_appeal_against_missing_decision_returns_404(app_client):
    response = await app_client.post(
        "/appeal",
        json={"decision_id": "does-not-exist", "appellant_reason": "x", "contact_reference": "r"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_appeal_roundtrips(app_client):
    decision_id = await _create_decision(app_client)
    created = (
        await app_client.post(
            "/appeal", json={"decision_id": decision_id, "appellant_reason": "x", "contact_reference": "r"}
        )
    ).json()
    response = await app_client.get(f"/appeal/{created['appeal_id']}")
    assert response.status_code == 200
    assert response.json()["appeal_id"] == created["appeal_id"]


@pytest.mark.asyncio
async def test_get_appeal_missing_returns_404(app_client):
    response = await app_client.get("/appeal/does-not-exist")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_appeal_metrics_route_does_not_collide_with_appeal_id_route(app_client):
    decision_id = await _create_decision(app_client)
    await app_client.post(
        "/appeal", json={"decision_id": decision_id, "appellant_reason": "x", "contact_reference": "r"}
    )
    response = await app_client.get("/appeal/metrics")
    assert response.status_code == 200
    body = response.json()
    assert "open_appeals" in body


@pytest.mark.asyncio
async def test_resolve_appeal_and_double_resolve_conflict(app_client):
    decision_id = await _create_decision(app_client)
    appeal = (
        await app_client.post(
            "/appeal", json={"decision_id": decision_id, "appellant_reason": "x", "contact_reference": "r"}
        )
    ).json()

    resolve_payload = {
        "reviewer_id": "reviewer-1",
        "resolution_decision": "UPHELD",
        "resolution_reason": "Confirmed after review.",
    }
    response = await app_client.patch(f"/appeal/{appeal['appeal_id']}/resolve", json=resolve_payload)
    assert response.status_code == 200
    assert response.json()["status"] == "RESOLVED"

    conflict = await app_client.patch(f"/appeal/{appeal['appeal_id']}/resolve", json=resolve_payload)
    assert conflict.status_code == 409


@pytest.mark.asyncio
async def test_resolve_missing_appeal_returns_404(app_client):
    response = await app_client.patch(
        "/appeal/does-not-exist/resolve",
        json={"reviewer_id": "r", "resolution_decision": "UPHELD", "resolution_reason": "x"},
    )
    assert response.status_code == 404
