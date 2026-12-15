"""Session-scoped product and multi-room state validation and migration."""
from copy import deepcopy
from decimal import Decimal

from paint_agent.retrieval.contracts import ProductRecord
from paint_agent.tools.calculations import count, number

STATE_SCHEMA_VERSION = 1
_PRODUCT_KEYS = ("SELECTED_PAINT", "COVERAGE_RATE", "PRICE")
APP_STATE_KEYS = ("STATE_SCHEMA_VERSION", *_PRODUCT_KEYS, "SELECTED_PAINT_RECORD", "ROOMS", "coats")


def _as_dict(state) -> dict:
    if isinstance(state, dict):
        return state
    if hasattr(state, "to_dict") and callable(state.to_dict):
        return state.to_dict()
    raise ValueError("Session state must be a mapping")


def select_product_state(state: dict, product: ProductRecord | dict) -> dict:
    record = product if isinstance(product, ProductRecord) else ProductRecord.from_mapping(product)
    if record.coverage_rate is None or record.price is None or record.currency is None:
        raise ValueError("Selection requires sourced coverage and price")
    normalized = {
        "product_id": record.product_id,
        "name": record.name,
        "coverage_rate": float(record.coverage_rate),
        "price": float(record.price),
        "currency": record.currency,
        "container_litres": float(record.container_litres) if record.container_litres else None,
        "source_id": record.source_id,
        "source_uri": record.source_uri,
        "synthetic": record.synthetic,
    }
    next_state = deepcopy(_as_dict(state))
    next_state.update({
        "STATE_SCHEMA_VERSION": STATE_SCHEMA_VERSION,
        "SELECTED_PAINT": record.name,
        "COVERAGE_RATE": normalized["coverage_rate"],
        "PRICE": normalized["price"],
        "SELECTED_PAINT_RECORD": normalized,
    })
    validate_session_state(next_state)
    state.update(next_state)
    return {key: state[key] for key in (*_PRODUCT_KEYS, "SELECTED_PAINT_RECORD")}


def get_product_state(state: dict) -> dict:
    validate_session_state(state)
    record = state.get("SELECTED_PAINT_RECORD")
    if not record:
        raise ValueError("No sourced product is selected")
    if (
        state.get("SELECTED_PAINT") != record["name"]
        or Decimal(str(state.get("COVERAGE_RATE"))) != Decimal(str(record["coverage_rate"]))
        or Decimal(str(state.get("PRICE"))) != Decimal(str(record["price"]))
    ):
        raise ValueError("Selected product fields are inconsistent; select the product again")
    return deepcopy(record)


def validate_session_state(state: dict) -> None:
    state = _as_dict(state)
    version = state.get("STATE_SCHEMA_VERSION", STATE_SCHEMA_VERSION)
    if version != STATE_SCHEMA_VERSION:
        raise ValueError(f"Unsupported session state version: {version}")
    present = [key in state and state[key] is not None for key in _PRODUCT_KEYS]
    if any(present) and not all(present):
        if state.get("SELECTED_PAINT_RECORD") is not None:
            raise ValueError("Product state must be stored atomically")
    if all(present):
        if not isinstance(state["SELECTED_PAINT"], str) or not state["SELECTED_PAINT"].strip():
            raise ValueError("SELECTED_PAINT must be non-empty text")
        number(state["COVERAGE_RATE"], "COVERAGE_RATE", positive=True)
        number(state["PRICE"], "PRICE")
        record = state.get("SELECTED_PAINT_RECORD")
        if record is not None:
            if not isinstance(record, dict) or record.get("name") != state["SELECTED_PAINT"]:
                raise ValueError("Selected product record does not match SELECTED_PAINT")
            for field in ("product_id", "name", "source_id", "currency"):
                if not isinstance(record.get(field), str) or not record[field].strip():
                    raise ValueError(f"Selected product record requires {field}")
            if record.get("price") is None or record.get("coverage_rate") is None:
                raise ValueError("Selected product record requires price and coverage")
            number(record.get("coverage_rate"), "record coverage", positive=True)
            number(record.get("price"), "record price")
            if Decimal(str(record["coverage_rate"])) != Decimal(str(state["COVERAGE_RATE"])):
                raise ValueError("COVERAGE_RATE does not match selected product")
            if Decimal(str(record["price"])) != Decimal(str(state["PRICE"])):
                raise ValueError("Selected product fields are inconsistent: PRICE differs from record")
    rooms = state.get("ROOMS", {})
    if not isinstance(rooms, dict):
        raise ValueError("ROOMS must be a mapping")
    for name, room in rooms.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(room, dict):
            raise ValueError("Room state is invalid")
        number(room.get("area"), "room area")
        count(room.get("coats"), "room coats", positive=True)


def migrate_state(state: dict) -> dict:
    migrated = deepcopy(_as_dict(state))
    version = migrated.get("STATE_SCHEMA_VERSION", 0)
    if version not in (0, STATE_SCHEMA_VERSION):
        raise ValueError(f"No migration available from state version {version}")
    migrated["STATE_SCHEMA_VERSION"] = STATE_SCHEMA_VERSION
    migrated.setdefault("ROOMS", {})
    validate_session_state(migrated)
    return migrated


def reset_session(state: dict) -> None:
    """Clear application-owned memory without touching ADK's session identity."""
    for key in (*_PRODUCT_KEYS, "SELECTED_PAINT_RECORD", "ROOMS", "coats"):
        state.pop(key, None)
    state["STATE_SCHEMA_VERSION"] = STATE_SCHEMA_VERSION
