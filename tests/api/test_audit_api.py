from __future__ import annotations

import pytest

from tests.conftest import borderline_resume, strong_resume


@pytest.mark.asyncio
async def test_audit_reconstruction_returns_full_record(app_client):
    created = (await app_client.post("/decisions", json=strong_resume())).json()
    response = await app_client.get(f"/audit/{created['decision_id']}")
    assert response.status_code == 200
    body = response.json()
    assert body["decision"]["decision_id"] == created["decision_id"]
    assert body["explanation"]["decision_id"] == created["decision_id"]
    assert body["appeals"] == []
    assert len(body["timestamp_chain"]) > 0


@pytest.mark.asyncio
async def test_audit_works_for_escalated_decisions(app_client):
    created = (await app_client.post("/decisions", json=borderline_resume())).json()
    assert created["decision_output"] == "HUMAN_REVIEW"
    response = await app_client.get(f"/audit/{created['decision_id']}")
    assert response.status_code == 200
    assert response.json()["decision"]["decision_output"] == "HUMAN_REVIEW"


@pytest.mark.asyncio
async def test_audit_missing_decision_returns_404(app_client):
    response = await app_client.get("/audit/does-not-exist")
    assert response.status_code == 404
