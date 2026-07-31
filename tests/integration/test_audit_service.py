from __future__ import annotations

import pytest

from caap.core.exceptions import ResourceNotFoundError
from caap.schemas.decision import ResumeInput
from caap.services.audit_service import AuditService
from caap.services.decision_logger import DecisionLogger
from tests.conftest import borderline_resume, strong_resume

audit_service = AuditService(DecisionLogger())


@pytest.mark.asyncio
async def test_reconstruction_includes_decision_and_explanation(pipeline, db_session):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    reconstruction = await audit_service.reconstruct(db_session, decision.decision_id)

    assert reconstruction.decision.decision_id == decision.decision_id
    assert reconstruction.explanation.decision_id == decision.decision_id
    assert reconstruction.appeals == []
    assert reconstruction.human_review is None
    assert len(reconstruction.timestamp_chain) >= 1


@pytest.mark.asyncio
async def test_reconstruction_works_for_escalated_decisions(pipeline, db_session):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(borderline_resume()))
    reconstruction = await audit_service.reconstruct(db_session, decision.decision_id)
    assert reconstruction.decision.decision_output.value == "HUMAN_REVIEW"
    assert "safeguard" in reconstruction.explanation.decision_reason


@pytest.mark.asyncio
async def test_reconstruction_missing_decision_raises(db_session):
    with pytest.raises(ResourceNotFoundError):
        await audit_service.reconstruct(db_session, "does-not-exist")
