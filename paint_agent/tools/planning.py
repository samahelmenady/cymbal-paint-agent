"""Deterministic planning tools. Product inputs must come from retrieved facts."""
from copy import deepcopy

from google.adk.tools import ToolContext

from paint_agent.memory.session import migrate_state, validate_session_state
from .calculations import count, estimate_paint_cost, number, paint_coverage_calculator
from .session_tools import get_paint_details


def route_request(intent: str):
    routes = {
        "discover": "search_agent",
        "compare": "product_selector",
        "plan": "room_planner_agent",
        "revise": "room_planner_agent",
        "budget": "product_selector",
        "color": "product_selector",
        "what_if": "room_planner_agent",
    }
    return {"agent": routes.get(intent), "status": "ok" if intent in routes else "clarify"}


def save_room(
    tool_context: ToolContext,
    name: str,
    length: float,
    width: float,
    height: float,
    windows: int,
    doors: int,
    coats: int,
    color: str = "",
    product_id: str = "",
):
    """Save or update a named room in session state using net wall area (excluding openings)."""
    try:
        if not name.strip():
            raise ValueError("Room name is required")
        area = paint_coverage_calculator(height, length, width, windows, doors)["square_meters"]
        room = {"name": name.strip(), "area": area, "coats": count(coats, "coats", positive=True)}
        if color and color.strip():
            room["color"] = color.strip()
        if product_id and product_id.strip():
            room["product_id"] = product_id.strip()
        candidate = migrate_state(tool_context.state)
        rooms = dict(candidate.get("ROOMS", {}))
        rooms[name.strip()] = room
        candidate["ROOMS"] = rooms
        validate_session_state(candidate)
        tool_context.state.update(candidate)
        return {"status": "ok", "room": room}
    except ValueError as exc:
        return {"status": "error", "message": str(exc)}


def remove_room(tool_context: ToolContext, name: str):
    try:
        key = name.strip()
        if not key:
            raise ValueError("Room name is required")
        candidate = migrate_state(tool_context.state)
        rooms = dict(candidate.get("ROOMS", {}))
        if key not in rooms:
            return {"status": "error", "message": "Unknown room"}
        rooms.pop(key)
        candidate["ROOMS"] = rooms
        validate_session_state(candidate)
        tool_context.state.update(candidate)
        return {"status": "ok", "deleted": key, "rooms": list(rooms.values())}
    except ValueError as exc:
        return {"status": "error", "message": str(exc)}


def estimate_rooms(tool_context: ToolContext):
    """Estimate all saved rooms, pooling litres by compatible product and color before rounding containers."""
    from decimal import Decimal

    product = get_paint_details(tool_context)
    if product["status"] != "ok":
        return product
    rooms = tool_context.state.get("ROOMS", {})
    if not rooms:
        return {"status": "error", "message": "Add a room first"}
    record = tool_context.state.get("SELECTED_PAINT_RECORD", {})
    selected_product_id = record.get("product_id") or product["product_id"]
    container_litres = number(record.get("container_litres") or 2.5, "container size", positive=True)
    coverage = number(product["COVERAGE_RATE"], "coverage", positive=True)
    price = number(product["PRICE"], "price")

    room_estimates = []
    groups_map: dict[tuple[str, str | None], dict] = {}
    total_area = Decimal("0")
    total_painted_area = Decimal("0")

    for room in rooms.values():
        room_area = number(room["area"], "area")
        room_coats = count(room["coats"], "coats", positive=True)
        painted_area = room_area * room_coats
        room_litres = painted_area / coverage
        room_product_id = room.get("product_id") or selected_product_id
        if room_product_id != selected_product_id:
            return {
                "status": "error",
                "message": (
                    f"Room '{room['name']}' references product '{room_product_id}', which differs "
                    f"from selected product '{selected_product_id}'. Select one compatible product."
                ),
            }
        raw_color = room.get("color")
        color_key = raw_color.strip().casefold() if isinstance(raw_color, str) and raw_color.strip() else None
        color_label = raw_color.strip() if color_key else None
        indiv = estimate_paint_cost(float(room_area), room_coats, float(coverage), float(price), float(container_litres))
        room_estimates.append({
            "name": room["name"],
            "area": float(room_area),
            "coats": room_coats,
            "painted_area_m2": float(painted_area),
            "litres": float(room_litres),
            "individual_container_count": indiv["container_count"],
            "individual_total_cost": indiv["total_cost"],
            "product_id": room_product_id,
            "color": color_label,
        })
        total_area += room_area
        total_painted_area += painted_area
        group_key = (room_product_id, color_key)
        group = groups_map.setdefault(group_key, {
            "product_id": room_product_id,
            "color": color_label,
            "rooms": [],
            "total_area_m2": Decimal("0"),
            "total_painted_area_m2": Decimal("0"),
        })
        group["rooms"].append(room["name"])
        group["total_area_m2"] += room_area
        group["total_painted_area_m2"] += painted_area

    groups = []
    total_litres = Decimal("0")
    total_containers = 0
    total_cost = Decimal("0")
    for group in groups_map.values():
        g_result = estimate_paint_cost(
            float(group["total_painted_area_m2"]), 1, float(coverage), float(price), float(container_litres)
        )
        g_litres = group["total_painted_area_m2"] / coverage
        total_litres += g_litres
        total_containers += g_result["container_count"]
        total_cost += number(g_result["total_cost"], "group total cost")
        groups.append({
            "product_id": group["product_id"],
            "color": group["color"],
            "rooms": group["rooms"],
            "total_area_m2": float(group["total_area_m2"]),
            "total_painted_area_m2": float(group["total_painted_area_m2"]),
            "litres": float(g_litres),
            "container_count": g_result["container_count"],
            "total_cost": g_result["total_cost"],
        })

    purchasing = (
        f"pooled same product, {float(container_litres)} L containers"
        if len(groups) == 1
        else f"pooled by compatible product and color ({len(groups)} groups), {float(container_litres)} L containers"
    )
    return {
        "status": "ok",
        "purchasing": purchasing,
        "rounding_rule": "pooled_before_rounding",
        "currency": product.get("currency"),
        "source_id": product.get("source_id"),
        "rooms": list(rooms.values()),
        "room_estimates": room_estimates,
        "groups": groups,
        "total_area_m2": float(total_area),
        "total_painted_area_m2": float(total_painted_area),
        "litres": float(total_litres),
        "container_count": total_containers,
        "total_cost": float(total_cost),
    }


