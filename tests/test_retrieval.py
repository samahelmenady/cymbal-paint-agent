import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
import time

import pytest

from paint_agent.retrieval import (
    MockRetrievalAdapter, OfflineCatalogAdapter, ProductRecord, RetrievalResult,
    VertexSearchAdapter, load_synthetic_catalog,
)


def record(**changes):
    raw = {
        "product_id": "p-1", "name": "Test Matte", "coverage_rate": 10,
        "container_litres": 2.5, "price": 20, "currency": "USD",
        "source_id": "fixture:p-1", "source_uri": "https://example.test/p-1",
        "source_title": "fixture", "source_freshness": "2026-12-15T00:00:00Z",
        "colors": ["white"],
    }
    raw.update(changes)
    return raw


def test_product_record_round_trip_and_optional_fields():
    product = ProductRecord.from_mapping(record(price=None, currency=None))
    assert product.price is None and product.currency is None
    assert ProductRecord.from_mapping(product.to_dict()) == product


@pytest.mark.parametrize("changes", [
    {"product_id": ""}, {"source_id": None}, {"coverage_rate": 0},
    {"price": -1}, {"currency": None}, {"source_uri": "http://unsafe.test/x"},
    {"source_freshness": "yesterday"}, {"colors": "white"},
])
def test_invalid_product_record(changes):
    with pytest.raises(ValueError):
        ProductRecord.from_mapping(record(**changes))


def test_retrieval_results_empty_invalid_and_mixed():
    assert RetrievalResult.from_records([]).status == "empty"
    invalid = RetrievalResult.from_records([{"name": "missing fields"}])
    assert invalid.status == "error" and invalid.errors
    mixed = RetrievalResult.from_records([record(), {"bad": True}])
    assert mixed.status == "ok" and len(mixed.records) == 1 and mixed.errors


def test_mock_retrieval_failures_and_limits():
    assert MockRetrievalAdapter([]).search("paint").status == "empty"
    assert MockRetrievalAdapter([record()], failure=RuntimeError()).search("paint").status == "error"
    assert MockRetrievalAdapter([record()]).search("").status == "error"
    assert MockRetrievalAdapter([record()]).search("paint", limit=0).status == "error"


def test_vertex_adapter_preserves_records_and_empty():
    adapter = VertexSearchAdapter(lambda query, limit: [record()], retries=0)
    result = adapter.search("matte")
    assert result.status == "ok" and result.records[0].source_id == "fixture:p-1"
    assert VertexSearchAdapter(lambda query, limit: []).search("matte").status == "empty"


def test_vertex_adapter_timeout():
    release = Event()
    def slow(query, limit):
        release.wait(0.2)
        return [record()]
    result = VertexSearchAdapter(slow, timeout_seconds=0.01, retries=0).search("paint")
    release.set()
    assert result.status == "error" and "timed out" in result.message


def test_vertex_adapter_retries_transient_failure():
    calls = []
    def flaky(query, limit):
        calls.append(query)
        if len(calls) == 1:
            raise ConnectionError("offline")
        return [record()]
    result = VertexSearchAdapter(flaky, retries=1).search("matte")
    assert result.status == "ok" and len(calls) == 2


def test_vertex_adapter_does_not_retry_invalid_data():
    calls = []
    def malformed(query, limit):
        calls.append(query)
        return {"not": "a record list"}
    result = VertexSearchAdapter(malformed, retries=2).search("matte")
    assert result.status == "error" and len(calls) == 1


def test_offline_catalog_is_explicitly_synthetic_and_searchable():
    records = load_synthetic_catalog()
    assert len(records) == 2 and all(item.synthetic for item in records)
    adapter = OfflineCatalogAdapter()
    result = adapter.search("Matte")
    assert result.status == "ok" and result.records[0].synthetic
    assert adapter.search("no-such-color").status == "empty"


def test_offline_catalog_rejects_bad_marker_and_duplicate(tmp_path):
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps({"catalog_type": "live", "catalog_version": "1", "products": []}))
    with pytest.raises(ValueError, match="explicitly marked synthetic"):
        load_synthetic_catalog(path)
    duplicate = record()
    path.write_text(json.dumps({"catalog_type": "synthetic_training_fixture", "catalog_version": "1",
                                "products": [duplicate, duplicate]}))
    with pytest.raises(ValueError, match="Duplicate"):
        load_synthetic_catalog(path)
