from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PartnerIn(BaseModel):
    store_name: str = Field(min_length=2, max_length=80)
    owner_name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=120)
    plan: Literal["subscription", "commission"]
    monthly_fee_cents: int = Field(default=0, ge=0, le=10_000_00)
    online_percent: float = Field(default=0, ge=0, le=100)  # em %, vale para o plano com comissão
    commission_percent: float = Field(default=0, ge=0, le=100)  # em %, comissão por venda no e-commerce


class PartnerPatch(BaseModel):
    plan: Literal["subscription", "commission"] | None = None
    monthly_fee_cents: int | None = Field(default=None, ge=0, le=10_000_00)
    online_percent: float | None = Field(default=None, ge=0, le=100)
    commission_percent: float | None = Field(default=None, ge=0, le=100)
    billing_status: Literal["trial", "ok", "overdue"] | None = None
    status: Literal["active", "suspended"] | None = None
    share_buyer_for_invoice: bool | None = None


class PayoutIn(BaseModel):
    reference: str = Field(default="", max_length=80)
