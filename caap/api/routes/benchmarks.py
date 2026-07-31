"""Proposition test hooks — Module 9 (ADR-005). NOT production endpoints.

Every route in this file returns 403 unless CAAP_BENCHMARKS_ENABLED=true.
Neither endpoint reads or writes the real application database — see
caap.services.benchmark_service for why.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from caap.api.dependencies import get_benchmark_service, get_pipeline
from caap.core.config import Settings, get_settings
from caap.pipeline.decision_pipeline import DecisionPipeline
from caap.schemas.metrics import LatencyBenchmarkResult, PartitionSimulationResult
from caap.services.benchmark_service import BenchmarkService

router = APIRouter(prefix="/benchmark", tags=["benchmarks"])


def _require_enabled(settings: Settings) -> None:
    if not settings.benchmarks_enabled:
        raise HTTPException(
            status_code=403,
            detail="Benchmark endpoints are disabled. Set CAAP_BENCHMARKS_ENABLED=true "
            "to enable them. They are not intended for production deployments (ADR-005).",
        )


@router.get("/latency", response_model=LatencyBenchmarkResult)
async def latency_benchmark(
    settings: Settings = Depends(get_settings),
    pipeline: DecisionPipeline = Depends(get_pipeline),
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
) -> LatencyBenchmarkResult:
    _require_enabled(settings)
    return await benchmark_service.run_latency_benchmark(pipeline)


@router.post("/partition-simulation", response_model=PartitionSimulationResult)
async def partition_simulation(
    settings: Settings = Depends(get_settings),
    pipeline: DecisionPipeline = Depends(get_pipeline),
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
) -> PartitionSimulationResult:
    _require_enabled(settings)
    return await benchmark_service.run_partition_simulation(pipeline)
