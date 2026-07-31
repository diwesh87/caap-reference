"""Confidence Engine — Module 2.

Produces the calibrated confidence score (0.0-1.0) that the Threshold Engine
gates on. Kept as a distinct stage from the Decision Engine deliberately:
`RuleBasedEngineV1.raw_confidence` is already probability-like, but an
LLM-backed engine's raw signal (e.g. token log-probabilities) generally is
not, and needs calibration (Platt scaling, isotonic regression, ...) before
it can be compared against a fixed threshold. That calibration step belongs
here, not duplicated into every Decision Engine implementation.
"""

from __future__ import annotations


class ConfidenceEngine:
    """Calibrates a raw engine confidence signal into a comparable 0-1 score.

    The reference implementation is the identity function (clipped to
    [0, 1]): RuleBasedEngineV1's raw_confidence is already well-calibrated by
    construction. Swap this out — without touching any other module — when
    the Decision Engine's raw signal is not itself a calibrated probability.
    """

    def calibrate(self, raw_confidence: float) -> float:
        return max(0.0, min(raw_confidence, 1.0))
