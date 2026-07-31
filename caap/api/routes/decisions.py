"""POST /decisions, GET /decisions/{id} — the entry point to the CAAP pipeline."""

from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from caap.api.dependencies import (
    get_decision_logger,
    get_latency_tracker,
    get_pipeline,
    get_session,
)
from caap.core.exceptions import ResourceNotFoundError
from caap.pipeline.decision_pipeline import DecisionPipeline
from caap.schemas.decision import DecisionRecord, ResumeInput
from caap.services.decision_logger import DecisionLogger
from caap.services.latency_tracker import LatencyTracker

router = APIRouter(prefix="/decisions", tags=["decisions"])


@router.post("", status_code=201, response_model=DecisionRecord)
async def create_decision(
    resume: ResumeInput,
    session: AsyncSession = Depends(get_session),
    pipeline: DecisionPipeline = Depends(get_pipeline),
    tracker: LatencyTracker = Depends(get_latency_tracker),
) -> DecisionRecord:
    start = time.perf_counter()
    decision = await pipeline.run(session, resume)
    tracker.record((time.perf_counter() - start) * 1000)
    return DecisionRecord.model_validate(decision)


@router.get("", response_model=list[DecisionRecord])
async def list_decisions(
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_session),
    decision_logger: DecisionLogger = Depends(get_decision_logger),
) -> list[DecisionRecord]:
    """Newest-first decision feed. Backs the dashboard's live feed — not part
    of the core Acc.1-4 contract (that's GET /audit/{id}), just a listing view."""
    limit = max(1, min(limit, 200))
    decisions = await decision_logger.list_decisions(session, limit=limit, offset=offset)
    return [DecisionRecord.model_validate(d) for d in decisions]


@router.get("/{decision_id}", response_model=DecisionRecord)
async def get_decision(
    decision_id: str,
    session: AsyncSession = Depends(get_session),
    decision_logger: DecisionLogger = Depends(get_decision_logger),
) -> DecisionRecord:
    try:
        decision = await decision_logger.get_decision(session, decision_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return DecisionRecord.model_validate(decision)
