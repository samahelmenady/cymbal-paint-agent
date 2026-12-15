"""Catalog search and atomic product selection endpoints."""
from fastapi import APIRouter, HTTPException, Query, Request

from backend.api.dependencies import services, state_context
from backend.schemas import ProductSelection
from backend.services.agent_service import current_estimate
from paint_agent.memory import _PRODUCT_KEYS
from paint_agent.tools.session_tools import select_paint

router = APIRouter()


@router.get("/products")
async def search_products(
    request: Request,
    q: str = "",
    limit: int = Query(default=20, ge=1, le=100),
):
    _, agent_service = services(request)
    return agent_service.search_products(q, limit=limit)


@router.post("/sessions/{session_id}/products/select")
async def select_product(session_id: str, body: ProductSelection, request: Request):
    sessions, agent_service = services(request)
    session = await sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    try:
        record = agent_service.resolve_product(body.product_id, body.product)
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, str(exc))
    if record is None:
        raise HTTPException(404, "Product not found in the configured catalog")
    selection = select_paint(state_context(session), record.to_dict())
    if selection["status"] != "ok":
        raise HTTPException(
            422, selection.get("message", "Product does not contain verified selection details")
        )
    delta = {
        key: session.state[key]
        for key in ("STATE_SCHEMA_VERSION", *_PRODUCT_KEYS, "SELECTED_PAINT_RECORD")
        if key in session.state
    }
    await agent_service.sync_state(session, delta)
    return {
        "selected_product": session.state["SELECTED_PAINT_RECORD"],
        "estimate": current_estimate(session),
        "synthetic": bool(record.synthetic),
        "catalog": agent_service.catalog_info(),
    }
