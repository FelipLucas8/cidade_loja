"""Vendas do e-commerce. Um carrinho (checkout) pode ter peças de várias lojas e vira um pedido por loja."""
from __future__ import annotations

from datetime import date, datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from ...core.columns import created, fk, long_text, money, pk, qty, text, updated, when
from ...core.db import Base

ORDER_STATUS = ("aguardando_pagamento", "pago", "separando", "a_caminho", "pronto_retirada", "entregue", "cancelado", "devolvido")
CHECKOUT_STATUS = ("aguardando_pagamento", "pago", "cancelado", "expirado")
RETURN_STATUS = ("requested", "received", "refunded", "rejected")


class Checkout(Base):
    """A compra do cliente: dados dele, endereço e o total. O link de acompanhamento usa o token daqui."""

    __tablename__ = "checkouts"
    __table_args__ = (
        sa.UniqueConstraint("token"),
        sa.CheckConstraint("status IN ('aguardando_pagamento','pago','cancelado','expirado')", name="status"),
    )
    id: Mapped[int] = pk()
    token: Mapped[str] = text(24)
    status: Mapped[str] = text(24, default="aguardando_pagamento")
    customer_name: Mapped[str] = text(80)
    customer_phone: Mapped[str] = text(15)
    delivery: Mapped[str] = text(10, default="entrega")  # 'entrega' ou 'retirada'
    cep: Mapped[str] = text(8)
    street: Mapped[str] = text(120)
    number: Mapped[str] = text(10)
    complement: Mapped[str] = text(80)
    neighborhood: Mapped[str] = text(80)
    city: Mapped[str] = text(60)
    uf: Mapped[str] = text(2)
    cep_checked: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=True)
    customer_note: Mapped[str] = text(300)
    subtotal_cents: Mapped[int] = money()
    shipping_cents: Mapped[int] = money()
    total_cents: Mapped[int] = money()
    created_at: Mapped[datetime] = created()
    paid_reported_at: Mapped[datetime | None] = when()
    expires_at: Mapped[datetime | None] = when()


class Order(Base):
    """A parte do carrinho que pertence a uma loja. É o que a loja separa, entrega e fatura."""

    __tablename__ = "orders"
    __table_args__ = (
        sa.UniqueConstraint("merchant_id", "order_no"),
        sa.UniqueConstraint("id", "merchant_id"),
        sa.CheckConstraint(
            "status IN ('aguardando_pagamento','pago','separando','a_caminho','pronto_retirada','entregue','cancelado','devolvido')",
            name="status",
        ),
        sa.CheckConstraint("total_cents >= 0", name="total"),
    )
    id: Mapped[int] = pk()
    merchant_id: Mapped[int] = fk("merchants.id")
    checkout_id: Mapped[int] = fk("checkouts.id")
    channel_id: Mapped[int] = fk("channels.id")
    delivery: Mapped[str] = text(10, default="entrega")  # 'entrega' ou 'retirada'
    order_no: Mapped[int] = qty()  # número que a loja vê (#12), sequencial por loja
    status: Mapped[str] = text(24, default="aguardando_pagamento")
    subtotal_cents: Mapped[int] = money()
    shipping_cents: Mapped[int] = money()
    total_cents: Mapped[int] = money()
    commission_bps: Mapped[int] = qty()  # comissão combinada no momento da compra (não muda depois)
    platform_fee_cents: Mapped[int] = money()
    merchant_net_cents: Mapped[int] = money()
    created_at: Mapped[datetime] = created()
    updated_at: Mapped[datetime] = updated()
    paid_reported_at: Mapped[datetime | None] = when()  # o cliente avisou que pagou
    paid_at: Mapped[datetime | None] = when()
    delivered_at: Mapped[datetime | None] = when()
    # Nota fiscal emitida pela loja que vendeu a peça (a Cidade Loja só guarda o número e a chave para o cliente consultar)
    invoice_number: Mapped[str] = text(9)
    invoice_key: Mapped[str] = text(44)
    invoice_at: Mapped[datetime | None] = when()
    picked_up_at: Mapped[datetime | None] = when()  # quando as peças de uma loja parceira foram retiradas na loja dela


class OrderItem(Base):
    """Foto do que foi vendido: nome, opção e preço ficam gravados, mesmo se o produto mudar depois."""

    __tablename__ = "order_items"
    __table_args__ = (
        sa.ForeignKeyConstraint(["order_id", "merchant_id"], ["orders.id", "orders.merchant_id"]),
        sa.ForeignKeyConstraint(["variant_id", "merchant_id"], ["variants.id", "variants.merchant_id"]),
        sa.CheckConstraint("qty > 0", name="qty_positive"),
    )
    id: Mapped[int] = pk()
    order_id: Mapped[int] = mapped_column(sa.Integer, nullable=False, index=True)
    merchant_id: Mapped[int] = fk("merchants.id")
    variant_id: Mapped[int] = mapped_column(sa.Integer, nullable=False, index=True)
    reservation_id: Mapped[int | None] = fk("stock_reservations.id", null=True)
    sku: Mapped[str] = text(40)
    product_name: Mapped[str] = text(120)
    option_label: Mapped[str] = text(80)
    option_name: Mapped[str] = text(30, default="Tamanho")
    photo: Mapped[str] = text(255)
    qty: Mapped[int] = qty(1)
    unit_price_cents: Mapped[int] = money()
    unit_cost_cents: Mapped[int] = money()


class OrderEvent(Base):
    """Linha do tempo que o cliente e a loja veem."""

    __tablename__ = "order_events"
    __table_args__ = (sa.ForeignKeyConstraint(["order_id", "merchant_id"], ["orders.id", "orders.merchant_id"]),)
    id: Mapped[int] = pk()
    order_id: Mapped[int] = mapped_column(sa.Integer, nullable=False, index=True)
    merchant_id: Mapped[int] = fk("merchants.id")
    status: Mapped[str] = text(24)
    note: Mapped[str] = text(300)
    actor: Mapped[str] = text(12, default="sistema")  # 'loja', 'cliente' ou 'sistema'
    created_at: Mapped[datetime] = created()


class Fulfillment(Base):
    """Entrega ou retirada de um pedido: quem leva e quando."""

    __tablename__ = "fulfillments"
    __table_args__ = (
        sa.ForeignKeyConstraint(["order_id", "merchant_id"], ["orders.id", "orders.merchant_id"]),
        sa.UniqueConstraint("order_id"),
    )
    id: Mapped[int] = pk()
    order_id: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    merchant_id: Mapped[int] = fk("merchants.id")
    courier: Mapped[str] = text(60)
    eta_date: Mapped[date | None] = mapped_column(sa.Date, nullable=True)
    eta_period: Mapped[str] = text(12)
    note: Mapped[str] = text(300)
    updated_at: Mapped[datetime] = updated()


class ReturnRequest(Base):
    """Pedido de devolução (direito de arrependimento, CDC art. 49)."""

    __tablename__ = "return_requests"
    __table_args__ = (
        sa.ForeignKeyConstraint(["order_id", "merchant_id"], ["orders.id", "orders.merchant_id"]),
        sa.UniqueConstraint("order_id"),
        sa.CheckConstraint("status IN ('requested','received','refunded','rejected')", name="status"),
    )
    id: Mapped[int] = pk()
    order_id: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    merchant_id: Mapped[int] = fk("merchants.id")
    status: Mapped[str] = text(10, default="requested")
    reason: Mapped[str] = text(300)
    requested_at: Mapped[datetime] = created()
    resolved_at: Mapped[datetime | None] = when()
