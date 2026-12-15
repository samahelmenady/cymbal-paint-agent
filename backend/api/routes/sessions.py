"""Session lifecycle, state snapshot, and agent chat endpoints."""
from fastapi import APIRouter, HTTPException, Request

from backend.api.dependencies import classify_agent_error, sanitize, services
from backend.schemas import ChatRequest, ChatResponse, SessionResponse
from backend.services.agent_service import current_estimate

router = APIRouter()


@router.post("/sessions", response_model=SessionResponse)
async def create_session(request: Request):
    sessions, agent_service = services(request)
    session = await sessions.create()
    return SessionResponse(
        session_id=session.session_id,
        mode=request.app.state.mode,
        label=agent_service.mode_label,
        model=agent_service.model,
        agent_ready=request.app.state.agent_ready,
        catalog=agent_service.catalog_info(),
        reason=request.app.state.agent_error,
    )


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str, request: Request):
    sessions, agent_service = services(request)
    session = await sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    await agent_service.delete_session(session)
    await sessions.delete(session_id)
    return {"deleted": True}


@router.get("/sessions/{session_id}/state")
async def get_state(session_id: str, request: Request):
    sessions, agent_service = services(request)
    session = await sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    return {
        "selected_product": session.state.get("SELECTED_PAINT_RECORD"),
        "rooms": list(session.state.get("ROOMS", {}).values()),
        "estimate": current_estimate(session),
        "messages": session.messages,
        "mode": request.app.state.mode,
        "catalog": agent_service.catalog_info(),
    }


@router.post("/sessions/{session_id}/chat", response_model=ChatResponse)
async def chat(session_id: str, body: ChatRequest, request: Request):
    sessions, agent_service = services(request)
    session = await sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    message = body.message.strip()
    if not message:
        raise HTTPException(422, "Message must not be blank")
    if len(message) > request.app.state.max_message_chars:
        raise HTTPException(413, "Message is too long")
    if not request.app.state.agent_ready:
        reason = request.app.state.agent_error or "Assistant is not configured."
        raise HTTPException(503, sanitize(request, reason))
    try:
        result = await agent_service.respond(session, message)
    except RuntimeError as exc:
        safe = sanitize(request, str(exc))
        request.app.state.logger.warning("Chat unavailable (session=%s): %s", session_id, safe)
        raise HTTPException(503, safe)
    except Exception as exc:
        http_status, safe = classify_agent_error(request, exc)
        request.app.state.logger.exception("Chat request failed", extra={"session_id": session_id})
        raise HTTPException(http_status, safe)
    return ChatResponse(session_id=session_id, mode=request.app.state.mode, **result)
