"""Estoque. É o módulo pensado para virar um sistema separado e ser vendido a comércios físicos.

Ideia central: o estoque físico de cada SKU é dividido em "baldes" (buckets), um por lugar e por canal.
- balde do canal 'store'  = peças reservadas para o balcão da loja física
- balde do canal 'online' = peças oferecidas ao e-commerce (a fatia, por exemplo 30%)
O e-commerce só enxerga e só vende o que está no balde 'online'. O balcão só mexe no balde 'store'.
Assim as duas vendas nunca disputam a mesma peça, e a soma dos baldes é sempre o estoque real.
Toda mudança grava uma linha em stock_movements (livro-razão que nunca é editado nem apagado).

Este módulo só conhece IDs de merchants, locations, variants e channels. Não lê pedidos nem pagamentos.
Quem precisa saber de estoque pede pelo service; quem precisa avisar o mundo usa a tabela outbox_events.
"""
from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from ...core.columns import created, fk, pk, qty, text, updated, when
from ...core.db import Base, UTCDateTime

MOVEMENT_REASONS = ("initial", "purchase", "adjustment", "count", "sale", "return", "reallocation", "transfer_in", "transfer_out", "damage")
ALLOCATION_MODES = ("percent", "fixed", "all", "none")
RESERVATION_STATUS = ("active", "committed", "released", "expired")

def _variant_fk():
    return sa.ForeignKeyConstraint(["variant_id", "merchant_id"], ["variants.id", "variants.merchant_id"])


def _location_fk():
    return sa.ForeignKeyConstraint(["location_id", "merchant_id"], ["locations.id", "locations.merchant_id"])


class StockBucket(Base):
    """Quantidade de um SKU, em um lugar, para um canal."""

    __tablename__ = "stock_buckets"
    __table_args__ = (
        _variant_fk(),
        _location_fk(),
        sa.UniqueConstraint("variant_id", "location_id", "channel_id"),
        sa.UniqueConstraint("id", "merchant_id"),
        sa.CheckConstraint("on_hand >= 0", name="on_hand_not_negative"),
        sa.CheckConstraint("reserved >= 0", name="reserved_not_negative"),
        sa.CheckConstraint("reserved <= on_hand", name="reserved_within_on_hand"),
    )
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    variant_id: Mapped[int] = mapped_column(sa.Integer, nullable=False, index=True)
    location_id: Mapped[int] = mapped_column(sa.Integer, nullable=False, index=True)
    channel_id: Mapped[int] = fk("channels.id")
    on_hand: Mapped[int] = qty()  # peças fisicamente neste balde
    reserved: Mapped[int] = qty()  # peças já prometidas a pedidos ainda não pagos
    version: Mapped[int] = qty()  # sobe a cada mudança; ajuda a detectar edição simultânea
    updated_at: Mapped[datetime] = updated()

    # disponível = on_hand - reserved (calculado, nunca gravado)


class StockMovement(Base):
    """Livro-razão do estoque. Só se insere. Para corrigir um erro, insere-se um movimento contrário."""

    __tablename__ = "stock_movements"
    __table_args__ = (
        _variant_fk(),
        _location_fk(),
        sa.UniqueConstraint("merchant_id", "idempotency_key"),
        sa.CheckConstraint("delta <> 0", name="delta_not_zero"),
        sa.CheckConstraint(
            "reason IN ('initial','purchase','adjustment','count','sale','return','reallocation','transfer_in','transfer_out','damage')",
            name="reason",
        ),
        sa.Index("ix_stock_movements_variant_created", "variant_id", "created_at"),
    )
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    variant_id: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    location_id: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    channel_id: Mapped[int] = fk("channels.id")
    delta: Mapped[int] = qty()  # positivo entra, negativo sai
    reason: Mapped[str] = text(20, default="adjustment")
    ref_type: Mapped[str] = text(30)  # ex.: 'order_item', 'count_sheet', 'pdv_sale'
    ref_id: Mapped[str] = text(40)
    group_id: Mapped[str] = text(36)  # liga os dois lados de um remanejamento ou transferência
    unit_cost_cents: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    unit_price_cents: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)  # preço de venda (vendas no balcão)
    actor_user_id: Mapped[int | None] = fk("users.id", null=True)
    note: Mapped[str] = text(200)
    idempotency_key: Mapped[str] = text(64)  # repetir o mesmo pedido da API não duplica o movimento
    created_at: Mapped[datetime] = created()


class StockReservation(Base):
    """Peças seguradas para um pedido enquanto o cliente não paga."""

    __tablename__ = "stock_reservations"
    __table_args__ = (
        sa.ForeignKeyConstraint(["bucket_id", "merchant_id"], ["stock_buckets.id", "stock_buckets.merchant_id"]),
        sa.CheckConstraint("qty > 0", name="qty_positive"),
        sa.CheckConstraint("status IN ('active','committed','released','expired')", name="status"),
        sa.Index("ix_stock_reservations_status_expires", "status", "expires_at"),
        sa.Index("ix_stock_reservations_ref", "ref_type", "ref_id"),
    )
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    bucket_id: Mapped[int] = mapped_column(sa.Integer, nullable=False, index=True)
    qty: Mapped[int] = qty(1)
    status: Mapped[str] = text(10, default="active")
    ref_type: Mapped[str] = text(30)
    ref_id: Mapped[str] = text(40)
    expires_at: Mapped[datetime | None] = when()
    created_at: Mapped[datetime] = created()
    resolved_at: Mapped[datetime | None] = when()


class _AllocationRule:
    """Regra de quanto de cada peça nova vai para o canal (o resto fica no balcão)."""

    mode: Mapped[str] = text(10, default="none")
    percent_bp: Mapped[int] = qty()  # basis points: 3000 = 30%
    fixed_qty: Mapped[int] = qty()  # modo 'fixed': manter até esta quantidade no canal
    safety_qty: Mapped[int] = qty()  # peças que nunca saem do balcão


class AllocationDefault(_AllocationRule, Base):
    """Regra padrão do comerciante para um canal. Vale para todo SKU sem exceção própria."""

    __tablename__ = "allocation_defaults"
    __table_args__ = (
        sa.CheckConstraint("mode IN ('percent','fixed','all','none')", name="mode"),
        sa.CheckConstraint("percent_bp BETWEEN 0 AND 10000", name="percent_bp"),
        sa.CheckConstraint("fixed_qty >= 0 AND safety_qty >= 0", name="non_negative"),
    )
    merchant_id: Mapped[int] = mapped_column(sa.ForeignKey("merchants.id"), primary_key=True)
    channel_id: Mapped[int] = mapped_column(sa.ForeignKey("channels.id"), primary_key=True, index=True)
    updated_at: Mapped[datetime] = updated()


class AllocationOverride(_AllocationRule, Base):
    """Exceção para um SKU específico (ex.: peça rara só 10% online)."""

    __tablename__ = "allocation_overrides"
    __table_args__ = (
        _variant_fk(),
        sa.UniqueConstraint("variant_id", "channel_id"),
        sa.CheckConstraint("mode IN ('percent','fixed','all','none')", name="mode"),
        sa.CheckConstraint("percent_bp BETWEEN 0 AND 10000", name="percent_bp"),
        sa.CheckConstraint("fixed_qty >= 0 AND safety_qty >= 0", name="non_negative"),
    )
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    variant_id: Mapped[int] = mapped_column(sa.Integer, nullable=False, index=True)
    channel_id: Mapped[int] = fk("channels.id")
    updated_at: Mapped[datetime] = updated()
