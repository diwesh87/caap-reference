"""Verifies ADR-001 at the database layer: UPDATE/DELETE against the
append-only tables must fail, regardless of how they're attempted."""

from __future__ import annotations

import datetime as dt
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from caap.models.decision import Decision
from caap.models.explanation import Explanation


async def _insert_decision(session) -> str:
    now = dt.datetime.now(dt.UTC)
    exp_id, dec_id = str(uuid.uuid4()), str(uuid.uuid4())
    session.add(
        Explanation(
            explanation_id=exp_id,
            decision_id=dec_id,
            generated_at=now,
            top_features=[],
            decision_reason="x",
            structured_explanation={},
            regulatory_summary="x",
        )
    )
    session.add(
        Decision(
            decision_id=dec_id,
            timestamp=now,
            input_features={},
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
    )
    await session.commit()
    return dec_id


@pytest.mark.asyncio
async def test_update_on_decisions_is_rejected(db_session):
    dec_id = await _insert_decision(db_session)
    with pytest.raises(IntegrityError):
        await db_session.execute(
            text("UPDATE decisions SET decision_output = 'REJECT' WHERE decision_id = :id"),
            {"id": dec_id},
        )
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_delete_on_decisions_is_rejected(db_session):
    dec_id = await _insert_decision(db_session)
    with pytest.raises(IntegrityError):
        await db_session.execute(
            text("DELETE FROM decisions WHERE decision_id = :id"), {"id": dec_id}
        )
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_update_on_explanations_is_rejected(db_session):
    dec_id = await _insert_decision(db_session)
    result = await db_session.execute(
        text("SELECT explanation_id FROM decisions WHERE decision_id = :id"), {"id": dec_id}
    )
    explanation_id = result.scalar_one()
    with pytest.raises(IntegrityError):
        await db_session.execute(
            text("UPDATE explanations SET decision_reason = 'edited' WHERE explanation_id = :id"),
            {"id": explanation_id},
        )
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_row_survives_failed_mutation_attempts(db_session):
    dec_id = await _insert_decision(db_session)
    for statement in (
        "UPDATE decisions SET decision_output = 'REJECT' WHERE decision_id = :id",
        "DELETE FROM decisions WHERE decision_id = :id",
    ):
        try:
            await db_session.execute(text(statement), {"id": dec_id})
            await db_session.commit()
        except IntegrityError:
            await db_session.rollback()

    result = await db_session.execute(
        text("SELECT decision_output FROM decisions WHERE decision_id = :id"), {"id": dec_id}
    )
    assert result.scalar_one() == "HIRE"
