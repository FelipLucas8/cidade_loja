"""Pagamentos. O provedor (Pix manual hoje, Asaas amanhã) é só uma coluna; o resto do sistema não muda."""
from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from ...core.columns import created, fk, long_text, money, pk, text, when
from ...core.db import Base

PAYMENT_PROVIDERS = ("manual_pix", "asaas")
PAYMENT_STATUS = ("pending", "reported", "confirmed", "failed", "refunded")
SPLIT_STATUS = ("pending", "available", "paid_out", "refunded")


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        sa.CheckConstraint("provider IN ('manual_pix','asaas')", name="provider"),
        sa.CheckConstraint("status IN ('pending','reported','confirmed','failed','refunded')", name="status"),
        sa.Index("ix_payments_provider_ref", "provider", "provider_ref"),
    )
    id: Mapped[int] = pk()
    checkout_id: Mapped[int] = fk("checkouts.id")
    provider: Mapped[str] = text(12, default="manual_pix")
    provider_ref: Mapped[str] = text(80)  # id da cobrança no provedor
    method: Mapped[str] = text(12, default="pix")
    amount_cents: Mapped[int] = money()
    status: Mapped[str] = text(10, default="pending")
    pix_payload: Mapped[str] = long_text()
    raw_response: Mapped[str] = long_text()  # resposta bruta do provedor, para auditoria
    confirmed_by_user_id: Mapped[int | None] = fk("users.id", null=True)
    created_at: Mapped[datetime] = created()
    confirmed_at: Mapped[datetime | None] = when()


class Payout(Base):
    """Repasse para a loja (marketplace). Fica pronto para quando a plataforma passar a receber por todos."""

    __tablename__ = "payouts"
    __table_args__ = (
        sa.UniqueConstraint("id", "merchant_id"),
        sa.CheckConstraint("status IN ('pending','paid','failed')", name="status"),
    )
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    amount_cents: Mapped[int] = money()
    status: Mapped[str] = text(10, default="pending")
    reference: Mapped[str] = text(80)
    created_at: Mapped[datetime] = created()
    paid_at: Mapped[datetime | None] = when()


class PaymentSplit(Base):
    """Quanto de um pagamento pertence a cada loja e quanto fica de comissão."""

    __tablename__ = "payment_splits"
    __table_args__ = (
        sa.ForeignKeyConstraint(["order_id", "merchant_id"], ["orders.id", "orders.merchant_id"]),
        sa.UniqueConstraint("payment_id", "order_id"),
        sa.CheckConstraint("gross_cents = fee_cents + net_cents", name="sums"),
        sa.CheckConstraint("status IN ('pending','available','paid_out','refunded')", name="status"),
    )
    id: Mapped[int] = pk()
    payment_id: Mapped[int] = fk("payments.id")
    order_id: Mapped[int] = mapped_column(sa.Integer, nullable=False, index=True)
    merchant_id: Mapped[int] = fk("merchants.id")
    payout_id: Mapped[int | None] = fk("payouts.id", null=True)
    gross_cents: Mapped[int] = money()
    fee_cents: Mapped[int] = money()
    net_cents: Mapped[int] = money()
    status: Mapped[str] = text(10, default="pending")
