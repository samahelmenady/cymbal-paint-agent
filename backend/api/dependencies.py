"""Shared FastAPI route dependencies and request helpers."""
import re

from fastapi import HTTPException, Request

_API_KEY_PATTERN = re.compile(r"AIza[0-9A-Za-z_-]{10,}")
_RETRY_SECONDS_PATTERN = re.compile(r"retry\s+in\s+([0-9]+(?:\.[0-9]+)?)s", re.IGNORECASE)
_RETRY_DELAY_FIELD = re.compile(r"['\"]retryDelay['\"]:\s*['\"]([0-9]+)s['\"]")


def services(request: Request):
    return request.app.state.sessions, request.app.state.agent_service


def state_context(session):
    return type("Context", (), {"state": session.state})()


def sanitize(request: Request, message: str) -> str:
    app_settings = getattr(request.app.state, "settings", None)
    key = getattr(app_settings, "google_api_key", "") if app_settings else ""
    cleaned = message or "Assistant is temporarily unavailable. Please retry."
    if key and key in cleaned:
        cleaned = cleaned.replace(key, "[REDACTED]")
    cleaned = _API_KEY_PATTERN.sub("[REDACTED]", cleaned)
    return cleaned


def classify_agent_error(request: Request, exc: Exception) -> tuple[int, str]:
    """Map upstream Gemini/ADK exceptions to accurate HTTP status and safe messages."""
    raw_text = str(exc)
    status_code = getattr(exc, "code", None)
    api_status = str(getattr(exc, "status", "") or "").upper()
    upper_text = raw_text.upper()

    if status_code == 429 or "RESOURCE_EXHAUSTED" in api_status or "RESOURCE_EXHAUSTED" in upper_text:
        delay = None
        match = _RETRY_SECONDS_PATTERN.search(raw_text) or _RETRY_DELAY_FIELD.search(raw_text)
        if match:
            delay = max(1, round(float(match.group(1))))
        wait_hint = f" Please retry in ~{delay}s." if delay else " Please wait briefly and retry."
        return 429, sanitize(request, f"Gemini API rate limit exceeded (429).{wait_hint}")

    if status_code == 404 or "NOT_FOUND" in api_status:
        return 502, sanitize(
            request,
            "Configured Gemini model was not found (404). Verify MODEL in .env.",
        )

    if status_code in (401, 403) or api_status in ("UNAUTHENTICATED", "PERMISSION_DENIED"):
        return 502, sanitize(
            request,
            f"Gemini API authentication failed ({status_code or api_status}). Verify GOOGLE_API_KEY in .env.",
        )

    if status_code == 400 or "INVALID_ARGUMENT" in api_status:
        return 502, sanitize(
            request,
            "Model request was rejected (400 INVALID_ARGUMENT). Check tool schema and model settings.",
        )

    if status_code in (500, 502, 503, 504) or api_status == "UNAVAILABLE":
        return 503, sanitize(
            request,
            f"Model service is temporarily unavailable ({status_code or '503'}). Please retry shortly.",
        )

    return 503, sanitize(request, f"Assistant request failed ({type(exc).__name__}). Please retry.")


def planning_product_mapping(record) -> dict:
    return {
        "product_id": record.product_id,
        "name": record.name,
        "coverage": float(record.coverage_rate),
        "coverage_rate": float(record.coverage_rate),
        "container_litres": float(record.container_litres),
        "price": float(record.price),
        "currency": record.currency,
        "source": record.source_id,
        "source_id": record.source_id,
        "source_uri": record.source_uri,
        "colors": list(record.colors),
        "synthetic": record.synthetic,
    }


def resolve_area_and_coats(session, wall_area_m2: float | None, coats: int):
    if wall_area_m2 is not None:
        return float(wall_area_m2), int(coats), "custom_area"
    rooms = session.state.get("ROOMS", {})
    if rooms:
        pooled_area = sum(float(room["area"]) * int(room["coats"]) for room in rooms.values())
        return pooled_area, 1, "session_rooms"
    raise HTTPException(422, "Provide wall_area_m2 or add a room first")


def resolve_catalog_products(agent_service, product_ids: list[str] | None):
    if product_ids is None:
        listing = agent_service.search_products("", limit=50)
        resolved = []
        for raw in listing["products"]:
            record = agent_service.resolve_product(raw["product_id"], raw)
            if record is not None:
                resolved.append(record)
        return resolved
    resolved = []
    seen = set()
    for pid in product_ids:
        cleaned = pid.strip()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        record = agent_service.resolve_product(cleaned)
        if record is None:
            raise HTTPException(404, f"Product not found: {cleaned}")
        resolved.append(record)
    if not resolved:
        raise HTTPException(422, "Select at least one valid product")
    return resolved
