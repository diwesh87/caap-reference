"""Proposition test hooks (Module 9, ADR-005), exercised directly against
BenchmarkService rather than through the API layer (see tests/api/test_benchmarks_api.py
for the HTTP-level equivalents, including the 403-when-disabled behavior)."""

from __future__ import annotations

import pytest

from caap.services.benchmark_service import BenchmarkService


@pytest.mark.asyncio
async def test_proposition_1_latency_benchmark_produces_comparative_data(pipeline):
    """Proposition 1: decision latency with full accountability logging is
    higher than without it. This test doesn't assert statistical
    significance (that's a claim about repeated real measurements, not a
    unit test) — it asserts the benchmark harness itself produces the data
    the proposition is a claim about, and that both arms actually ran."""
    service = BenchmarkService()
    result = await service.run_latency_benchmark(pipeline, sample_size=5)

    assert result.sample_size == 5
    assert result.with_accountability_ms >= 0
    assert result.without_accountability_ms >= 0
    assert result.delta_ms == pytest.approx(
        result.with_accountability_ms - result.without_accountability_ms
    )


@pytest.mark.asyncio
async def test_proposition_1_benchmark_never_touches_the_real_database(pipeline, db_session):
    """Running the benchmark must not pollute the real decision log."""
    from caap.services.decision_logger import DecisionLogger

    service = BenchmarkService()
    await service.run_latency_benchmark(pipeline, sample_size=3)

    decisions = await DecisionLogger().list_decisions(db_session)
    assert decisions == []


@pytest.mark.asyncio
async def test_proposition_2_partition_simulation_halts_rather_than_emits(pipeline):
    """Proposition 2: under partition (audit store unreachable), the system
    must halt/escalate rather than silently produce an unaccountable
    decision. A CAAP-compliant implementation should report
    correctly_halted_or_escalated=True here; a naive availability-first
    implementation that swallowed the persistence error and returned a
    decision anyway would fail this assertion."""
    service = BenchmarkService()
    result = await service.run_partition_simulation(pipeline)

    assert result.audit_store_available is False
    assert result.decision_emitted is False
    assert result.correctly_halted_or_escalated is True
