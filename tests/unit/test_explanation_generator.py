from __future__ import annotations

import datetime as dt

import pytest

from caap.core.constants import ConfidenceZone, ContributionDirection, DecisionOutput
from caap.services.decision_engine import EngineOutput, FeatureContributionTrace
from caap.services.explanation_generator import ExplanationGenerator

generator = ExplanationGenerator()

_NOW = dt.datetime.now(dt.UTC)


def _engine_output(label: DecisionOutput) -> EngineOutput:
    return EngineOutput(
        label=label,
        raw_confidence=0.9,
        feature_trace=[
            FeatureContributionTrace("years_experience_score", 0.6, ContributionDirection.POSITIVE),
            FeatureContributionTrace("education_score", 0.4, ContributionDirection.NEGATIVE),
        ],
    )


def test_generated_at_is_caller_supplied_decision_timestamp_not_wall_clock():
    explanation = generator.generate(
        decision_id="d1",
        input_features={"years_experience_score": 1.0},
        engine_output=_engine_output(DecisionOutput.HIRE),
        decision_output=DecisionOutput.HIRE,
        confidence_score=0.9,
        zone=ConfidenceZone.HIGH,
        threshold_high=0.85,
        threshold_low=0.65,
        model_id="rule-based-v1",
        model_version="1.0.0",
        generated_at=_NOW,
    )
    assert explanation.generated_at == _NOW


def test_hire_reason_is_plain_english_and_mentions_positive_features():
    explanation = generator.generate(
        decision_id="d1",
        input_features={},
        engine_output=_engine_output(DecisionOutput.HIRE),
        decision_output=DecisionOutput.HIRE,
        confidence_score=0.9,
        zone=ConfidenceZone.HIGH,
        threshold_high=0.85,
        threshold_low=0.65,
        model_id="rule-based-v1",
        model_version="1.0.0",
        generated_at=_NOW,
    )
    assert "moved forward" in explanation.decision_reason
    assert "years of professional experience" in explanation.decision_reason


def test_reject_reason_does_not_claim_forward_movement():
    explanation = generator.generate(
        decision_id="d1",
        input_features={},
        engine_output=_engine_output(DecisionOutput.REJECT),
        decision_output=DecisionOutput.REJECT,
        confidence_score=0.9,
        zone=ConfidenceZone.HIGH,
        threshold_high=0.85,
        threshold_low=0.65,
        model_id="rule-based-v1",
        model_version="1.0.0",
        generated_at=_NOW,
    )
    assert "not moved forward" in explanation.decision_reason


def test_human_review_reason_never_mentions_hire_or_reject_verdict_language():
    explanation = generator.generate(
        decision_id="d1",
        input_features={},
        engine_output=_engine_output(DecisionOutput.REJECT),  # raw engine label, pre-escalation
        decision_output=DecisionOutput.HUMAN_REVIEW,
        confidence_score=0.4,
        zone=ConfidenceZone.LOW,
        threshold_high=0.85,
        threshold_low=0.65,
        model_id="rule-based-v1",
        model_version="1.0.0",
        generated_at=_NOW,
    )
    assert "safeguard" in explanation.decision_reason
    assert "not a rejection" in explanation.decision_reason


def test_regulatory_summary_states_autonomy_status_for_escalated_decisions():
    explanation = generator.generate(
        decision_id="d1",
        input_features={},
        engine_output=_engine_output(DecisionOutput.HIRE),
        decision_output=DecisionOutput.HUMAN_REVIEW,
        confidence_score=0.4,
        zone=ConfidenceZone.LOW,
        threshold_high=0.85,
        threshold_low=0.65,
        model_id="rule-based-v1",
        model_version="1.0.0",
        generated_at=_NOW,
    )
    assert "NOT made autonomously" in explanation.regulatory_summary
    assert "Acc.4" in explanation.regulatory_summary


@pytest.mark.parametrize("label", [DecisionOutput.HIRE, DecisionOutput.REJECT])
def test_reason_falls_back_gracefully_when_all_contributions_are_neutral(label):
    neutral_output = EngineOutput(
        label=label,
        raw_confidence=0.0,
        feature_trace=[
            FeatureContributionTrace("years_experience_score", 0.0, ContributionDirection.NEUTRAL),
        ],
    )
    explanation = generator.generate(
        decision_id="d1",
        input_features={},
        engine_output=neutral_output,
        decision_output=label,
        confidence_score=0.5,
        zone=ConfidenceZone.MODERATE,
        threshold_high=0.85,
        threshold_low=0.65,
        model_id="rule-based-v1",
        model_version="1.0.0",
        generated_at=_NOW,
    )
    # No driving features to name — still a complete, grammatical sentence.
    assert explanation.decision_reason in (
        "Your application was moved forward.",
        "Your application was not moved forward at this time.",
    )


def test_top_features_and_structured_explanation_contain_full_trace():
    explanation = generator.generate(
        decision_id="d1",
        input_features={"years_experience_score": 1.0, "education_score": 0.0},
        engine_output=_engine_output(DecisionOutput.HIRE),
        decision_output=DecisionOutput.HIRE,
        confidence_score=0.9,
        zone=ConfidenceZone.HIGH,
        threshold_high=0.85,
        threshold_low=0.65,
        model_id="rule-based-v1",
        model_version="1.0.0",
        generated_at=_NOW,
    )
    assert len(explanation.top_features) == 2
    assert explanation.structured_explanation["input_features"] == {
        "years_experience_score": 1.0,
        "education_score": 0.0,
    }
    assert explanation.structured_explanation["confidence_zone"] == "HIGH"
