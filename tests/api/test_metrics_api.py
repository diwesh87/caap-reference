from __future__ import annotations

import pytest

from tests.conftest import borderline_resume, strong_resume


@pytest.mark.asyncio
async def test_caap_metrics_endpoint_returns_all_fields(app_client):
    await app_client.post("/decisions", json=strong_resume())
    await app_client.post("/decisions", json=borderline_resume())

    response = await app_client.get("/metrics/caap")
    assert response.status_code == 200
    body = response.json()
    expected_fields = {
        "audit_coverage_rate",
        "explanation_completeness",
        "confidence_floor_compliance",
        "contestation_response_time_hours",
        "average_confidence_score_7d",
        "escalation_rate",
        "appeal_rate",
        "audit_completeness",
        "latency_p50_ms",
        "latency_p95_ms",
        "latency_p99_ms",
        "throughput_per_minute",
    }
    assert expected_fields <= body.keys()
    assert body["confidence_floor_compliance"] == 1.0


@pytest.mark.asyncio
async def test_caap_metrics_on_empty_system(app_client):
    response = await app_client.get("/metrics/caap")
    assert response.status_code == 200
    assert response.json()["confidence_floor_compliance"] == 1.0
