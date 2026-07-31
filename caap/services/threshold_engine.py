"""Threshold Engine — the Acc.4 gate (ADR-003).

Classifies a calibrated confidence score into HIGH / MODERATE / LOW using the
thresholds configured at call time, and is the single place that decides
whether a decision is permitted to be autonomous. The pipeline must route
LOW-zone decisions to the Human Escalation Service and MUST NOT construct a
HIRE/REJECT decision_output for them — see caap.pipeline.decision_pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass

from caap.core.constants import ConfidenceZone


@dataclass(frozen=True)
class ThresholdContext:
    """The threshold values in effect for a classification, logged verbatim onto
    the decision record so historical decisions remain interpretable even after
    the configured thresholds later change."""

    zone: ConfidenceZone
    threshold_high: float
    threshold_moderate: float
    threshold_low: float


class ThresholdEngine:
    def classify(
        self, confidence_score: float, *, threshold_high: float, threshold_low: float
    ) -> ThresholdContext:
        if confidence_score > threshold_high:
            zone = ConfidenceZone.HIGH
        elif confidence_score >= threshold_low:
            zone = ConfidenceZone.MODERATE
        else:
            zone = ConfidenceZone.LOW

        return ThresholdContext(
            zone=zone,
            threshold_high=threshold_high,
            # MODERATE floor and LOW floor are the same configured value by
            # definition (caap-spec/spec/decision-log-schema.json) — stored
            # under both names so the decision record is self-describing.
            threshold_moderate=threshold_low,
            threshold_low=threshold_low,
        )
