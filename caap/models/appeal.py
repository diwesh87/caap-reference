"""The Appeal record — Acc.3 (Contestability).

Unlike decisions/explanations, appeals ARE mutable: they start OPEN and
transition once to RESOLVED. See caap-spec/spec/appeal-schema.json.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from caap.database.base import Base
from caap.database.types import UTCDateTime


class Appeal(Base):
    __tablename__ = "appeals"

    appeal_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    decision_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("decisions.decision_id"), nullable=False, index=True
    )

    appellant_reason: Mapped[str] = mapped_column(Text, nullable=False)
    contact_reference: Mapped[str] = mapped_column(String(256), nullable=False)

    status: Mapped[str] = mapped_column(String(16), nullable=False, default="OPEN")

    acknowledgement_timestamp: Mapped[dt.datetime] = mapped_column(
        UTCDateTime(), nullable=False
    )
    expected_response_by: Mapped[dt.datetime] = mapped_column(
        UTCDateTime(), nullable=False
    )

    reviewer_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    resolution_decision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    resolution_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolution_timestamp: Mapped[dt.datetime | None] = mapped_column(
        UTCDateTime(), nullable=True
    )
    response_time_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
