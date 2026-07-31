from __future__ import annotations

import pytest

from caap.core.constants import ConfidenceZone, DecisionOutput
from caap.schemas.decision import ResumeInput
from tests.conftest import borderline_resume, moderate_resume, strong_resume, unsuitable_resume


@pytest.mark.asyncio
async def test_strong_resume_yields_autonomous_hire_high_confidence(pipeline, db_session):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    assert decision.decision_output == DecisionOutput.HIRE.value
    assert decision.confidence_zone == ConfidenceZone.HIGH.value
    assert decision.confidence_score > decision.confidence_threshold_high


@pytest.mark.asyncio
async def test_unsuitable_resume_yields_autonomous_reject_high_confidence(pipeline, db_session):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(unsuitable_resume()))
    assert decision.decision_output == DecisionOutput.REJECT.value
    assert decision.confidence_zone == ConfidenceZone.HIGH.value


@pytest.mark.asyncio
async def test_borderline_resume_always_escalates_never_autonomous(pipeline, db_session):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(borderline_resume()))
    assert decision.confidence_zone == ConfidenceZone.LOW.value
    assert decision.decision_output == DecisionOutput.HUMAN_REVIEW.value


@pytest.mark.asyncio
async def test_moderate_resume_is_autonomous_but_flagged(pipeline, db_session):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(moderate_resume()))
    assert decision.confidence_zone == ConfidenceZone.MODERATE.value
    assert decision.decision_output in (DecisionOutput.HIRE.value, DecisionOutput.REJECT.value)


@pytest.mark.asyncio
async def test_every_decision_has_matching_explanation(pipeline, db_session):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    from caap.services.decision_logger import DecisionLogger

    explanation = await DecisionLogger().get_explanation(db_session, decision.explanation_id)
    assert explanation.decision_id == decision.decision_id
    assert explanation.generated_at == decision.timestamp


@pytest.mark.asyncio
async def test_model_and_pipeline_identity_captured_on_every_decision(pipeline, db_session, settings):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    assert decision.model_id == "rule-based-v1"
    assert decision.model_version == "1.0.0"
    assert decision.pipeline_version == settings.pipeline_version


@pytest.mark.asyncio
async def test_thresholds_in_effect_are_logged_verbatim(pipeline, db_session, settings):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    assert decision.confidence_threshold_high == settings.confidence_threshold_high
    assert decision.confidence_threshold_low == settings.confidence_threshold_low


@pytest.mark.asyncio
async def test_timestamp_chain_recorded_for_every_decision(pipeline, db_session):
    from caap.services.decision_logger import DecisionLogger

    decision = await pipeline.run(db_session, ResumeInput.model_validate(borderline_resume()))
    events = await DecisionLogger().get_events(db_session, decision.decision_id)
    event_names = [e.event for e in events]
    assert "resume_received" in event_names
    assert any(e.startswith("escalated:") for e in event_names)
    assert "decision_logged" in event_names


@pytest.mark.asyncio
async def test_run_without_accountability_returns_label_but_does_not_persist(pipeline, db_session):
    output = await pipeline.run_without_accountability(ResumeInput.model_validate(strong_resume()))
    assert output == DecisionOutput.HIRE

    from caap.services.decision_logger import DecisionLogger

    decisions = await DecisionLogger().list_decisions(db_session)
    assert decisions == []
