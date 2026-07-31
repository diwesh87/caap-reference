from __future__ import annotations

import pytest

from caap.core.constants import ContributionDirection, DecisionOutput
from caap.services.decision_engine import RuleBasedEngineV1

engine = RuleBasedEngineV1()

_ALL_HIGH = {
    "years_experience_score": 1.0,
    "skill_breadth_score": 1.0,
    "education_score": 1.0,
    "certification_score": 1.0,
    "portfolio_score": 1.0,
    "seniority_score": 1.0,
}
_ALL_LOW = {k: 0.0 for k in _ALL_HIGH}
_ALL_MID = {k: 0.5 for k in _ALL_HIGH}


def test_has_versioned_identity():
    assert engine.model_id == "rule-based-v1"
    assert engine.model_version == "1.0.0"


@pytest.mark.asyncio
async def test_max_features_produce_hire_with_max_confidence():
    output = await engine.decide(_ALL_HIGH)
    assert output.label == DecisionOutput.HIRE
    assert output.raw_confidence == pytest.approx(1.0)


@pytest.mark.asyncio
async def test_min_features_produce_reject_with_max_confidence():
    output = await engine.decide(_ALL_LOW)
    assert output.label == DecisionOutput.REJECT
    assert output.raw_confidence == pytest.approx(1.0)


@pytest.mark.asyncio
async def test_midpoint_features_produce_zero_confidence():
    output = await engine.decide(_ALL_MID)
    assert output.raw_confidence == pytest.approx(0.0, abs=1e-9)


@pytest.mark.asyncio
async def test_missing_feature_raises():
    incomplete = dict(_ALL_HIGH)
    del incomplete["portfolio_score"]
    with pytest.raises(ValueError, match="portfolio_score"):
        await engine.decide(incomplete)


@pytest.mark.asyncio
async def test_feature_trace_weights_sum_to_one_and_are_sorted_desc():
    features = {
        "years_experience_score": 0.9,
        "skill_breadth_score": 0.2,
        "education_score": 0.5,
        "certification_score": 0.5,
        "portfolio_score": 0.5,
        "seniority_score": 0.5,
    }
    output = await engine.decide(features)
    total = sum(t.contribution_weight for t in output.feature_trace)
    assert total == pytest.approx(1.0)
    magnitudes = [t.contribution_weight for t in output.feature_trace]
    assert magnitudes == sorted(magnitudes, reverse=True)


@pytest.mark.asyncio
async def test_feature_trace_direction_matches_sign_relative_to_midpoint():
    features = dict(_ALL_MID)
    features["years_experience_score"] = 1.0  # pushes toward HIRE
    features["education_score"] = 0.0  # pushes toward REJECT
    output = await engine.decide(features)
    by_name = {t.feature_name: t for t in output.feature_trace}
    assert by_name["years_experience_score"].direction == ContributionDirection.POSITIVE
    assert by_name["education_score"].direction == ContributionDirection.NEGATIVE


@pytest.mark.asyncio
async def test_boundary_weighted_sum_of_half_is_hire():
    # weighted_sum == 0.5 exactly hits the documented ">= 0.5 -> HIRE" boundary.
    output = await engine.decide(_ALL_MID)
    assert output.label == DecisionOutput.HIRE
