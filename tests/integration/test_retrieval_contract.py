"""Mock-only parity and grounded selection integration checks."""
from types import SimpleNamespace

from paint_agent.retrieval import MockRetrievalAdapter, OfflineCatalogAdapter, ProductRecord
from paint_agent.tools import get_paint_details, select_paint


def test_offline_and_mock_adapters_share_contract():
    offline = OfflineCatalogAdapter().search("Sample Matte")
    mock = MockRetrievalAdapter([offline.records[0]]).search("Sample Matte")
    assert offline.status == mock.status == "ok"
    assert offline.records[0] == mock.records[0]


def test_record_without_price_can_be_discovered_but_not_selected():
    raw = {"product_id": "p", "name": "Unknown Price", "coverage_rate": 9,
           "source_id": "fixture:p"}
    result = MockRetrievalAdapter([raw]).search("unknown")
    assert result.status == "ok" and result.records[0].price is None
    context = SimpleNamespace(state={})
    assert select_paint(context, raw)["status"] == "error"
    assert get_paint_details(context)["status"] == "error"
    assert context.state == {}
