"""Catalog selection, comparison, and budget HTTP schemas."""
from pydantic import BaseModel, Field


class ProductSelection(BaseModel):
    product_id: str = Field(min_length=1, max_length=200)
    product: dict | None = None


class CompareRequest(BaseModel):
    product_ids: list[str] = Field(min_length=1, max_length=20)
    wall_area_m2: float | None = Field(default=None, gt=0, le=100000)
    coats: int = Field(default=2, ge=1, le=20)


class BudgetRequest(BaseModel):
    budget: float = Field(ge=0, le=10000000)
    product_ids: list[str] | None = Field(default=None, max_length=50)
    wall_area_m2: float | None = Field(default=None, gt=0, le=100000)
    coats: int = Field(default=2, ge=1, le=20)
