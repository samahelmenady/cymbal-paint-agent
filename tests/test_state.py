from copy import deepcopy
from types import SimpleNamespace

import pytest

from paint_agent.memory import (
    STATE_SCHEMA_VERSION, get_product_state, migrate_state, reset_session,
    select_product_state, validate_session_state,
)
from paint_agent.tools import get_paint_details, select_paint
from paint_agent.tools.planning import save_room, estimate_rooms

PRODUCT_A = {
    "product_id": "a", "name": "Paint A", "coverage_rate": 10,
    "container_litres": 2.5, "price": 20, "currency": "USD", "source_id": "fixture:a",
}
PRODUCT_B = {**PRODUCT_A, "product_id": "b", "name": "Paint B", "coverage_rate": 8,
             "price": 30, "source_id": "fixture:b"}


def test_product_state_atomic_and_consistent():
    state = {}
    select_product_state(state, PRODUCT_A)
    assert get_product_state(state)["product_id"] == "a"
    assert state["SELECTED_PAINT"] == "Paint A"
    assert state["COVERAGE_RATE"] == 10 and state["PRICE"] == 20
    select_product_state(state, PRODUCT_B)
    assert get_product_state(state)["product_id"] == "b"
    assert state["SELECTED_PAINT"] == "Paint B"
    assert state["COVERAGE_RATE"] == 8 and state["PRICE"] == 30


def test_incomplete_product_selection_does_not_mutate_state():
    state = {"existing": True}
    before = deepcopy(state)
    with pytest.raises(ValueError, match="sourced coverage and price"):
        select_product_state(state, {**PRODUCT_A, "price": None, "currency": None})
    assert state == before


def test_mismatched_legacy_fields_cannot_be_used():
    state = {}
    select_product_state(state, PRODUCT_A)
    state["PRICE"] = 999
    with pytest.raises(ValueError, match="inconsistent"):
        get_product_state(state)
    assert get_paint_details(SimpleNamespace(state=state))["status"] == "error"


def test_migration_room_validation_and_reset():
    state = migrate_state({"ROOMS": {"Kitchen": {"area": 30, "coats": 2}}})
    assert state["STATE_SCHEMA_VERSION"] == STATE_SCHEMA_VERSION
    validate_session_state(state)
    with pytest.raises(ValueError):
        validate_session_state({"ROOMS": {"bad": {"area": -1, "coats": 1}}})
    reset_session(state)
    assert state == {"STATE_SCHEMA_VERSION": STATE_SCHEMA_VERSION}


def test_user_room_state_isolation():
    first, second = SimpleNamespace(state={}), SimpleNamespace(state={})
    select_paint(first, PRODUCT_A)
    save_room(first, "Living", 4, 3, 2.5, 2, 1, 2)
    select_paint(second, PRODUCT_B)
    save_room(second, "Bedroom", 3, 3, 2.5, 0, 1, 1)
    assert set(first.state["ROOMS"]) == {"Living"}
    assert set(second.state["ROOMS"]) == {"Bedroom"}
    assert estimate_rooms(first)["total_cost"] == 60
    assert estimate_rooms(second)["total_cost"] == 60
    assert get_product_state(second.state)["product_id"] == "b"
    assert second.state["SELECTED_PAINT"] == "Paint B"
    assert second.state["COVERAGE_RATE"] == 8 and second.state["PRICE"] == 30


def test_room_state_update_preserves_other_rooms():
    context = SimpleNamespace(state={})
    save_room(context, "A", 4, 3, 2.5, 0, 0, 1)
    save_room(context, "B", 3, 3, 2.5, 0, 0, 1)
    save_room(context, "A", 5, 3, 2.5, 0, 0, 1)
    assert set(context.state["ROOMS"]) == {"A", "B"}
    assert context.state["ROOMS"]["A"]["area"] == 40
