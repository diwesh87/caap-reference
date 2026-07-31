"""Pydantic models mirroring caap-spec/spec/explanation-schema.json."""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field

from caap.core.constants import ContributionDirection


class FeatureContribution(BaseModel):
    feature_name: str
    contribution_weight: float = Field(ge=0.0, le=1.0)
    direction: ContributionDirection


class ExplanationRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    explanation_id: str
    decision_id: str
    generated_at: dt.datetime
    top_features: list[FeatureContribution]
    decision_reason: str
    structured_explanation: dict
    regulatory_summary: str
