"""Validated, source-grounded product records."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import urlparse


@dataclass(frozen=True)
class ProductRecord:
    product_id: str
    name: str
    coverage_rate: Decimal | None
    container_litres: Decimal | None
    price: Decimal | None
    currency: str | None
    source_id: str
    source_uri: str | None = None
    source_title: str | None = None
    source_freshness: str | None = None
    image_uri: str | None = None
    colors: tuple[str, ...] = ()
    synthetic: bool = False

    @classmethod
    def from_mapping(cls, raw: dict[str, Any], *, synthetic: bool = False):
        if not isinstance(raw, dict):
            raise ValueError("Product record must be an object")
        product_id = _required_text(raw.get("product_id"), "product_id")
        name = _required_text(raw.get("name"), "name")
        source_id = _required_text(raw.get("source_id"), "source_id")
        source_uri = _optional_uri(raw.get("source_uri"), "source_uri")
        image_uri = _optional_uri(raw.get("image_uri"), "image_uri")
        coverage = _optional_decimal(raw.get("coverage_rate"), "coverage_rate", positive=True)
        size = _optional_decimal(raw.get("container_litres"), "container_litres", positive=True)
        price = _optional_decimal(raw.get("price"), "price")
        currency = raw.get("currency")
        if currency is not None:
            currency = _required_text(currency, "currency").upper()
        if price is not None and not currency:
            raise ValueError("Currency is required when price is present")
        if price is None and currency:
            raise ValueError("Price is required when currency is present")
        if price is not None and size is None:
            raise ValueError("Container size is required when price is present")
        colors = raw.get("colors", ())
        if not isinstance(colors, (list, tuple)) or any(not isinstance(c, str) or not c.strip() for c in colors):
            raise ValueError("colors must be a list of non-empty strings")
        freshness = raw.get("source_freshness")
        source_title = raw.get("source_title")
        if source_title is not None:
            source_title = _required_text(source_title, "source_title")
        if freshness is not None:
            freshness = _required_text(freshness, "source_freshness")
            try:
                datetime.fromisoformat(freshness.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError("source_freshness must be an ISO timestamp") from exc
        return cls(product_id, name, coverage, size, price, currency, source_id,
                   source_uri, source_title, freshness, image_uri,
                   tuple(c.strip() for c in colors), synthetic)

    def to_dict(self) -> dict[str, Any]:
        return {
            "product_id": self.product_id, "name": self.name,
            "coverage_rate": _json_number(self.coverage_rate),
            "container_litres": _json_number(self.container_litres),
            "price": _json_number(self.price), "currency": self.currency,
            "source_id": self.source_id, "source_uri": self.source_uri,
            "source_title": self.source_title, "source_freshness": self.source_freshness,
            "image_uri": self.image_uri, "colors": list(self.colors),
            "synthetic": self.synthetic,
        }


@dataclass(frozen=True)
class RetrievalResult:
    status: str
    records: tuple[ProductRecord, ...] = ()
    message: str | None = None
    errors: tuple[str, ...] = ()

    def __post_init__(self):
        if self.status not in {"ok", "empty", "error"}:
            raise ValueError("Retrieval status must be ok, empty or error")
        if self.status == "ok" and not self.records:
            raise ValueError("Successful retrieval must include records")
        if self.status != "ok" and self.records:
            raise ValueError("Only successful retrieval may include records")
        if self.status == "empty" and self.errors:
            raise ValueError("Empty results cannot contain errors")

    @classmethod
    def from_records(cls, records, errors=()):
        valid = []
        invalid = list(errors)
        for index, raw in enumerate(records):
            try:
                valid.append(raw if isinstance(raw, ProductRecord) else ProductRecord.from_mapping(raw))
            except (ValueError, TypeError) as exc:
                invalid.append(f"record {index}: {exc}")
        if valid:
            return cls("ok", tuple(valid), errors=tuple(invalid))
        if invalid:
            return cls("error", message="No valid product records were returned", errors=tuple(invalid))
        return cls("empty", message="No matching products were found")


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required")
    return value.strip()


def _optional_decimal(value: Any, field: str, positive=False):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"{field} must be numeric")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{field} must be numeric") from exc
    if not result.is_finite() or result < 0 or (positive and result == 0):
        raise ValueError(f"{field} is outside its allowed range")
    return result


def _optional_uri(value: Any, field: str):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an HTTPS URL")
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"{field} must be an HTTPS URL")
    return value


def _json_number(value):
    return float(value) if value is not None else None
