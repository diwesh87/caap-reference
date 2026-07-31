"""Supporting records for full audit reconstruction (Acc.1, GET /audit/{id}).

These compose with Decision, Explanation, and Appeal to produce the
audit-schema.json response — see caap.services.audit_service.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from caap.database.base import Base
from caap.database.types import UTCDateTime


class HumanReview(Base):
    """Record of a human reviewing a decision (post-escalation or post-appeal)."""

    __tablename__ = "human_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    decision_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("decisions.decision_id"), nullable=False, index=True
    )
    reviewer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    review_timestamp: Mapped[dt.datetime] = mapped_column(UTCDateTime(), nullable=False)
    review_notes: Mapped[str] = mapped_column(Text, nullable=False)


class DecisionEvent(Base):
    """One entry in a decision's timestamp chain, from input receipt to final response.

    This is what lets GET /audit/{decision_id} return an ordered event trail
    for an auditor to read top to bottom, rather than just the terminal state.
    """

    __tablename__ = "decision_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    decision_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    event: Mapped[str] = mapped_column(String(128), nullable=False)
    timestamp: Mapped[dt.datetime] = mapped_column(UTCDateTime(), nullable=False)
