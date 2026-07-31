"""GET /metrics/caap — CAAP compliance and system metrics, Module 8."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from caap.api.dependencies import get_metrics_service, get_session
from caap.schemas.metrics import CaapMetrics
from caap.services.metrics_service import CaapMetricsService

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/caap", response_model=CaapMetrics)
async def get_caap_metrics(
    session: AsyncSession = Depends(get_session),
    service: CaapMetricsService = Depends(get_metrics_service),
) -> CaapMetrics:
    return await service.compute(session)
