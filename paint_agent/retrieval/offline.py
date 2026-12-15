"""Versioned synthetic catalog loader for deterministic offline operation."""
import json
from pathlib import Path

from .adapters import MockRetrievalAdapter
from .contracts import ProductRecord, RetrievalResult

DEFAULT_CATALOG = Path(__file__).resolve().parents[2] / "data" / "synthetic_catalog.json"


def load_synthetic_catalog(path: str | Path = DEFAULT_CATALOG) -> tuple[ProductRecord, ...]:
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if document.get("catalog_type") != "synthetic_training_fixture":
        raise ValueError("Offline catalog must be explicitly marked synthetic")
    if not isinstance(document.get("catalog_version"), str) or not document["catalog_version"].strip():
        raise ValueError("Offline catalog version is required")
    products = document.get("products")
    if not isinstance(products, list):
        raise ValueError("Offline catalog products must be a list")
    records = []
    ids = set()
    for raw in products:
        record = ProductRecord.from_mapping(raw, synthetic=True)
        if record.product_id in ids:
            raise ValueError(f"Duplicate product_id: {record.product_id}")
        ids.add(record.product_id)
        records.append(record)
    return tuple(records)


class OfflineCatalogAdapter(MockRetrievalAdapter):
    def __init__(self, path: str | Path = DEFAULT_CATALOG):
        self.catalog = load_synthetic_catalog(path)
        super().__init__(self.catalog)

    def search(self, query: str = "", *, limit: int = 10) -> RetrievalResult:
        result = super().search(query, limit=limit)
        if result.status != "ok":
            return result
        terms = {term.casefold() for term in query.split()}
        matches = [record for record in result.records
                   if not terms or any(term in record.name.casefold() or
                                       term in record.product_id.casefold() or
                                       any(term in color.casefold() for color in record.colors)
                                       for term in terms)]
        return RetrievalResult.from_records(matches)
