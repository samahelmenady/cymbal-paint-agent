"""Health and runtime status endpoint."""
from fastapi import APIRouter, Request

from backend.api.dependencies import services

router = APIRouter()


@router.get("/health")
async def health(request: Request):
    _, agent_service = services(request)
    return {
        "status": "ok",
        "mode": request.app.state.mode,
        "mode_label": agent_service.mode_label,
        "model": agent_service.model,
        "agent_ready": request.app.state.agent_ready,
        "key_configured": agent_service.key_configured,
        "catalog": agent_service.catalog_info(),
        "reason": request.app.state.agent_error,
    }
