from __future__ import annotations

import pytest

from caap.core.constants import ESCALATION_REASON_BELOW_FLOOR, DecisionOutput
from caap.core.exceptions import UncertaintyHonestyViolationError
from caap.services.escalation_service import EscalationService

service = EscalationService()


def test_escalate_below_floor_returns_human_review():
    result = service.escalate(confidence_score=0.4, threshold_low=0.65)
    assert result.decision_output == DecisionOutput.HUMAN_REVIEW
    assert result.reason == ESCALATION_REASON_BELOW_FLOOR


def test_escalate_at_floor_raises_defense_in_depth_guard():
    # confidence_score == threshold_low is NOT below the floor -> invalid call
    with pytest.raises(UncertaintyHonestyViolationError):
        service.escalate(confidence_score=0.65, threshold_low=0.65)


def test_escalate_above_floor_raises_defense_in_depth_guard():
    with pytest.raises(UncertaintyHonestyViolationError):
        service.escalate(confidence_score=0.99, threshold_low=0.65)


def test_escalation_result_never_contains_hire_or_reject():
    # Exhaustive over the only two DecisionOutput members escalate() could
    # theoretically be tricked into returning something other than HUMAN_REVIEW.
    result = service.escalate(confidence_score=0.0, threshold_low=0.01)
    assert result.decision_output not in (DecisionOutput.HIRE, DecisionOutput.REJECT)
