"""Pydantic models mirroring caap-spec/spec/appeal-schema.json."""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field

from caap.core.constants import AppealStatus, ResolutionDecision


class AppealCreateRequest(BaseModel):
    decision_id: str
    appellant_reason: str = Field(min_length=1)
    contact_reference: str = Field(min_length=1)


class AppealResolveRequest(BaseModel):
    reviewer_id: str
    resolution_decision: ResolutionDecision
    resolution_reason: str = Field(min_length=1)


class AppealRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    appeal_id: str
    decision_id: str
    appellant_reason: str
    contact_reference: str
    status: AppealStatus
    acknowledgement_timestamp: dt.datetime
    expected_response_by: dt.datetime
    reviewer_id: str | None = None
    resolution_decision: ResolutionDecision | None = None
    resolution_reason: str | None = None
    resolution_timestamp: dt.datetime | None = None
    response_time_hours: float | None = None


class AppealMetrics(BaseModel):
    open_appeals: int = Field(ge=0)
    average_response_time_hours: float = Field(ge=0)
    resolution_rate: float = Field(ge=0, le=1)
