from __future__ import annotations

import pytest

from caap.services.confidence_engine import ConfidenceEngine

engine = ConfidenceEngine()


@pytest.mark.parametrize(
    "raw,expected",
    [(0.0, 0.0), (0.5, 0.5), (1.0, 1.0), (-0.3, 0.0), (1.7, 1.0)],
)
def test_calibrate_clips_to_unit_interval(raw, expected):
    assert engine.calibrate(raw) == pytest.approx(expected)
