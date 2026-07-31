"""Decision Logger — Acc.1 (Traceability).

The single write path into the append-only decision log. No other module
writes to the `decisions` or `explanations` tables directly — that
concentration is what makes it possible to reason about "is every decision
logged with a decision-time explanation?" in one place instead of auditing
every caller.

Immutability itself is enforced at the database layer (see
caap.database.session.install_immutability_guards, ADR-001) — this class
enforces write *ordering* (explanation before/atomically-with decision) and
provides the read paths the audit and metrics services build on.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from caap.core.exceptions import ResourceNotFoundError
from caap.models.audit import DecisionEvent, HumanReview
from caap.models.decision import Decision
from caap.models.explanation import Explanation


class DecisionLogger:
    """Append-only writer and point-lookup reader for decisions and explanations."""

    async def log_decision(
        self,
        session: AsyncSession,
        *,
        decision: Decision,
        explanation: Explanation,
    ) -> Decision:
        """Persist a decision and its explanation atomically.

        `decision.explanation_id` must already equal `explanation.explanation_id`
        — both are added to the same unit of work and committed together, so a
        decision is never visible in the log without its Acc.2 explanation.
        """
        if decision.explanation_id != explanation.explanation_id:
            raise ValueError(
                "decision.explanation_id must match explanation.explanation_id — "
                "a decision must reference the explanation generated for it, "
                "not an arbitrary one (Acc.2)."
            )
        session.add(explanation)
        session.add(decision)
        await session.commit()
        await session.refresh(decision)
        return decision

    async def record_event(
        self, session: AsyncSession, *, decision_id: str, event: str, timestamp: dt.datetime
    ) -> None:
        """Append one entry to a decision's timestamp chain (used by GET /audit/{id})."""
        session.add(DecisionEvent(decision_id=decision_id, event=event, timestamp=timestamp))
        await session.commit()

    async def record_human_review(
        self,
        session: AsyncSession,
        *,
        decision_id: str,
        reviewer_id: str,
        review_timestamp: dt.datetime,
        review_notes: str,
    ) -> None:
        session.add(
            HumanReview(
                decision_id=decision_id,
                reviewer_id=reviewer_id,
                review_timestamp=review_timestamp,
                review_notes=review_notes,
            )
        )
        await session.commit()

    async def get_decision(self, session: AsyncSession, decision_id: str) -> Decision:
        result = await session.execute(select(Decision).where(Decision.decision_id == decision_id))
        decision = result.scalar_one_or_none()
        if decision is None:
            raise ResourceNotFoundError(f"No decision found with decision_id={decision_id!r}")
        return decision

    async def get_explanation(self, session: AsyncSession, explanation_id: str) -> Explanation:
        result = await session.execute(
            select(Explanation).where(Explanation.explanation_id == explanation_id)
        )
        explanation = result.scalar_one_or_none()
        if explanation is None:
            raise ResourceNotFoundError(
                f"No explanation found with explanation_id={explanation_id!r}"
            )
        return explanation

    async def list_decisions(
        self, session: AsyncSession, *, limit: int = 100, offset: int = 0
    ) -> list[Decision]:
        result = await session.execute(
            select(Decision).order_by(Decision.timestamp.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all())

    async def get_events(self, session: AsyncSession, decision_id: str) -> list[DecisionEvent]:
        result = await session.execute(
            select(DecisionEvent)
            .where(DecisionEvent.decision_id == decision_id)
            .order_by(DecisionEvent.timestamp.asc())
        )
        return list(result.scalars().all())

    async def get_human_review(
        self, session: AsyncSession, decision_id: str
    ) -> HumanReview | None:
        result = await session.execute(
            select(HumanReview)
            .where(HumanReview.decision_id == decision_id)
            .order_by(HumanReview.review_timestamp.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
