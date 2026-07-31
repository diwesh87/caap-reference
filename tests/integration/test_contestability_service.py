from __future__ import annotations

import datetime as dt

import pytest

from caap.core.constants import ResolutionDecision
from caap.core.exceptions import AppealAlreadyResolvedError, ResourceNotFoundError
from caap.schemas.appeal import AppealCreateRequest, AppealResolveRequest
from caap.schemas.decision import ResumeInput
from caap.services.contestability_service import ContestabilityService
from caap.services.decision_logger import DecisionLogger
from tests.conftest import strong_resume


@pytest.fixture
def service(settings) -> ContestabilityService:
    return ContestabilityService(settings, DecisionLogger())


@pytest.mark.asyncio
async def test_create_appeal_sets_sla_bound_expected_response(pipeline, db_session, service, settings):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    appeal = await service.create_appeal(
        db_session,
        AppealCreateRequest(
            decision_id=decision.decision_id, appellant_reason="disagree", contact_reference="ref-1"
        ),
    )
    assert appeal.status == "OPEN"
    delta = appeal.expected_response_by - appeal.acknowledgement_timestamp
    assert delta == dt.timedelta(hours=settings.appeal_sla_hours)


@pytest.mark.asyncio
async def test_create_appeal_against_nonexistent_decision_raises(db_session, service):
    with pytest.raises(ResourceNotFoundError):
        await service.create_appeal(
            db_session,
            AppealCreateRequest(
                decision_id="does-not-exist", appellant_reason="x", contact_reference="ref-1"
            ),
        )


@pytest.mark.asyncio
async def test_resolve_appeal_computes_response_time_and_closes(pipeline, db_session, service):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    appeal = await service.create_appeal(
        db_session,
        AppealCreateRequest(decision_id=decision.decision_id, appellant_reason="x", contact_reference="r"),
    )

    resolved = await service.resolve_appeal(
        db_session,
        appeal.appeal_id,
        AppealResolveRequest(
            reviewer_id="reviewer-1",
            resolution_decision=ResolutionDecision.UPHELD,
            resolution_reason="Confirmed after review.",
        ),
    )
    assert resolved.status == "RESOLVED"
    assert resolved.response_time_hours is not None
    assert resolved.response_time_hours >= 0


@pytest.mark.asyncio
async def test_resolve_appeal_twice_raises(pipeline, db_session, service):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    appeal = await service.create_appeal(
        db_session,
        AppealCreateRequest(decision_id=decision.decision_id, appellant_reason="x", contact_reference="r"),
    )
    request = AppealResolveRequest(
        reviewer_id="reviewer-1",
        resolution_decision=ResolutionDecision.UPHELD,
        resolution_reason="ok",
    )
    await service.resolve_appeal(db_session, appeal.appeal_id, request)
    with pytest.raises(AppealAlreadyResolvedError):
        await service.resolve_appeal(db_session, appeal.appeal_id, request)


@pytest.mark.asyncio
async def test_resolving_appeal_records_human_review(pipeline, db_session, service):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    appeal = await service.create_appeal(
        db_session,
        AppealCreateRequest(decision_id=decision.decision_id, appellant_reason="x", contact_reference="r"),
    )
    await service.resolve_appeal(
        db_session,
        appeal.appeal_id,
        AppealResolveRequest(
            reviewer_id="reviewer-9",
            resolution_decision=ResolutionDecision.OVERTURNED,
            resolution_reason="Corrected.",
        ),
    )
    review = await DecisionLogger().get_human_review(db_session, decision.decision_id)
    assert review is not None
    assert review.reviewer_id == "reviewer-9"


@pytest.mark.asyncio
async def test_metrics_reflect_open_and_resolved_counts(pipeline, db_session, service):
    d1 = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume("R-A")))
    d2 = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume("R-B")))

    await service.create_appeal(
        db_session, AppealCreateRequest(decision_id=d1.decision_id, appellant_reason="x", contact_reference="r")
    )
    appeal2 = await service.create_appeal(
        db_session, AppealCreateRequest(decision_id=d2.decision_id, appellant_reason="x", contact_reference="r")
    )
    await service.resolve_appeal(
        db_session,
        appeal2.appeal_id,
        AppealResolveRequest(
            reviewer_id="r1", resolution_decision=ResolutionDecision.UPHELD, resolution_reason="ok"
        ),
    )

    metrics = await service.get_metrics(db_session)
    assert metrics.open_appeals == 1
    assert metrics.resolution_rate == pytest.approx(0.5)
