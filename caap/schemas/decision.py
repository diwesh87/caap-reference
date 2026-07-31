"""Pydantic models mirroring caap-spec/spec/decision-log-schema.json.

This module is a *binding* of the spec's schema into Python types, not the
source of truth — if these two ever drift, the JSON Schema in caap-spec wins.
"""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field

from caap.core.constants import ConfidenceZone, DecisionOutput


class ResumeInput(BaseModel):
    """Synthetic resume input to the decision pipeline. No real candidates."""

    model_config = ConfigDict(extra="allow")

    candidate_ref: str = Field(..., description="Opaque reference, never a real name.")
    years_experience: float = Field(..., ge=0)
    skills: list[str] = Field(default_factory=list)
    education_level: str
    certifications: list[str] = Field(default_factory=list)
    prior_titles: list[str] = Field(default_factory=list)
    notice_period_days: int | None = None
    portfolio_url_present: bool = False


class DecisionRecord(BaseModel):
    """Mirrors decision-log-schema.json exactly, field for field."""

    model_config = ConfigDict(from_attributes=True)

    decision_id: str
    timestamp: dt.datetime
    input_features: dict
    model_id: str
    model_version: str
    prompt_version: str | None = None
    pipeline_version: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    confidence_threshold_high: float = Field(ge=0.0, le=1.0)
    confidence_threshold_moderate: float = Field(ge=0.0, le=1.0)
    confidence_threshold_low: float = Field(ge=0.0, le=1.0)
    confidence_zone: ConfidenceZone
    decision_output: DecisionOutput
    explanation_id: str
    reviewer_id: str | None = None
    supersedes_decision_id: str | None = None
    created_at: dt.datetime
