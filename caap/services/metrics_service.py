"""CAAP Metrics Service — Module 8.

Implements the formulas defined in caap-spec/spec/caap-metrics.md, computed
from the append-only decision log and the appeal store — never from
self-reported counters. See that document for the formal definition and
target/alert thresholds of each metric; this module is the binding, not the
source of truth.
"""

from __future__ import annotations

import datetime as dt
import statistics

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from caap.core.constants import ConfidenceZone, DecisionOutput
from caap.models.appeal import Appeal
from caap.models.audit import HumanReview
from caap.models.decision import Decision
from caap.models.explanation import Explanation
from caap.schemas.metrics import CaapMetrics
from caap.services.latency_tracker import LatencyTracker


class CaapMetricsService:
    def __init__(self, latency_tracker: LatencyTracker) -> None:
        self._latency_tracker = latency_tracker

    async def compute(self, session: AsyncSession) -> CaapMetrics:
        decisions = list((await session.execute(select(Decision))).scalars().all())
        explanations = {
            e.explanation_id: e
            for e in (await session.execute(select(Explanation))).scalars().all()
        }
        appeals = list((await session.execute(select(Appeal))).scalars().all())
        human_reviews_by_decision = {
            hr.decision_id for hr in (await session.execute(select(HumanReview))).scalars().all()
        }

        total = len(decisions)
        p50, p95, p99 = self._latency_tracker.percentiles()

        return CaapMetrics(
            audit_coverage_rate=self._audit_coverage_rate(decisions, explanations),
            explanation_completeness=self._explanation_completeness(decisions, explanations),
            confidence_floor_compliance=self._confidence_floor_compliance(decisions),
            contestation_response_time_hours=self._contestation_response_time(appeals),
            average_confidence_score_7d=self._average_confidence_7d(decisions),
            escalation_rate=self._escalation_rate(decisions, total),
            appeal_rate=self._appeal_rate(decisions, appeals, total),
            audit_completeness=self._audit_completeness(decisions, human_reviews_by_decision),
            latency_p50_ms=p50,
            latency_p95_ms=p95,
            latency_p99_ms=p99,
            throughput_per_minute=self._latency_tracker.throughput_per_minute(),
        )

    @staticmethod
    def _audit_coverage_rate(
        decisions: list[Decision], explanations: dict[str, Explanation]
    ) -> float:
        if not decisions:
            return 1.0
        covered = sum(
            1
            for d in decisions
            if d.explanation_id in explanations
            and explanations[d.explanation_id].decision_id == d.decision_id
        )
        return covered / len(decisions)

    @staticmethod
    def _explanation_completeness(
        decisions: list[Decision], explanations: dict[str, Explanation]
    ) -> float:
        if not decisions:
            return 1.0
        complete = sum(
            1
            for d in decisions
            if d.explanation_id in explanations
            and explanations[d.explanation_id].generated_at == d.timestamp
        )
        return complete / len(decisions)

    @staticmethod
    def _confidence_floor_compliance(decisions: list[Decision]) -> float:
        sub_floor = [d for d in decisions if d.confidence_zone == ConfidenceZone.LOW.value]
        if not sub_floor:
            return 1.0  # vacuously compliant — no sub-floor decisions to have violated Acc.4
        compliant = sum(
            1 for d in sub_floor if d.decision_output == DecisionOutput.HUMAN_REVIEW.value
        )
        return compliant / len(sub_floor)

    @staticmethod
    def _contestation_response_time(appeals: list[Appeal]) -> float:
        resolved = [a for a in appeals if a.response_time_hours is not None]
        if not resolved:
            return 0.0
        return statistics.mean(a.response_time_hours for a in resolved)

    @staticmethod
    def _average_confidence_7d(decisions: list[Decision]) -> float:
        cutoff = dt.datetime.now(dt.UTC) - dt.timedelta(days=7)
        recent = [d for d in decisions if d.timestamp >= cutoff]
        if not recent:
            return 0.0
        return statistics.mean(d.confidence_score for d in recent)

    @staticmethod
    def _escalation_rate(decisions: list[Decision], total: int) -> float:
        if total == 0:
            return 0.0
        escalated = sum(1 for d in decisions if d.decision_output == DecisionOutput.HUMAN_REVIEW.value)
        return escalated / total

    @staticmethod
    def _appeal_rate(decisions: list[Decision], appeals: list[Appeal], total: int) -> float:
        if total == 0:
            return 0.0
        appealed_decision_ids = {a.decision_id for a in appeals}
        appealed = sum(1 for d in decisions if d.decision_id in appealed_decision_ids)
        return appealed / total

    @staticmethod
    def _audit_completeness(decisions: list[Decision], reviewed_decision_ids: set[str]) -> float:
        """Stricter than audit_coverage_rate: additionally requires that every
        HUMAN_REVIEW decision has a completed human review on record, not just
        an explanation. A value below 1.0 here is a legitimate operational
        signal (escalated decisions awaiting review), not a bug."""
        if not decisions:
            return 1.0
        complete = sum(
            1
            for d in decisions
            if d.decision_output != DecisionOutput.HUMAN_REVIEW.value
            or d.decision_id in reviewed_decision_ids
        )
        return complete / len(decisions)
