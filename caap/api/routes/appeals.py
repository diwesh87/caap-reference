"""Contestability API — Acc.3, Module 6.

Route order matters: /appeal/metrics is registered before /appeal/{appeal_id}
so FastAPI doesn't match the literal segment "metrics" as an appeal_id path
parameter.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from caap.api.dependencies import get_contestability_service, get_session
from caap.core.exceptions import AppealAlreadyResolvedError, ResourceNotFoundError
from caap.schemas.appeal import (
    AppealCreateRequest,
    AppealMetrics,
    AppealRecord,
    AppealResolveRequest,
)
from caap.services.contestability_service import ContestabilityService

router = APIRouter(tags=["appeals"])


@router.post("/appeal", status_code=201, response_model=AppealRecord)
async def create_appeal(
    request: AppealCreateRequest,
    session: AsyncSession = Depends(get_session),
    service: ContestabilityService = Depends(get_contestability_service),
) -> AppealRecord:
    try:
        appeal = await service.create_appeal(session, request)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return AppealRecord.model_validate(appeal)


@router.get("/appeal/metrics", response_model=AppealMetrics)
async def get_appeal_metrics(
    session: AsyncSession = Depends(get_session),
    service: ContestabilityService = Depends(get_contestability_service),
) -> AppealMetrics:
    return await service.get_metrics(session)


@router.get("/appeal/{appeal_id}", response_model=AppealRecord)
async def get_appeal(
    appeal_id: str,
    session: AsyncSession = Depends(get_session),
    service: ContestabilityService = Depends(get_contestability_service),
) -> AppealRecord:
    try:
        appeal = await service.get_appeal(session, appeal_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return AppealRecord.model_validate(appeal)


@router.patch("/appeal/{appeal_id}/resolve", response_model=AppealRecord)
async def resolve_appeal(
    appeal_id: str,
    request: AppealResolveRequest,
    session: AsyncSession = Depends(get_session),
    service: ContestabilityService = Depends(get_contestability_service),
) -> AppealRecord:
    try:
        appeal = await service.resolve_appeal(session, appeal_id, request)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AppealAlreadyResolvedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return AppealRecord.model_validate(appeal)
