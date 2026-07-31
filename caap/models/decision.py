"""The Decision record — the append-only core of Acc.1 (Traceability).

See caap-spec/spec/decision-log-schema.json for the canonical schema this
table implements, and caap-spec/adrs/ADR-001-immutable-audit-log.md for why
it is append-only at the database level (enforced in
caap.database.session.install_immutability_guards, not just by convention
here).
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import JSON, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from caap.database.base import Base
from caap.database.types import UTCDateTime


class Decision(Base):
    """One row per decision. Never updated, never deleted.

    A correction to a prior decision is a new row whose `supersedes_decision_id`
    points at the original — the original row is left untouched, which is what
    lets Acc.1 reconstruction be trusted independently of later corrections.
    """

    __tablename__ = "decisions"

    decision_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    timestamp: Mapped[dt.datetime] = mapped_column(UTCDateTime(), nullable=False)

    # Value snapshot, not a pointer to a mutable record (Acc.1).
    input_features: Mapped[dict] = mapped_column(JSON, nullable=False)

    model_id: Mapped[str] = mapped_column(String(128), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    pipeline_version: Mapped[str] = mapped_column(String(64), nullable=False)

    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_threshold_high: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_threshold_moderate: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_threshold_low: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_zone: Mapped[str] = mapped_column(String(16), nullable=False)

    decision_output: Mapped[str] = mapped_column(String(24), nullable=False)

    # Explanation is written before the decision in the same pipeline call
    # (ADR-002), so this FK always resolves — never populated after the fact.
    explanation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("explanations.explanation_id"), nullable=False
    )

    reviewer_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    supersedes_decision_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    created_at: Mapped[dt.datetime] = mapped_column(UTCDateTime(), nullable=False)
