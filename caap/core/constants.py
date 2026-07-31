"""Fixed vocabulary shared across the pipeline.

These are enums of terms defined by the CAAP spec (caap-spec/spec/caap-framework.md)
and are not configuration — unlike thresholds, they don't vary by deployment.
"""

from __future__ import annotations

from enum import StrEnum


class ConfidenceZone(StrEnum):
    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"


class DecisionOutput(StrEnum):
    HIRE = "HIRE"
    REJECT = "REJECT"
    HUMAN_REVIEW = "HUMAN_REVIEW"


class ContributionDirection(StrEnum):
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"
    NEUTRAL = "NEUTRAL"


class AppealStatus(StrEnum):
    OPEN = "OPEN"
    RESOLVED = "RESOLVED"


class ResolutionDecision(StrEnum):
    UPHELD = "UPHELD"
    OVERTURNED = "OVERTURNED"
    PARTIALLY_UPHELD = "PARTIALLY_UPHELD"


# Reason codes for mandatory escalation (Acc.4). Kept as constants rather than
# free text so escalation reasons are queryable/aggregable in the audit log.
ESCALATION_REASON_BELOW_FLOOR = "confidence_below_floor"
