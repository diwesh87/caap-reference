"""FastAPI dependency wiring — dependency injection, no service instantiated
directly inside a route handler. Every route depends on these factories, so
swapping an implementation (e.g. the Decision Engine) happens in exactly one
place.
"""

from __future__ import annotations

from fastapi import Depends

from caap.core.config import Settings, get_settings
from caap.database.session import get_session  # re-exported for route imports
from caap.pipeline.decision_pipeline import DecisionPipeline
from caap.services.audit_service import AuditService
from caap.services.benchmark_service import BenchmarkService
from caap.services.confidence_engine import ConfidenceEngine
from caap.services.contestability_service import ContestabilityService
from caap.services.decision_engine import RuleBasedEngineV1
from caap.services.decision_logger import DecisionLogger
from caap.services.escalation_service import EscalationService
from caap.services.explanation_generator import ExplanationGenerator
from caap.services.feature_extraction import FeatureExtractionService
from caap.services.latency_tracker import LatencyTracker, latency_tracker
from caap.services.metrics_service import CaapMetricsService
from caap.services.threshold_engine import ThresholdEngine

__all__ = ["get_session"]


def get_decision_logger() -> DecisionLogger:
    return DecisionLogger()


def get_latency_tracker() -> LatencyTracker:
    return latency_tracker


def get_pipeline(
    settings: Settings = Depends(get_settings),
    decision_logger: DecisionLogger = Depends(get_decision_logger),
) -> DecisionPipeline:
    return DecisionPipeline(
        feature_extraction=FeatureExtractionService(),
        decision_engine=RuleBasedEngineV1(),
        confidence_engine=ConfidenceEngine(),
        threshold_engine=ThresholdEngine(),
        escalation_service=EscalationService(),
        explanation_generator=ExplanationGenerator(),
        decision_logger=decision_logger,
        settings=settings,
    )


def get_audit_service(
    decision_logger: DecisionLogger = Depends(get_decision_logger),
) -> AuditService:
    return AuditService(decision_logger)


def get_contestability_service(
    settings: Settings = Depends(get_settings),
    decision_logger: DecisionLogger = Depends(get_decision_logger),
) -> ContestabilityService:
    return ContestabilityService(settings, decision_logger)


def get_metrics_service(
    tracker: LatencyTracker = Depends(get_latency_tracker),
) -> CaapMetricsService:
    return CaapMetricsService(tracker)


def get_benchmark_service() -> BenchmarkService:
    return BenchmarkService()