def what_if_coats(tool_context: ToolContext, room_name: str, coats: int):
    try:
        raw_state = (
            tool_context.state.to_dict()
            if hasattr(tool_context.state, "to_dict")
            else dict(tool_context.state)
        )
        state = deepcopy(raw_state)
        if room_name not in state.get("ROOMS", {}):
            raise ValueError("Unknown room")
        state["ROOMS"][room_name]["coats"] = count(coats, "coats", True)

        class Preview:
            pass

        preview = Preview()
        preview.state = state
        return estimate_rooms(preview)
    except ValueError as exc:
        return {"status": "error", "message": str(exc)}


def _sourced_product(product: dict) -> dict:
    if not isinstance(product, dict):
        raise ValueError("Product must be an object")
    name = product.get("name")
    source = product.get("source") or product.get("source_id")
    currency = product.get("currency")
    coverage = product.get("coverage", product.get("coverage_rate"))
    price = product.get("price")
    container_litres = product.get("container_litres")
    if container_litres is None:
        container_litres = 2.5
    if not name or not source or not currency:
        raise ValueError("Product name, source and currency are required")
    return {
        **product,
        "name": name,
        "source": source,
        "source_id": product.get("source_id") or source,
        "currency": currency,
        "coverage": coverage,
        "coverage_rate": product.get("coverage_rate", coverage),
        "price": price,
        "container_litres": container_litres,
    }


def compare_products(products: list[dict], wall_area_m2: float, coats: int):
    """Compare sourced paint products by required litres, containers, and total cost.

    Args:
        products: List of sourced product dicts from catalog retrieval. Each item
            requires name, currency, price, source_id (or source), coverage_rate
            (or coverage), and optional container_litres (default 2.5).
        wall_area_m2: Positive wall area in square meters for one coat.
        coats: Positive integer number of coats to apply.

    Returns:
        Sorted comparison results with litres, container_count, and total_cost.
    """
    results = []
    try:
        for raw in products:
            product = _sourced_product(raw)
            estimate = estimate_paint_cost(
                wall_area_m2,
                coats,
                product["coverage"],
                product["price"],
                product["container_litres"],
            )
            results.append({**product, **estimate})
        if len({p["currency"] for p in results}) > 1:
            raise ValueError("Compare products in the same currency")
        return {"status": "ok", "products": sorted(results, key=lambda p: p["total_cost"])}
    except (ValueError, KeyError, TypeError):
        return {"status": "error", "message": "Provide complete, valid sourced products in one currency"}


def optimize_budget(products: list[dict], wall_area_m2: float, coats: int, budget: float):
    """Filter sourced paint products whose total cost fits within a budget.

    Args:
        products: List of sourced product dicts from catalog retrieval containing
            name, currency, price, source_id (or source), and coverage_rate (or coverage).
        wall_area_m2: Positive wall area in square meters for one coat.
        coats: Positive integer number of coats to apply.
        budget: Non-negative maximum total budget in the same currency.

    Returns:
        Feasibility status and matching options sorted by total cost.
    """
    try:
        limit = float(number(budget, "budget"))
        result = compare_products(products, wall_area_m2, coats)
        if result["status"] != "ok":
            return result
        choices = [p for p in result["products"] if p["total_cost"] <= limit]
        return {"status": "ok", "feasible": bool(choices), "choices": choices}
    except ValueError as exc:
        return {"status": "error", "message": str(exc)}


def consult_colors(products: list[dict], color: str):
    """Find sourced products matching a requested color name.

    Args:
        products: List of sourced product dicts containing source_id (or source) and colors.
        color: Color name to match case-insensitively.

    Returns:
        Matching products and a reminder to verify physical swatches.
    """
    choices = [
        p for p in products
        if isinstance(p, dict)
        and (p.get("source") or p.get("source_id"))
        and color.casefold() in [str(c).casefold() for c in p.get("colors", [])]
    ]
    return {
        "status": "ok",
        "choices": choices,
        "message": "Confirm physical swatches under room lighting",
    }
