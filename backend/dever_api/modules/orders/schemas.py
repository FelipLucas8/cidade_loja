from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CartLine(BaseModel):
    variant_id: int
    qty: int = Field(gt=0, le=50)


class CustomerIn(BaseModel):
    name: str = Field(max_length=120)
    phone: str = Field(max_length=30)
    delivery: Literal["entrega", "retirada"] = "entrega"
    cep: str = Field(default="", max_length=12)
    street: str = Field(default="", max_length=140)
    number: str = Field(default="", max_length=12)
    neighborhood: str = Field(default="", max_length=90)
    complement: str = Field(default="", max_length=90)
    marketing_opt_in: bool = False  # o cliente marcou "quero receber promoções no WhatsApp"


class CheckoutIn(BaseModel):
    lines: list[CartLine] = Field(min_length=1, max_length=50)
    customer: CustomerIn


class CartCheckIn(BaseModel):
    lines: list[CartLine] = Field(max_length=50)


class ReturnIn(BaseModel):
    order_no: int | None = None
    reason: str = Field(default="", max_length=300)


class DeliveryIn(BaseModel):
    courier: str = Field(default="", max_length=60)
    eta_date: str = Field(default="", max_length=10)
    eta_period: str = Field(default="", max_length=10)
    note: str = Field(default="", max_length=240)


class CancelIn(BaseModel):
    note: str = Field(default="", max_length=240)


class InvoiceIn(BaseModel):
    number: str = Field(default="", max_length=20)
    key: str = Field(default="", max_length=60)
