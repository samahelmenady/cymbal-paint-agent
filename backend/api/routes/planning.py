"""Comparison, budget, multi-room planning, estimate, and PDF endpoints."""
from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from backend.api.dependencies import (
    planning_product_mapping,
    resolve_area_and_coats,
    resolve_catalog_products,
    services,
    state_context,
)
from backend.schemas import BudgetRequest, CompareRequest, RoomRequest, WhatIfRequest
from backend.services.agent_service import current_estimate
from backend.services.report_service import build_estimate_pdf
from paint_agent.tools.planning import (
    compare_products,
    estimate_rooms,
    optimize_budget,
    remove_room,
    save_room,
    what_if_coats,
)

router = APIRouter()


@router.post("/sessions/{session_id}/compare")
async def compare_session_products(session_id: str, body: CompareRequest, request: Request):
    sessions, agent_service = services(request)
    session = await sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    records = resolve_catalog_products(agent_service, body.product_ids)
    incomplete = [
        r.name for r in records
        if r.coverage_rate is None or r.price is None or r.currency is None or r.container_litres is None
    ]
    if incomplete:
        raise HTTPException(422, f"Products missing pricing or coverage data: {', '.join(incomplete)}")
    area, coats, basis = resolve_area_and_coats(session, body.wall_area_m2, body.coats)
    result = compare_products([planning_product_mapping(record) for record in records], area, coats)
    if result["status"] != "ok":
        raise HTTPException(422, result["message"])
    return {
        **result,
        "basis": basis,
        "wall_area_m2": area,
        "coats": coats,
        "catalog": agent_service.catalog_info(),
    }


@router.post("/sessions/{session_id}/budget")
async def optimize_session_budget(session_id: str, body: BudgetRequest, request: Request):
    sessions, agent_service = services(request)
    session = await sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    records = resolve_catalog_products(agent_service, body.product_ids)
    complete = [
        record for record in records
        if record.coverage_rate is not None
        and record.price is not None
        and record.currency is not None
        and record.container_litres is not None
    ]
    if not complete:
        raise HTTPException(422, "No catalog products contain complete pricing and coverage data")
    area, coats, basis = resolve_area_and_coats(session, body.wall_area_m2, body.coats)
    mapped = [planning_product_mapping(record) for record in complete]
    all_ranked = compare_products(mapped, area, coats)
    if all_ranked["status"] != "ok":
        raise HTTPException(422, all_ranked["message"])
    result = optimize_budget(mapped, area, coats, body.budget)
    if result["status"] != "ok":
        raise HTTPException(422, result["message"])
    return {
        **result,
        "budget": float(body.budget),
        "currency": all_ranked["products"][0]["currency"],
        "all_options": all_ranked["products"],
        "basis": basis,
        "wall_area_m2": area,
        "coats": coats,
        "catalog": agent_service.catalog_info(),
    }


@router.post("/sessions/{session_id}/rooms")
async def add_room(session_id: str, body: RoomRequest, request: Request):
    sessions, agent_service = services(request)
    session = await sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    result = save_room(
        state_context(session),
        body.name,
        body.length,
        body.width,
        body.height,
        body.windows,
        body.doors,
        body.coats,
    )
    if result["status"] != "ok":
        raise HTTPException(422, result["message"])
    await agent_service.sync_state(
        session,
        {"STATE_SCHEMA_VERSION": session.state["STATE_SCHEMA_VERSION"], "ROOMS": session.state["ROOMS"]},
    )
    return {
        "room": result["room"],
        "rooms": list(session.state.get("ROOMS", {}).values()),
        "estimate": current_estimate(session),
    }


@router.delete("/sessions/{session_id}/rooms/{room_name}")
async def delete_room(session_id: str, room_name: str, request: Request):
    sessions, agent_service = services(request)
    session = await sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    result = remove_room(state_context(session), unquote(room_name))
    if result["status"] != "ok":
        status_code = 404 if result["message"] == "Unknown room" else 422
        raise HTTPException(status_code, result["message"])
    await agent_service.sync_state(
        session,
        {"STATE_SCHEMA_VERSION": session.state["STATE_SCHEMA_VERSION"], "ROOMS": session.state["ROOMS"]},
    )
    return {
        "deleted": result["deleted"],
        "rooms": result["rooms"],
        "estimate": current_estimate(session),
    }


@router.post("/sessions/{session_id}/rooms/what-if")
async def preview_coats(session_id: str, body: WhatIfRequest, request: Request):
    sessions, _ = services(request)
    session = await sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    result = what_if_coats(state_context(session), body.room_name.strip(), body.coats)
    if result["status"] != "ok":
        status_code = 404 if result["message"] == "Unknown room" else 422
        raise HTTPException(status_code, result["message"])
    return {**result, "preview_room": body.room_name.strip(), "preview_coats": body.coats}


@router.get("/sessions/{session_id}/estimate")
async def estimate(session_id: str, request: Request):
    sessions, _ = services(request)
    session = await sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    result = estimate_rooms(state_context(session))
    if result["status"] != "ok":
        raise HTTPException(422, result["message"])
    return result


@router.get("/sessions/{session_id}/report.pdf")
async def report_pdf(session_id: str, request: Request):
    sessions, agent_service = services(request)
    session = await sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    estimate_result = estimate_rooms(state_context(session))
    if estimate_result["status"] != "ok":
        raise HTTPException(422, estimate_result["message"])
    try:
        buffer = build_estimate_pdf(
            estimate_result,
            product=session.state.get("SELECTED_PAINT_RECORD", {}),
            mode_label=agent_service.mode_label,
            catalog_info=agent_service.catalog_info(),
        )
    except ImportError as exc:
        raise HTTPException(501, "PDF generation dependency is not installed") from exc
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=paint-estimate.pdf"},
    )
