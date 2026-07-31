"""Acc.1 — Traceability.

'Every decision is reconstructable from logged inputs, model version,
confidence score, decision boundary parameters, and authorising process —
independently of subsequent model versions or retraining.'
(caap-spec/spec/caap-framework.md)
"""

from __future__ import annotations

import datetime as dt

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from caap.pipeline.decision_pipeline import DecisionPipeline
from caap.schemas.decision import ResumeInput
from caap.services.audit_service import AuditService
from caap.services.confidence_engine import ConfidenceEngine
from caap.services.decision_engine import RuleBasedEngineV1
from caap.services.decision_logger import DecisionLogger
from caap.services.escalation_service import EscalationService
from caap.services.explanation_generator import ExplanationGenerator
from caap.services.feature_extraction import FeatureExtractionService
from caap.services.threshold_engine import ThresholdEngine
from tests.conftest import make_test_settings, strong_resume


def _pipeline_with_model_version(version: str) -> DecisionPipeline:
    # model_id/model_version are properties of the DecisionEngine instance
    # (ADR-004), not of Settings — simulate "a newer model got deployed" by
    # giving this engine instance a different version, the same way a real
    # v2 DecisionEngine implementation would declare its own version.
    engine = RuleBasedEngineV1()
    engine.model_version = version
    settings = make_test_settings()
    return DecisionPipeline(
        feature_extraction=FeatureExtractionService(),
        decision_engine=engine,
        confidence_engine=ConfidenceEngine(),
        threshold_engine=ThresholdEngine(),
        escalation_service=EscalationService(),
        explanation_generator=ExplanationGenerator(),
        decision_logger=DecisionLogger(),
        settings=settings,
    )


@pytest.mark.asyncio
async def test_decision_reconstructable_independent_of_later_model_versions(db_session):
    """A decision made under model_version 'v1' must still report 'v1' in its
    audit record after 'v2' becomes the active model — reconstruction must
    never depend on what's currently deployed."""
    old_pipeline = _pipeline_with_model_version("1.0.0")
    old_decision = await old_pipeline.run(db_session, ResumeInput.model_validate(strong_resume("R-OLD")))
    assert old_decision.model_version == "1.0.0"

    # Simulate a retrain / redeploy: a NEW pipeline instance with a newer model
    # version now handles new decisions.
    new_pipeline = _pipeline_with_model_version("2.0.0")
    new_decision = await new_pipeline.run(db_session, ResumeInput.model_validate(strong_resume("R-NEW")))
    assert new_decision.model_version == "2.0.0"

    # The OLD decision's audit record must still show its OWN model_version,
    # not the currently-active one.
    reconstruction = await AuditService(DecisionLogger()).reconstruct(db_session, old_decision.decision_id)
    assert reconstruction.decision.model_version == "1.0.0"


@pytest.mark.asyncio
async def test_input_features_stored_as_value_snapshot(pipeline, db_session):
    """input_features on the decision record must be the actual extracted
    values, not a reference that could change or disappear later."""
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    assert isinstance(decision.input_features, dict)
    assert decision.input_features  # non-empty — real values, not a pointer/id
    assert all(isinstance(v, (int, float)) for v in decision.input_features.values())


@pytest.mark.asyncio
async def test_decision_and_pipeline_authorising_parameters_are_logged(pipeline, db_session, settings):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    assert decision.pipeline_version == settings.pipeline_version
    assert decision.confidence_threshold_high == settings.confidence_threshold_high
    assert decision.confidence_threshold_low == settings.confidence_threshold_low
    assert decision.confidence_zone in ("HIGH", "MODERATE", "LOW")


@pytest.mark.asyncio
async def test_decisions_table_is_append_only_at_the_database_level(pipeline, db_session):
    """The structural guarantee ADR-001 requires: UPDATE/DELETE must fail at
    the database layer, not merely be avoided by convention in application code."""
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    decision_id = decision.decision_id  # captured before rollback expires the ORM object

    with pytest.raises(IntegrityError):
        await db_session.execute(
            text("UPDATE decisions SET decision_output = 'REJECT' WHERE decision_id = :id"),
            {"id": decision_id},
        )
        await db_session.commit()
    await db_session.rollback()

    with pytest.raises(IntegrityError):
        await db_session.execute(
            text("DELETE FROM decisions WHERE decision_id = :id"), {"id": decision_id}
        )
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_full_audit_reconstruction_available_for_every_decision(pipeline, db_session):
    audit_service = AuditService(DecisionLogger())
    for resume in (strong_resume("R1"), strong_resume("R2")):
        decision = await pipeline.run(db_session, ResumeInput.model_validate(resume))
        reconstruction = await audit_service.reconstruct(db_session, decision.decision_id)
        assert reconstruction.decision.decision_id == decision.decision_id
        assert reconstruction.explanation is not None
        assert reconstruction.reconstructed_at <= dt.datetime.now(dt.UTC)
