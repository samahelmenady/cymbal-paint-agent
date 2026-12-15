"""Regression checks against the Phase 1 audit observations."""
from types import SimpleNamespace

from paint_agent.retrieval import OfflineCatalogAdapter
from paint_agent.memory import get_product_state
from paint_agent.tools import get_paint_details, select_paint


def test_no_matching_product_does_not_invent_or_select():
    context = SimpleNamespace(state={})
    result = OfflineCatalogAdapter().search("unlisted premium paint")
    assert result.status == "empty" and not result.records
    assert get_paint_details(context)["status"] == "error"
    assert context.state == {}


def test_selection_update_keeps_product_numbers_associated():
    context = SimpleNamespace(state={})
    products = OfflineCatalogAdapter().search("Sample").records
    select_paint(context, products[0].to_dict())
    initial = get_product_state(context.state)
    select_paint(context, products[1].to_dict())
    updated = get_product_state(context.state)
    assert initial["product_id"] != updated["product_id"]
    assert context.state["COVERAGE_RATE"] == updated["coverage_rate"]
    assert context.state["PRICE"] == updated["price"]


def test_malformed_product_cannot_change_existing_selection():
    context = SimpleNamespace(state={})
    product = OfflineCatalogAdapter().search("Matte").records[0]
    select_paint(context, product.to_dict())
    before = dict(context.state)
    invalid = {**product.to_dict(), "coverage_rate": 0, "price": 999}
    assert select_paint(context, invalid)["status"] == "error"
    assert context.state == before
