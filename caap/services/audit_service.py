"""Audit Service — Acc.1 (Traceability), Module 7.

Composes the append-only decision/explanation records, any appeals, human
review, and the timestamp chain into the full reconstruction GET
/audit/{decision_id} returns. Must work for any decision regardless of how
many model versions have shipped since — nothing here depends on the
currently configured DecisionEngine, only on what was logged at the time.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from caap.models.appeal import Appeal
from caap.schemas.appeal import AppealRecord
from caap.schemas.audit import AuditReconstruction, HumanReviewRecord, TimestampEvent
from caap.schemas.decision import DecisionRecord
from caap.schemas.explanation import ExplanationRecord
from caap.services.decision_logger import DecisionLogger


class AuditService:
    def __init__(self, decision_logger: DecisionLogger) -> None:
        self._logger = decision_logger

    async def reconstruct(self, session: AsyncSession, decision_id: str) -> AuditReconstruction:
        decision = await self._logger.get_decision(session, decision_id)
        explanation = await self._logger.get_explanation(session, decision.explanation_id)
        events = await self._logger.get_events(session, decision_id)
        human_review = await self._logger.get_human_review(session, decision_id)

        appeals_result = await session.execute(
            select(Appeal)
            .where(Appeal.decision_id == decision_id)
            .order_by(Appeal.acknowledgement_timestamp.asc())
        )
        appeals = list(appeals_result.scalars().all())

        return AuditReconstruction(
            decision=DecisionRecord.model_validate(decision),
            explanation=ExplanationRecord.model_validate(explanation),
            appeals=[AppealRecord.model_validate(a) for a in appeals],
            human_review=(
                HumanReviewRecord(
                    reviewer_id=human_review.reviewer_id,
                    review_timestamp=human_review.review_timestamp,
                    review_notes=human_review.review_notes,
                )
                if human_review is not None
                else None
            ),
            timestamp_chain=[
                TimestampEvent(event=e.event, timestamp=e.timestamp) for e in events
            ],
            reconstructed_at=dt.datetime.now(dt.UTC),
        )
