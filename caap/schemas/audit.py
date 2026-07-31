"""Pydantic models mirroring caap-spec/spec/audit-schema.json."""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel

from caap.schemas.appeal import AppealRecord
from caap.schemas.decision import DecisionRecord
from caap.schemas.explanation import ExplanationRecord


class HumanReviewRecord(BaseModel):
    reviewer_id: str
    review_timestamp: dt.datetime
    review_notes: str


class TimestampEvent(BaseModel):
    event: str
    timestamp: dt.datetime


class AuditReconstruction(BaseModel):
    """The full response body of GET /audit/{decision_id} (Acc.1)."""

    decision: DecisionRecord
    explanation: ExplanationRecord
    appeals: list[AppealRecord]
    human_review: HumanReviewRecord | None = None
    timestamp_chain: list[TimestampEvent]
    reconstructed_at: dt.datetime
