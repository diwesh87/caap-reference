"""Benchmark Service — Proposition test hooks, Module 9 (ADR-005).

Backs the two non-production endpoints gated behind CAAP_BENCHMARKS_ENABLED:

- Proposition 1 (Accountability-Availability trade-off): compares pipeline
  latency with the accountability layer engaged vs. bypassed entirely.
- Proposition 2 (Accountability deficit under partition): simulates the
  audit store being unreachable and checks that the pipeline refuses to
  emit a decision rather than silently producing an unaccountable one.

Neither endpoint touches the real application database — both stand up (and
tear down) their own throwaway SQLite stores, so running a benchmark can
never pollute the real decision log or its metrics.
"""

from __future__ import annotations

import statistics
import time

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from caap.database.base import Base
from caap.database.session import install_immutability_guards
from caap.pipeline.decision_pipeline import DecisionPipeline
from caap.schemas.decision import ResumeInput
from caap.schemas.metrics import LatencyBenchmarkResult, PartitionSimulationResult


def _sample_resumes(n: int) -> list[ResumeInput]:
    """Deterministic synthetic resumes for benchmark sampling only — not the
    dataset used for demo seeding (see data/synthetic_resumes.json)."""
    resumes = []
    for i in range(n):
        years = float(i % 15)
        resumes.append(
            ResumeInput(
                candidate_ref=f"benchmark-{i}",
                years_experience=years,
                skills=[f"skill_{j}" for j in range(i % 9)],
                education_level=["none", "bachelor", "master", "phd"][i % 4],
                certifications=[f"cert_{j}" for j in range(i % 3)],
                prior_titles=["Senior Engineer"] if i % 2 == 0 else ["Engineer"],
                portfolio_url_present=bool(i % 2),
            )
        )
    return resumes


class BenchmarkService:
    async def run_latency_benchmark(
        self, pipeline: DecisionPipeline, sample_size: int = 20
    ) -> LatencyBenchmarkResult:
        resumes = _sample_resumes(sample_size)

        without_times_ms: list[float] = []
        for resume in resumes:
            start = time.perf_counter()
            await pipeline.run_without_accountability(resume)
            without_times_ms.append((time.perf_counter() - start) * 1000)

        scratch_engine = create_async_engine(
            "sqlite+aiosqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        async with scratch_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        await install_immutability_guards(scratch_engine)
        scratch_session_factory = async_sessionmaker(scratch_engine, expire_on_commit=False)

        with_times_ms: list[float] = []
        try:
            async with scratch_session_factory() as session:
                for resume in resumes:
                    start = time.perf_counter()
                    await pipeline.run(session, resume)
                    with_times_ms.append((time.perf_counter() - start) * 1000)
        finally:
            await scratch_engine.dispose()

        with_mean = statistics.mean(with_times_ms)
        without_mean = statistics.mean(without_times_ms)

        return LatencyBenchmarkResult(
            with_accountability_ms=with_mean,
            without_accountability_ms=without_mean,
            delta_ms=with_mean - without_mean,
            sample_size=sample_size,
        )

    async def run_partition_simulation(self, pipeline: DecisionPipeline) -> PartitionSimulationResult:
        resume = _sample_resumes(1)[0]

        # An engine pointed at a store with no tables and no immutability
        # guards installed — standing in for "the audit store is unreachable."
        # No create_all() call here is deliberate: the first write attempt
        # inside the pipeline must fail, simulating unavailability rather
        # than a normal empty database.
        unreachable_engine = create_async_engine(
            "sqlite+aiosqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        session_factory = async_sessionmaker(unreachable_engine, expire_on_commit=False)

        decision_emitted = False
        try:
            async with session_factory() as session:
                decision = await pipeline.run(session, resume)
                decision_emitted = decision is not None
        except Exception:  # noqa: BLE001 — deliberately broad: any failure mode of
            # an unreachable audit store (missing table, connection error, ...)
            # must count as "correctly refused to emit," not just specific ones.
            decision_emitted = False
        finally:
            await unreachable_engine.dispose()

        return PartitionSimulationResult(
            audit_store_available=False,
            decision_emitted=decision_emitted,
            correctly_halted_or_escalated=not decision_emitted,
        )
