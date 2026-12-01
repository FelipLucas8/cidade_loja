from __future__ import annotations

from pydantic import BaseModel, Field


class VariantIn(BaseModel):
    option1: str = Field(default="", max_length=40)
    option2: str = Field(default="", max_length=40)
    qty: int = Field(default=0, ge=0, le=100000)
    barcode: str = Field(default="", max_length=14)


class ProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    type_id: int
    category: str = Field(default="", max_length=80)
    brand: str = Field(default="", max_length=80)
    supplier: str = Field(default="", max_length=80)
    description: str = Field(default="", max_length=3000)
    price_cents: int = Field(ge=0, le=100_000_000)
    compare_at_cents: int | None = Field(default=None, ge=1, le=100_000_000)
    cost_cents: int = Field(default=0, ge=0, le=100_000_000)
    low_stock_threshold: int | None = Field(default=None, ge=0, le=1000)
    published_online: bool = True
    active: bool = True
    variants: list[VariantIn] = Field(default_factory=list, max_length=60)


class ProductPatch(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    type_id: int | None = None
    category: str | None = Field(default=None, max_length=80)
    brand: str | None = Field(default=None, max_length=80)
    supplier: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=3000)
    price_cents: int | None = Field(default=None, ge=0, le=100_000_000)
    compare_at_cents: int | None = Field(default=None, ge=1, le=100_000_000)
    clear_compare_at: bool = False
    cost_cents: int | None = Field(default=None, ge=0, le=100_000_000)
    low_stock_threshold: int | None = Field(default=None, ge=0, le=1000)
    clear_threshold: bool = False
    published_online: bool | None = None
    active: bool | None = None


class VariantPatch(BaseModel):
    price_cents: int | None = Field(default=None, ge=0, le=100_000_000)
    clear_price: bool = False
    barcode: str | None = Field(default=None, max_length=14)
    active: bool | None = None


class TypeIn(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    label1: str = Field(default="Tamanho", max_length=30)
    label2: str = Field(default="", max_length=30)
