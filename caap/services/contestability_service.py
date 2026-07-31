"""Contestability Service — Acc.3, Module 6.

Implements the appeal state machine (OPEN -> RESOLVED) with an SLA clock
that starts at acknowledgement and is checked against `expected_response_by`.
Every appeal links back to a decision that must already exist in the
append-only log (Acc.1), so resolution can reference the original evidence.
"""

from __future__ import annotations

import datetime as dt
import statistics
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from caap.core.config import Settings
from caap.core.constants import AppealStatus
from caap.core.exceptions import AppealAlreadyResolvedError, ResourceNotFoundError
from caap.models.appeal import Appeal
from caap.schemas.appeal import AppealCreateRequest, AppealMetrics, AppealResolveRequest
from caap.services.decision_logger import DecisionLogger


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


class ContestabilityService:
    def __init__(self, settings: Settings, decision_logger: DecisionLogger) -> None:
        self.settings = settings
        self.decision_logger = decision_logger

    async def create_appeal(self, session: AsyncSession, request: AppealCreateRequest) -> Appeal:
        # Confirms the decision exists in the append-only log — raises
        # ResourceNotFoundError otherwise, so an appeal can never be filed
        # against a decision the audit trail doesn't recognize.
        await self.decision_logger.get_decision(session, request.decision_id)

        now = _utcnow()
        appeal = Appeal(
            appeal_id=str(uuid.uuid4()),
            decision_id=request.decision_id,
            appellant_reason=request.appellant_reason,
            contact_reference=request.contact_reference,
            status=AppealStatus.OPEN.value,
            acknowledgement_timestamp=now,
            expected_response_by=now + dt.timedelta(hours=self.settings.appeal_sla_hours),
        )
        session.add(appeal)
        await session.commit()
        await session.refresh(appeal)

        await self.decision_logger.record_event(
            session, decision_id=request.decision_id, event="appeal_filed", timestamp=now
        )
        return appeal

    async def get_appeal(self, session: AsyncSession, appeal_id: str) -> Appeal:
        result = await session.execute(select(Appeal).where(Appeal.appeal_id == appeal_id))
        appeal = result.scalar_one_or_none()
        if appeal is None:
            raise ResourceNotFoundError(f"No appeal found with appeal_id={appeal_id!r}")
        return appeal

    async def resolve_appeal(
        self, session: AsyncSession, appeal_id: str, request: AppealResolveRequest
    ) -> Appeal:
        appeal = await self.get_appeal(session, appeal_id)
        if appeal.status == AppealStatus.RESOLVED.value:
            raise AppealAlreadyResolvedError(f"Appeal {appeal_id!r} is already resolved")

        now = _utcnow()
        appeal.reviewer_id = request.reviewer_id
        appeal.resolution_decision = request.resolution_decision.value
        appeal.resolution_reason = request.resolution_reason
        appeal.resolution_timestamp = now
        appeal.response_time_hours = (
            now - appeal.acknowledgement_timestamp
        ).total_seconds() / 3600.0
        appeal.status = AppealStatus.RESOLVED.value

        await session.commit()
        await session.refresh(appeal)

        await self.decision_logger.record_event(
            session,
            decision_id=appeal.decision_id,
            event=f"appeal_resolved:{request.resolution_decision.value}",
            timestamp=now,
        )
        await self.decision_logger.record_human_review(
            session,
            decision_id=appeal.decision_id,
            reviewer_id=request.reviewer_id,
            review_timestamp=now,
            review_notes=request.resolution_reason,
        )
        return appeal

    async def get_metrics(self, session: AsyncSession) -> AppealMetrics:
        result = await session.execute(select(Appeal))
        appeals = list(result.scalars().all())

        open_appeals = sum(1 for a in appeals if a.status == AppealStatus.OPEN.value)
        resolved = [a for a in appeals if a.status == AppealStatus.RESOLVED.value]
        avg_response = (
            statistics.mean(a.response_time_hours for a in resolved) if resolved else 0.0
        )
        resolution_rate = len(resolved) / len(appeals) if appeals else 0.0

        return AppealMetrics(
            open_appeals=open_appeals,
            average_response_time_hours=avg_response,
            resolution_rate=resolution_rate,
        )
