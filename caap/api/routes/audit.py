"""GET /audit/{decision_id} — full accountability reconstruction (Acc.1)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from caap.api.dependencies import get_audit_service, get_session
from caap.core.exceptions import ResourceNotFoundError
from caap.schemas.audit import AuditReconstruction
from caap.services.audit_service import AuditService

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/{decision_id}", response_model=AuditReconstruction)
async def get_audit(
    decision_id: str,
    session: AsyncSession = Depends(get_session),
    audit_service: AuditService = Depends(get_audit_service),
) -> AuditReconstruction:
    try:
        return await audit_service.reconstruct(session, decision_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
