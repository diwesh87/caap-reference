"""Pydantic models for GET /metrics/caap and the benchmark endpoints.

Field semantics and formulas are defined in caap-spec/spec/caap-metrics.md —
this module only carries the shape.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class CaapMetrics(BaseModel):
    audit_coverage_rate: float = Field(ge=0, le=1)
    explanation_completeness: float = Field(ge=0, le=1)
    confidence_floor_compliance: float = Field(
        ge=0, le=1, description="Critical: below 1.0 means Acc.4 was violated."
    )
    contestation_response_time_hours: float = Field(ge=0)
    average_confidence_score_7d: float = Field(ge=0, le=1)
    escalation_rate: float = Field(ge=0, le=1)
    appeal_rate: float = Field(ge=0, le=1)
    audit_completeness: float = Field(ge=0, le=1)
    latency_p50_ms: float = Field(ge=0)
    latency_p95_ms: float = Field(ge=0)
    latency_p99_ms: float = Field(ge=0)
    throughput_per_minute: float = Field(ge=0)


class LatencyBenchmarkResult(BaseModel):
    with_accountability_ms: float
    without_accountability_ms: float
    delta_ms: float
    sample_size: int


class PartitionSimulationResult(BaseModel):
    audit_store_available: bool
    decision_emitted: bool
    correctly_halted_or_escalated: bool
