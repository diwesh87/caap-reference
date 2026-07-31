"""Human Escalation Service — Acc.4 (Uncertainty Honesty), Module 3.

The only source of `HUMAN_REVIEW` decisions caused by a sub-floor confidence
score. Never emits HIRE or REJECT, by construction: `escalate()` has no
return path that produces anything other than `DecisionOutput.HUMAN_REVIEW`.

The primary Acc.4 enforcement is architectural (caap.pipeline.decision_pipeline
never calls into the Decision Engine's label for LOW-zone confidence scores in
the first place — ADR-003). The guard in `escalate()` below is defense in
depth: if this service is ever invoked when the score does NOT warrant
escalation, that is itself a bug worth failing loudly on, not silently
tolerating.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from caap.core.constants import ESCALATION_REASON_BELOW_FLOOR, DecisionOutput
from caap.core.exceptions import UncertaintyHonestyViolationError


@dataclass(frozen=True)
class EscalationResult:
    decision_output: DecisionOutput
    reason: str
    escalated_at: dt.datetime


class EscalationService:
    def escalate(self, *, confidence_score: float, threshold_low: float) -> EscalationResult:
        if confidence_score >= threshold_low:
            raise UncertaintyHonestyViolationError(
                f"EscalationService.escalate() called with confidence_score="
                f"{confidence_score} >= threshold_low={threshold_low}. Escalation is only "
                "valid for sub-floor confidence — this indicates a pipeline routing bug, "
                "not a legitimate escalation (Acc.4, ADR-003)."
            )
        return EscalationResult(
            decision_output=DecisionOutput.HUMAN_REVIEW,
            reason=ESCALATION_REASON_BELOW_FLOOR,
            escalated_at=dt.datetime.now(dt.UTC),
        )
