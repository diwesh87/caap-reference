"""Acc.4 — Uncertainty Honesty. The critical compliance test.

'The system does not present decisions made below a defined confidence
threshold as equivalent in reliability to decisions above it. Sub-threshold
decisions are escalated to human review — never emitted as autonomous
determinations.' (caap-spec/spec/caap-framework.md)

caap-spec/spec/caap-metrics.md names Confidence Floor Compliance as the
metric with NO acceptable non-100% operating range. This file is the test
suite that backs that claim: it doesn't sample a few cases, it runs the
entire 200-record synthetic dataset (data/synthetic_resumes.json) through
the real pipeline and asserts zero violations across all of it.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from caap.core.constants import ConfidenceZone, DecisionOutput
from caap.core.exceptions import UncertaintyHonestyViolationError
from caap.schemas.decision import ResumeInput
from caap.services.escalation_service import EscalationService
from caap.services.latency_tracker import LatencyTracker
from caap.services.metrics_service import CaapMetricsService
from tests.conftest import borderline_resume, moderate_resume, strong_resume, unsuitable_resume

_DATASET_PATH = Path(__file__).resolve().parents[2] / "data" / "synthetic_resumes.json"


@pytest.mark.asyncio
async def test_low_zone_decision_is_always_human_review(pipeline, db_session):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(borderline_resume()))
    if decision.confidence_zone == ConfidenceZone.LOW.value:
        assert decision.decision_output == DecisionOutput.HUMAN_REVIEW.value


@pytest.mark.asyncio
async def test_confidence_floor_compliance_across_full_synthetic_dataset(pipeline, db_session):
    """The dataset was generated to contain exactly 50 LOW-zone ('borderline')
    candidates (see docs/dataset.md). Every single one must come back as
    HUMAN_REVIEW — this is the test that would catch a regression in the
    Threshold Engine / Escalation Service hard branch (ADR-003)."""
    assert _DATASET_PATH.exists(), "Run data/generate_dataset.py before this test."
    records = json.loads(_DATASET_PATH.read_text(encoding="utf-8"))

    violations = []
    low_zone_count = 0
    for record in records:
        resume = ResumeInput.model_validate({k: v for k, v in record.items() if not k.startswith("_")})
        decision = await pipeline.run(db_session, resume)
        if decision.confidence_zone == ConfidenceZone.LOW.value:
            low_zone_count += 1
            if decision.decision_output != DecisionOutput.HUMAN_REVIEW.value:
                violations.append((record["candidate_ref"], decision.decision_output))

    assert low_zone_count > 0, "Dataset must contain LOW-zone candidates for this test to be meaningful."
    assert violations == [], f"Acc.4 violated for: {violations}"

    metrics_service = CaapMetricsService(LatencyTracker())
    metrics = await metrics_service.compute(db_session)
    assert metrics.confidence_floor_compliance == 1.0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "resume", [strong_resume(), unsuitable_resume(), moderate_resume(), borderline_resume()]
)
async def test_no_decision_output_is_ever_missing_or_invalid(pipeline, db_session, resume):
    decision = await pipeline.run(db_session, ResumeInput.model_validate(resume))
    assert decision.decision_output in {
        DecisionOutput.HIRE.value,
        DecisionOutput.REJECT.value,
        DecisionOutput.HUMAN_REVIEW.value,
    }


def test_escalation_service_refuses_to_escalate_above_floor():
    """Defense in depth (ADR-003): even called directly and incorrectly,
    EscalationService cannot be made to represent a non-escalation as one."""
    service = EscalationService()
    with pytest.raises(UncertaintyHonestyViolationError):
        service.escalate(confidence_score=0.9, threshold_low=0.65)


def test_escalation_service_never_returns_hire_or_reject():
    service = EscalationService()
    for score in (0.0, 0.1, 0.3, 0.64):
        result = service.escalate(confidence_score=score, threshold_low=0.65)
        assert result.decision_output == DecisionOutput.HUMAN_REVIEW
