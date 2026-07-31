from __future__ import annotations

import pytest

from caap.schemas.decision import ResumeInput
from caap.services.feature_extraction import FeatureExtractionService
from tests.conftest import borderline_resume, strong_resume, unsuitable_resume

fx = FeatureExtractionService()


def test_strong_resume_scores_near_max():
    features = fx.extract(ResumeInput.model_validate(strong_resume()))
    assert features["years_experience_score"] == pytest.approx(1.0)
    assert features["portfolio_score"] == 1.0
    assert features["education_score"] == 0.9  # master


def test_unsuitable_resume_scores_near_zero():
    features = fx.extract(ResumeInput.model_validate(unsuitable_resume()))
    assert features["years_experience_score"] == 0.0
    assert features["skill_breadth_score"] == 0.0
    assert features["education_score"] == 0.0
    assert features["portfolio_score"] == 0.0
    assert features["seniority_score"] == 0.0


def test_scores_are_clamped_to_unit_interval():
    resume = ResumeInput.model_validate(
        {**strong_resume(), "years_experience": 999, "skills": ["x"] * 50}
    )
    features = fx.extract(resume)
    assert features["years_experience_score"] == 1.0
    assert features["skill_breadth_score"] == 1.0


def test_unknown_education_level_defaults_to_midpoint():
    resume = ResumeInput.model_validate({**borderline_resume(), "education_level": "bootcamp"})
    features = fx.extract(resume)
    assert features["education_score"] == 0.4


def test_seniority_score_counts_senior_keyword_titles():
    resume = ResumeInput.model_validate(
        {**borderline_resume(), "prior_titles": ["Senior Engineer", "Analyst"]}
    )
    features = fx.extract(resume)
    assert features["seniority_score"] == pytest.approx(0.5)


def test_seniority_score_zero_with_no_titles():
    resume = ResumeInput.model_validate({**borderline_resume(), "prior_titles": []})
    features = fx.extract(resume)
    assert features["seniority_score"] == 0.0
