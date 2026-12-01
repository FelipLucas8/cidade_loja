from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ReceiveIn(BaseModel):
    variant_id: int
    qty: int = Field(gt=0, le=100000)
    unit_cost_cents: int | None = Field(default=None, ge=0)
    note: str = Field(default="", max_length=200)


class AdjustIn(BaseModel):
    variant_id: int
    channel: Literal["store", "online"] = "store"
    delta: int = Field(ge=-100000, le=100000)
    reason: Literal["adjustment", "count", "damage"] = "adjustment"
    note: str = Field(default="", max_length=200)


class ReallocateIn(BaseModel):
    variant_id: int
    from_channel: Literal["store", "online"]
    to_channel: Literal["store", "online"]
    qty: int = Field(gt=0, le=100000)


class AllocationIn(BaseModel):
    mode: Literal["percent", "fixed", "all", "none"]
    percent: float = Field(default=0, ge=0, le=100)  # em %, ex.: 30
    fixed_qty: int = Field(default=0, ge=0, le=100000)
    safety_qty: int = Field(default=0, ge=0, le=100000)
    apply_to_existing: bool = False  # também redistribui o estoque que já existe


class CounterLine(BaseModel):
    variant_id: int
    qty: int = Field(gt=0, le=1000)
    unit_price_cents: int | None = Field(default=None, ge=0)


class CounterSaleIn(BaseModel):
    lines: list[CounterLine] = Field(min_length=1, max_length=50)
    note: str = Field(default="", max_length=200)
