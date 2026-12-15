"""Validated local catalog retrieval for Gemini API and offline modes."""
import json
import re
from pathlib import Path

from .contracts import ProductRecord, RetrievalResult

DEFAULT_CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "synthetic_catalog.json"
ALLOWED_CATALOG_TYPES = {"local_catalog", "synthetic_training_fixture"}
_QUERY_FILLER = {"a", "an", "and", "color", "colors", "do", "find", "for", "have", "in", "me",
                 "paint", "paints", "show", "the", "what", "you"}


def _tokenize(text: str) -> list[str]:
    return [token for token in re.split(r"[^a-z0-9]+", text.casefold()) if token]


def load_local_catalog(path: str | Path | None = None) -> tuple[tuple[ProductRecord, ...], dict]:
    target = Path(path) if path else DEFAULT_CATALOG_PATH
    document = json.loads(target.read_text(encoding="utf-8"))
    catalog_type = document.get("catalog_type")
    if catalog_type not in ALLOWED_CATALOG_TYPES:
        raise ValueError(
            "Local catalog catalog_type must be 'local_catalog' or 'synthetic_training_fixture'"
        )
    version = document.get("catalog_version")
    if not isinstance(version, str) or not version.strip():
        raise ValueError("Local catalog version is required")
    products = document.get("products")
    if not isinstance(products, list):
        raise ValueError("Local catalog products must be a list")
    synthetic = catalog_type == "synthetic_training_fixture"
    records: list[ProductRecord] = []
    seen_ids: set[str] = set()
    for raw in products:
        record = ProductRecord.from_mapping(raw, synthetic=synthetic)
        if record.product_id in seen_ids:
            raise ValueError(f"Duplicate product_id: {record.product_id}")
        seen_ids.add(record.product_id)
        records.append(record)
    metadata = {
        "catalog_type": catalog_type,
        "catalog_version": version.strip(),
        "catalog_name": target.name,
        "synthetic": synthetic,
        "product_count": len(records),
    }
    return tuple(records), metadata


class LocalCatalogAdapter:
    """Validated JSON-backed catalog adapter returning ProductRecord contracts."""

    def __init__(self, path: str | Path | None = None, *, source_label: str | None = None):
        self.catalog, metadata = load_local_catalog(path)
        self._metadata = {
            **metadata,
            "source_label": source_label or (
                "Synthetic local fixture (not live inventory)"
                if metadata["synthetic"]
                else f"Local catalog ({metadata['catalog_name']})"
            ),
        }

    def metadata(self) -> dict:
        return dict(self._metadata)

    def list_all(self, *, limit: int = 20) -> RetrievalResult:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            return RetrievalResult("error", message="limit must be an integer from 1 to 100")
        return RetrievalResult.from_records(self.catalog[:limit])

    def get_by_id(self, product_id: str) -> ProductRecord | None:
        if not isinstance(product_id, str) or not product_id.strip():
            return None
        needle = product_id.strip()
        return next((item for item in self.catalog if item.product_id == needle), None)

    def search(self, query: str = "", *, limit: int = 20) -> RetrievalResult:
        if not isinstance(query, str) or not query.strip():
            return RetrievalResult("error", message="A non-empty search query is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            return RetrievalResult("error", message="limit must be an integer from 1 to 100")
        normalized = query.strip().casefold()
        if normalized in {"*", "all", "all products", "catalog"}:
            return self.list_all(limit=limit)
        raw_tokens = _tokenize(normalized)
        terms = [token for token in raw_tokens if token not in _QUERY_FILLER]
        if not terms:
            # Query contained only generic filler words such as "show paints".
            return self.list_all(limit=limit)
        matches = [
            record for record in self.catalog
            if _matches(record, terms)
        ]
        return RetrievalResult.from_records(matches[:limit])


def _matches(record: ProductRecord, terms: list[str]) -> bool:
    haystacks = [
        record.name.casefold(),
        record.product_id.casefold(),
        *(color.casefold() for color in record.colors),
    ]
    return any(term in field for term in terms for field in haystacks)
