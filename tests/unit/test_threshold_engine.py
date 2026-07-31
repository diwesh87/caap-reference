from __future__ import annotations

import pytest

from caap.core.constants import ConfidenceZone
from caap.services.threshold_engine import ThresholdEngine

engine = ThresholdEngine()


@pytest.mark.parametrize(
    "score,expected_zone",
    [
        (0.86, ConfidenceZone.HIGH),
        (1.0, ConfidenceZone.HIGH),
        (0.85, ConfidenceZone.MODERATE),  # boundary: not strictly > high -> MODERATE
        (0.65, ConfidenceZone.MODERATE),  # boundary: == low -> MODERATE, not LOW
        (0.75, ConfidenceZone.MODERATE),
        (0.649, ConfidenceZone.LOW),
        (0.0, ConfidenceZone.LOW),
    ],
)
def test_classify_zone_boundaries(score, expected_zone):
    ctx = engine.classify(score, threshold_high=0.85, threshold_low=0.65)
    assert ctx.zone == expected_zone


def test_thresholds_recorded_verbatim_on_context():
    ctx = engine.classify(0.5, threshold_high=0.9, threshold_low=0.7)
    assert ctx.threshold_high == 0.9
    assert ctx.threshold_low == 0.7
    # moderate floor is defined to equal the low floor (caap-spec decision-log-schema.json)
    assert ctx.threshold_moderate == ctx.threshold_low == 0.7
