"""Acc.2 — Explainability.

'The basis for every decision is communicable in terms understandable to a
non-technical affected party and auditable by a regulator, generated at or
recoverable from decision time — NOT post-hoc from a proxy model.'
(caap-spec/spec/caap-framework.md)
"""

from __future__ import annotations

import pytest

from caap.schemas.decision import ResumeInput
from caap.services.decision_logger import DecisionLogger
from tests.conftest import borderline_resume, moderate_resume, strong_resume, unsuitable_resume

_RAW_FEATURE_KEYS = (
    "years_experience_score",
    "skill_breadth_score",
    "education_score",
    "certification_score",
    "portfolio_score",
    "seniority_score",
)


@pytest.mark.asyncio
async def test_explanation_generated_at_equals_decision_timestamp(pipeline, db_session):
    """This is what makes the explanation decision-time rather than post-hoc:
    generated_at is not merely close to the decision timestamp, it IS it."""
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    explanation = await DecisionLogger().get_explanation(db_session, decision.explanation_id)
    assert explanation.generated_at == decision.timestamp


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "resume",
    [strong_resume(), unsuitable_resume(), moderate_resume(), borderline_resume()],
)
async def test_decision_reason_avoids_raw_feature_jargon(pipeline, db_session, resume):
    """decision_reason must be legible to a non-technical affected party —
    it should never leak internal score-field names verbatim."""
    decision = await pipeline.run(db_session, ResumeInput.model_validate(resume))
    explanation = await DecisionLogger().get_explanation(db_session, decision.explanation_id)
    for raw_key in _RAW_FEATURE_KEYS:
        assert raw_key not in explanation.decision_reason


@pytest.mark.asyncio
async def test_regulatory_summary_present_and_references_confidence_zone(pipeline, db_session):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    explanation = await DecisionLogger().get_explanation(db_session, decision.explanation_id)
    assert explanation.regulatory_summary
    assert decision.confidence_zone in explanation.regulatory_summary


@pytest.mark.asyncio
async def test_escalated_decisions_still_have_a_decision_time_explanation(pipeline, db_session):
    """Acc.2 applies to HUMAN_REVIEW decisions too — being escalated is
    itself a decision with a basis that must be communicated."""
    decision = await pipeline.run(db_session, ResumeInput.model_validate(borderline_resume()))
    assert decision.decision_output == "HUMAN_REVIEW"
    explanation = await DecisionLogger().get_explanation(db_session, decision.explanation_id)
    assert explanation.generated_at == decision.timestamp
    assert explanation.decision_reason
    assert "NOT made autonomously" in explanation.regulatory_summary


@pytest.mark.asyncio
async def test_structured_explanation_carries_full_contributing_factors(pipeline, db_session):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(strong_resume()))
    explanation = await DecisionLogger().get_explanation(db_session, decision.explanation_id)
    assert set(_RAW_FEATURE_KEYS) <= explanation.structured_explanation["input_features"].keys()
    assert len(explanation.structured_explanation["feature_contributions"]) == len(_RAW_FEATURE_KEYS)
