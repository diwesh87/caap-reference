"""The Explanation record — Acc.2 (Explainability).

Generated in the same pipeline call as the decision it explains (ADR-002),
never post-hoc. See caap-spec/spec/explanation-schema.json.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from caap.database.base import Base
from caap.database.types import UTCDateTime


class Explanation(Base):
    __tablename__ = "explanations"

    explanation_id: Mapped[str] = mapped_column(String(36), primary_key=True)

    # Logical link to decisions.decision_id. Not a DB-enforced FK: the
    # explanation is written *before* the decision row exists (the decision
    # references this explanation, not the other way around) — see
    # caap.services.decision_logger for write ordering.
    decision_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)

    generated_at: Mapped[dt.datetime] = mapped_column(UTCDateTime(), nullable=False)

    top_features: Mapped[list] = mapped_column(JSON, nullable=False)
    decision_reason: Mapped[str] = mapped_column(Text, nullable=False)
    structured_explanation: Mapped[dict] = mapped_column(JSON, nullable=False)
    regulatory_summary: Mapped[str] = mapped_column(Text, nullable=False)
