"""Session-scoped product selection and validated value tools."""
from google.adk.tools import ToolContext

from paint_agent.memory.session import get_product_state, select_product_state
from .calculations import count, number


def set_session_value(tool_context: ToolContext, key: str, value: str):
    try:
        if key == "SELECTED_PAINT":
            if not value.strip():
                raise ValueError("Select a named product")
            normalized = value.strip()
        elif key in ("COVERAGE_RATE", "PRICE"):
            normalized = float(number(value, key, positive=key == "COVERAGE_RATE"))
        elif key == "coats":
            normalized = count(value, key, positive=True)
        else:
            raise ValueError("Unsupported session key")
        if key == "SELECTED_PAINT" and tool_context.state.get(key) != normalized:
            tool_context.state["COVERAGE_RATE"] = None
            tool_context.state["PRICE"] = None
        tool_context.state[key] = normalized
        return {"status": "stored", "key": key}
    except ValueError as exc:
        return {"status": "error", "message": str(exc)}


def get_paint_details(tool_context: ToolContext):
    try:
        record = get_product_state(tool_context.state)
        return {
            "status": "ok",
            "SELECTED_PAINT": record["name"],
            "COVERAGE_RATE": record["coverage_rate"],
            "PRICE": record["price"],
            "product_id": record["product_id"],
            "currency": record["currency"],
            "source_id": record["source_id"],
        }
    except ValueError:
        return {
            "status": "error",
            "message": "Select a sourced product with matching coverage and price first",
        }


def select_paint(tool_context: ToolContext, product: dict):
    """Store a complete sourced paint product atomically in session state.

    Args:
        product: Product dict with product_id, name, source_id (or source),
            coverage_rate (or coverage), price, currency, and container_litres.
    """
    try:
        if isinstance(product, str):
            raise ValueError("Selection requires a complete sourced product record")
        if isinstance(product, dict):
            product = {
                **product,
                "product_id": product.get("product_id") or product.get("name"),
                "coverage_rate": product.get("coverage_rate", product.get("coverage")),
                "container_litres": product.get("container_litres", 2.5),
                "source_id": product.get("source_id", product.get("source")),
            }
        normalized = select_product_state(tool_context.state, product)
        return {"status": "ok", **normalized}
    except (ValueError, TypeError) as exc:
        return {"status": "error", "message": str(exc)}
