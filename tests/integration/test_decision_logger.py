from __future__ import annotations

import datetime as dt
import uuid

import pytest

from caap.core.exceptions import ResourceNotFoundError
from caap.models.decision import Decision
from caap.models.explanation import Explanation
from caap.services.decision_logger import DecisionLogger

logger = DecisionLogger()


def _pair(now: dt.datetime) -> tuple[Decision, Explanation]:
    exp_id, dec_id = str(uuid.uuid4()), str(uuid.uuid4())
    explanation = Explanation(
        explanation_id=exp_id,
        decision_id=dec_id,
        generated_at=now,
        top_features=[],
        decision_reason="x",
        structured_explanation={},
        regulatory_summary="x",
    )
    decision = Decision(
        decision_id=dec_id,
        timestamp=now,
        input_features={"a": 1},
        model_id="m",
        model_version="1",
        pipeline_version="1",
        confidence_score=0.9,
        confidence_threshold_high=0.85,
        confidence_threshold_moderate=0.65,
        confidence_threshold_low=0.65,
        confidence_zone="HIGH",
        decision_output="HIRE",
        explanation_id=exp_id,
        created_at=now,
    )
    return decision, explanation


@pytest.mark.asyncio
async def test_log_decision_round_trips(db_session):
    now = dt.datetime.now(dt.UTC)
    decision, explanation = _pair(now)
    logged = await logger.log_decision(db_session, decision=decision, explanation=explanation)
    assert logged.decision_id == decision.decision_id

    fetched = await logger.get_decision(db_session, decision.decision_id)
    assert fetched.decision_output == "HIRE"
    fetched_explanation = await logger.get_explanation(db_session, fetched.explanation_id)
    assert fetched_explanation.explanation_id == explanation.explanation_id


@pytest.mark.asyncio
async def test_mismatched_explanation_id_rejected_before_write(db_session):
    now = dt.datetime.now(dt.UTC)
    decision, explanation = _pair(now)
    decision.explanation_id = "not-the-real-one"
    with pytest.raises(ValueError):
        await logger.log_decision(db_session, decision=decision, explanation=explanation)


@pytest.mark.asyncio
async def test_get_decision_not_found_raises(db_session):
    with pytest.raises(ResourceNotFoundError):
        await logger.get_decision(db_session, "does-not-exist")


@pytest.mark.asyncio
async def test_get_explanation_not_found_raises(db_session):
    with pytest.raises(ResourceNotFoundError):
        await logger.get_explanation(db_session, "does-not-exist")


@pytest.mark.asyncio
async def test_record_and_list_events_ordered_by_time(db_session):
    now = dt.datetime.now(dt.UTC)
    decision, explanation = _pair(now)
    await logger.log_decision(db_session, decision=decision, explanation=explanation)

    await logger.record_event(
        db_session, decision_id=decision.decision_id, event="second", timestamp=now + dt.timedelta(seconds=2)
    )
    await logger.record_event(
        db_session, decision_id=decision.decision_id, event="first", timestamp=now + dt.timedelta(seconds=1)
    )

    events = await logger.get_events(db_session, decision.decision_id)
    assert [e.event for e in events] == ["first", "second"]


@pytest.mark.asyncio
async def test_human_review_absent_by_default_present_after_recording(db_session):
    now = dt.datetime.now(dt.UTC)
    decision, explanation = _pair(now)
    await logger.log_decision(db_session, decision=decision, explanation=explanation)

    assert await logger.get_human_review(db_session, decision.decision_id) is None

    await logger.record_human_review(
        db_session,
        decision_id=decision.decision_id,
        reviewer_id="reviewer-1",
        review_timestamp=now,
        review_notes="Looks right.",
    )
    review = await logger.get_human_review(db_session, decision.decision_id)
    assert review is not None
    assert review.reviewer_id == "reviewer-1"


@pytest.mark.asyncio
async def test_list_decisions_orders_newest_first(db_session):
    now = dt.datetime.now(dt.UTC)
    older_decision, older_explanation = _pair(now - dt.timedelta(hours=1))
    newer_decision, newer_explanation = _pair(now)
    await logger.log_decision(db_session, decision=older_decision, explanation=older_explanation)
    await logger.log_decision(db_session, decision=newer_decision, explanation=newer_explanation)

    decisions = await logger.list_decisions(db_session)
    assert decisions[0].decision_id == newer_decision.decision_id
    assert decisions[1].decision_id == older_decision.decision_id
