"""Acc.3 — Contestability.

'A defined mechanism exists through which an affected party can query,
challenge, and receive a substantive response within a bounded timeframe,
with a documented resolution pathway.' (caap-spec/spec/caap-framework.md)
"""

from __future__ import annotations

import datetime as dt

import pytest

from caap.core.constants import ResolutionDecision
from caap.core.exceptions import ResourceNotFoundError
from caap.schemas.appeal import AppealCreateRequest, AppealResolveRequest
from caap.schemas.decision import ResumeInput
from caap.services.audit_service import AuditService
from caap.services.contestability_service import ContestabilityService
from caap.services.decision_logger import DecisionLogger
from tests.conftest import strong_resume


@pytest.fixture
def service(settings) -> ContestabilityService:
    return ContestabilityService(settings, DecisionLogger())


@pytest.mark.asyncio
async def test_appeal_has_bounded_response_timeframe(pipeline, db_session, service, settings):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    appeal = await service.create_appeal(
        db_session,
        AppealCreateRequest(decision_id=decision.decision_id, appellant_reason="x", contact_reference="r"),
    )
    assert appeal.expected_response_by == appeal.acknowledgement_timestamp + dt.timedelta(
        hours=settings.appeal_sla_hours
    )


@pytest.mark.asyncio
async def test_appeal_has_documented_resolution_pathway_open_to_resolved(pipeline, db_session, service):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    appeal = await service.create_appeal(
        db_session,
        AppealCreateRequest(decision_id=decision.decision_id, appellant_reason="x", contact_reference="r"),
    )
    assert appeal.status == "OPEN"

    resolved = await service.resolve_appeal(
        db_session,
        appeal.appeal_id,
        AppealResolveRequest(
            reviewer_id="reviewer-1",
            resolution_decision=ResolutionDecision.UPHELD,
            resolution_reason="Reviewed and confirmed.",
        ),
    )
    assert resolved.status == "RESOLVED"
    assert resolved.resolution_reason == "Reviewed and confirmed."
    assert resolved.resolution_timestamp is not None


@pytest.mark.asyncio
async def test_appeal_cannot_be_filed_against_a_decision_absent_from_the_audit_trail(db_session, service):
    with pytest.raises(ResourceNotFoundError):
        await service.create_appeal(
            db_session,
            AppealCreateRequest(decision_id="fabricated-id", appellant_reason="x", contact_reference="r"),
        )


@pytest.mark.asyncio
async def test_filed_appeal_is_visible_in_the_decisions_audit_record(pipeline, db_session, service):
    """Resolution must be able to reference the original evidence — the
    appeal and the decision's Acc.1 record must be cross-linked."""
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    appeal = await service.create_appeal(
        db_session,
        AppealCreateRequest(decision_id=decision.decision_id, appellant_reason="x", contact_reference="r"),
    )
    reconstruction = await AuditService(DecisionLogger()).reconstruct(db_session, decision.decision_id)
    assert len(reconstruction.appeals) == 1
    assert reconstruction.appeals[0].appeal_id == appeal.appeal_id


@pytest.mark.asyncio
async def test_response_time_is_computed_not_self_reported(pipeline, db_session, service):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    appeal = await service.create_appeal(
        db_session,
        AppealCreateRequest(decision_id=decision.decision_id, appellant_reason="x", contact_reference="r"),
    )
    resolved = await service.resolve_appeal(
        db_session,
        appeal.appeal_id,
        AppealResolveRequest(
            reviewer_id="reviewer-1", resolution_decision=ResolutionDecision.UPHELD, resolution_reason="ok"
        ),
    )
    expected = (resolved.resolution_timestamp - resolved.acknowledgement_timestamp).total_seconds() / 3600.0
    assert resolved.response_time_hours == pytest.approx(expected)
