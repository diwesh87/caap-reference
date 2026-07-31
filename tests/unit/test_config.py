from __future__ import annotations

import pytest

from caap.core.config import Settings
from tests.conftest import make_test_settings


def test_default_settings_construct_cleanly():
    settings = make_test_settings()
    assert settings.confidence_threshold_low < settings.confidence_threshold_high


def test_probability_thresholds_out_of_range_rejected():
    with pytest.raises(ValueError):
        make_test_settings(CAAP_CONFIDENCE_THRESHOLD_HIGH=1.5)
    with pytest.raises(ValueError):
        make_test_settings(CAAP_CONFIDENCE_THRESHOLD_LOW=-0.1)


def test_low_threshold_must_be_strictly_less_than_high():
    with pytest.raises(ValueError):
        Settings(
            CAAP_CONFIDENCE_THRESHOLD_HIGH=0.5,
            CAAP_CONFIDENCE_THRESHOLD_LOW=0.5,
        )
    with pytest.raises(ValueError):
        Settings(
            CAAP_CONFIDENCE_THRESHOLD_HIGH=0.4,
            CAAP_CONFIDENCE_THRESHOLD_LOW=0.6,
        )


def test_cors_origin_list_splits_and_strips():
    settings = make_test_settings(CAAP_CORS_ORIGINS="http://a.test, http://b.test")
    assert settings.cors_origin_list == ["http://a.test", "http://b.test"]
