from __future__ import annotations

import pytest

from caap.core.constants import ResolutionDecision
from caap.schemas.appeal import AppealCreateRequest, AppealResolveRequest
from caap.schemas.decision import ResumeInput
from caap.services.contestability_service import ContestabilityService
from caap.services.decision_logger import DecisionLogger
from caap.services.latency_tracker import LatencyTracker
from caap.services.metrics_service import CaapMetricsService
from tests.conftest import borderline_resume, moderate_resume, strong_resume, unsuitable_resume


@pytest.fixture
def metrics_service() -> CaapMetricsService:
    return CaapMetricsService(LatencyTracker())


@pytest.mark.asyncio
async def test_metrics_on_empty_log_are_vacuously_compliant(db_session, metrics_service):
    metrics = await metrics_service.compute(db_session)
    assert metrics.audit_coverage_rate == 1.0
    assert metrics.explanation_completeness == 1.0
    assert metrics.confidence_floor_compliance == 1.0
    assert metrics.escalation_rate == 0.0
    assert metrics.appeal_rate == 0.0


@pytest.mark.asyncio
async def test_confidence_floor_compliance_is_perfect_across_all_zones(pipeline, db_session, metrics_service):
    for resume in (strong_resume(), unsuitable_resume(), borderline_resume(), moderate_resume()):
        await pipeline.run(db_session, ResumeInput.model_validate(resume))

    metrics = await metrics_service.compute(db_session)
    # Confidence Floor Compliance MUST be 1.0: no LOW-zone decision may ever
    # be anything other than HUMAN_REVIEW (Acc.4). This is the metric that
    # would catch a regression in ADR-003's hard branch.
    assert metrics.confidence_floor_compliance == 1.0


@pytest.mark.asyncio
async def test_escalation_rate_reflects_only_human_review_decisions(pipeline, db_session, metrics_service):
    await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    await pipeline.run(db_session, ResumeInput.model_validate(borderline_resume()))

    metrics = await metrics_service.compute(db_session)
    assert metrics.escalation_rate == pytest.approx(0.5)


@pytest.mark.asyncio
async def test_audit_coverage_and_explanation_completeness_are_full_after_normal_runs(
    pipeline, db_session, metrics_service
):
    for resume in (strong_resume(), moderate_resume(), borderline_resume()):
        await pipeline.run(db_session, ResumeInput.model_validate(resume))

    metrics = await metrics_service.compute(db_session)
    assert metrics.audit_coverage_rate == 1.0
    assert metrics.explanation_completeness == 1.0


@pytest.mark.asyncio
async def test_contestation_response_time_reflects_resolved_appeals(pipeline, db_session, metrics_service, settings):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    contestability = ContestabilityService(settings, DecisionLogger())
    appeal = await contestability.create_appeal(
        db_session,
        AppealCreateRequest(decision_id=decision.decision_id, appellant_reason="x", contact_reference="r"),
    )
    resolved = await contestability.resolve_appeal(
        db_session,
        appeal.appeal_id,
        AppealResolveRequest(
            reviewer_id="r1", resolution_decision=ResolutionDecision.UPHELD, resolution_reason="ok"
        ),
    )

    metrics = await metrics_service.compute(db_session)
    assert metrics.contestation_response_time_hours == pytest.approx(resolved.response_time_hours)


@pytest.mark.asyncio
async def test_audit_completeness_below_one_for_unreviewed_escalation(pipeline, db_session, metrics_service):
    await pipeline.run(db_session, ResumeInput.model_validate(borderline_resume()))
    metrics = await metrics_service.compute(db_session)
    # A HUMAN_REVIEW decision with no completed human review yet is a real,
    # legitimate gap in Audit Completeness — not a bug (see metrics_service docstring).
    assert metrics.audit_completeness < 1.0
