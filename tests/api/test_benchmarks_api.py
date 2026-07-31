from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_benchmarks_disabled_by_default_returns_403(app_client):
    assert (await app_client.get("/benchmark/latency")).status_code == 403
    assert (await app_client.post("/benchmark/partition-simulation")).status_code == 403


@pytest.mark.asyncio
async def test_latency_benchmark_enabled_returns_comparative_result(app_client_benchmarks_enabled):
    response = await app_client_benchmarks_enabled.get("/benchmark/latency")
    assert response.status_code == 200
    body = response.json()
    assert body["sample_size"] > 0
    assert body["with_accountability_ms"] >= 0
    assert body["without_accountability_ms"] >= 0


@pytest.mark.asyncio
async def test_partition_simulation_enabled_reports_correct_halt(app_client_benchmarks_enabled):
    response = await app_client_benchmarks_enabled.post("/benchmark/partition-simulation")
    assert response.status_code == 200
    body = response.json()
    assert body["audit_store_available"] is False
    assert body["decision_emitted"] is False
    assert body["correctly_halted_or_escalated"] is True
